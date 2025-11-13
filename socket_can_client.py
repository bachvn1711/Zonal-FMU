import logging
from typing import Optional
import can

log = logging.getLogger(__name__)

class CANMessage:
    def __init__(self, msg: can.Message):
        self.msg = msg

    def get_arbitration_id(self) -> int:
        return self.msg.arbitration_id

    def get_data(self):
        return self.msg.data


class CANClient:
    def __init__(self, interface: str = "socketcan", channel: str = "vcan0", bitrate: int = 500000, port: int = None, **kwargs):
        if interface == "udp_multicast":
            if port is None:
                raise ValueError("UDP multicast requires 'port' argument")
            self._bus = can.interface.Bus(
                interface="udp_multicast",
                channel=channel,
                port=port,
                bitrate=bitrate,
                **kwargs
            )
        else:
            self._bus = can.interface.Bus(interface=interface, channel=channel, bitrate=bitrate, **kwargs)
        log.info(f"CAN bus initialized: {self._bus.channel_info}")

    def stop(self):
        try:
            self._bus.shutdown()
        except Exception as e:
            log.warning(f"Error shutting down CAN bus: {e}")

    def recv(self, timeout: int = 1) -> Optional[CANMessage]:
        try:
            msg = self._bus.recv(timeout)
        except can.CanError:
            msg = None
            log.error("Error while waiting for recv from CAN", exc_info=True)
        if msg:
            return CANMessage(msg)
        return None

    def send(self, arbitration_id, data):
        msg = can.Message(arbitration_id=arbitration_id, data=data, is_extended_id=False)
        try:
            self._bus.send(msg)
        except can.CanError as e:
            log.error(f"Failed to send message via CAN bus: {e}")


def create_default_client(channel: str = "vcan0", bitrate: int = 500000) -> CANClient:
    import platform
    system = platform.system().lower()
    log.info(f"create_default_client for system={system}")

    try:
        if system == "windows":
            # UDP multicast
            return CANClient(
                interface="udp_multicast",
                channel="239.0.0.1",  # multicast IP
                port=50000            # multicast port
            )
        else:
            # Linux socketcan
            return CANClient(interface="socketcan", channel=channel, bitrate=bitrate)
    except Exception as e:
        log.error(f"Failed to initialize CAN bus: {e}")
        log.info("Using virtual CAN as fallback (isolated per-process).")
        return CANClient(interface="virtual")
