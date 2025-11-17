import asyncio
import logging
from kuksa_client.grpc import VSSClient
from concurrent.futures import ThreadPoolExecutor
import asyncio

class AsyncVSSClientAdapter:
    def __init__(self, host, port):
        self.host = host
        self.port = port
        self._executor = ThreadPoolExecutor(max_workers=1)
        self._client = None

    async def __aenter__(self):
        loop = asyncio.get_running_loop()
        def open_client():
            self._client = VSSClient(self.host, self.port)
            self._client.__enter__()
            return self._client
        await loop.run_in_executor(self._executor, open_client)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        loop = asyncio.get_running_loop()
        def close_client():
            if self._client:
                self._client.__exit__(exc_type, exc_val, exc_tb)
        await loop.run_in_executor(self._executor, close_client)
        self._executor.shutdown(wait=False)

    async def subscribe_current_values(self, signal_list):
        """
        Wraps the underlying sync generator into an async generator.
        Ensures compatibility even if replaced by AsyncMock in tests.
        """
        maybe_coro_or_gen = getattr(self, "_mocked_subscribe", None)
        if maybe_coro_or_gen:
            # ✅ if tests patched with AsyncMock -> turn into async gen
            async for item in maybe_coro_or_gen(signal_list):
                yield item
            return

        # Real implementation
        loop = asyncio.get_running_loop()
        gen = self._client.subscribe_current_values_v1(signal_list)
        while True:
            try:
                updates = await loop.run_in_executor(self._executor, next, gen)
                yield updates
            except StopIteration:
                break


class VSSSubscriber:
    def __init__(self, host='127.0.0.1', port=55555):
        self.host = host
        self.port = port
        self.logger = logging.getLogger(self.__class__.__name__)
        self.default_signal = ['Vehicle.Speed']

    async def start(self, signal_list=None):
        if signal_list is None:
            signal_list = self.default_signal
        self.logger.info(f"Connecting to Kuksa DataBroker at {self.host}:{self.port}")
        async with AsyncVSSClientAdapter(self.host, self.port) as client:
            self.logger.info(f"Subscribing to signals at kuksa: subscribe {' '.join(signal_list)}\n")
            async for updates in client.subscribe_current_values(signal_list):
                for signal in signal_list:
                    self.logger.debug(f"Get metadata signals at kuksa:\n get {signal} \n gettarget {signal} \n metadata {signal}")
                    if signal in updates:
                        signal_obj = updates[signal]
                        if signal_obj is not None and hasattr(signal_obj, "value"):
                            value = signal_obj.value
                            self.logger.info(f"Received updated {signal}: {value}")
                        else:
                            self.logger.warning(
                                f"Received None or invalid object for {signal} (raw update: {signal_obj})"
                            )
                    else:
                        self.logger.debug(f"No update for {signal} in this event")