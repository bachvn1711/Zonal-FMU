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
        # Open sync client in executor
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
        loop = asyncio.get_running_loop()
        gen = self._client.subscribe_current_values(signal_list)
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

# Usage example (main async routine)
async def main():
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    vss_signal_list = [
        "Vehicle.Chassis.ParkingBrake.IsEngaged",
        "Vehicle.Exterior.Radar.Front.IsObjectInRange",
        "Vehicle.Exterior.Radar.Rear.IsObjectInRange",
        "Vehicle.Exterior.Radar.LeftSide.IsObjectInRange",
        "Vehicle.Exterior.Radar.RightSide.IsObjectInRange",
        "Vehicle.Exterior.Radar.Front.ObjectDirection",
        "Vehicle.Exterior.Radar.Rear.ObjectDirection",
        "Vehicle.Exterior.Radar.LeftSide.ObjectDirection",
        "Vehicle.Exterior.Radar.RightSide.ObjectDirection",
        "Vehicle.Exterior.Radar.Application.IsEnabled",
        "Vehicle.Exterior.Camera.Front.Activate",
        "Vehicle.Exterior.Camera.Rear.Activate",
        "Vehicle.Exterior.Camera.LeftSide.Activate",
        "Vehicle.Exterior.Camera.RightSide.Activate",
        "Vehicle.LocalStorage.WriteFileName",
        "Vehicle.Connectivity.Emergency.Notify.Email",
    #     "Vehicle.Connectivity.Emergency.Notify.SMS",
        "Vehicle.Connectivity.Emergency.Upload.Stage",
        "Vehicle.Connectivity.Emergency.Upload.Status",
        "Vehicle.CrashOutput.InjectionCrashType",
        "Vehicle.CrashOutput.DetectionCrashType",
        "Vehicle.CrashOutput.AirbagECU.TriggerWakeUp",
        "Vehicle.Cabin.Infotainment.HitAndRun.Activate",
    ]

    subscriber = VSSSubscriber()
    await subscriber.start(vss_signal_list)

if __name__ == "__main__":
    asyncio.run(main())

# python C:\Users\NOD9HC\Downloads\DonNguyen\basis_commands\python\InfrantAirbagECU\babyDataset\test_subscribe_mutiple_VSS_signal.py
