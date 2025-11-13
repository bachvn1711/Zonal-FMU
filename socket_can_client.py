import logging
from typing import Optional
import can 
import platform


log = logging.getLogger(__name__)

class CANMessage:
    def __init__(self, msg: can.Message):
        self.msg = msg

    def get_arbitration_id(self) -> int:
        return self.msg.arbitration_id

    def get_data(self):
        return self.msg.data

class CANClient:
    def __init__(self, *args, **kwargs):
        self._bus = can.interface.Bus(*args, **kwargs)

    def stop(self):
        self._bus.shutdown()

    def recv(self, timeout: int = 1) -> Optional[CANMessage]:
        try:
            msg = self._bus.recv(timeout)
        except can.CanError:
            msg = None
            if self._bus:
                log.error("Error while waiting for recv from CAN", exc_info=True)
            else:
                log.debug("Exception received during shutdown")

        if msg:
            canmsg = CANMessage(msg)
            return canmsg
        return None

    def send(self, arbitration_id, data):
        msg = can.Message(arbitration_id=arbitration_id, data=data)
        try:
            self._bus.send(msg)
            if log.isEnabledFor(logging.DEBUG):
                log.debug("Sent message [channel: %s]: %s", self._bus.channel_info, msg)
        except can.CanError:
            log.error("Failed to send message via CAN bus")

def create_default_client(channel="vcan0", bitrate=500000) -> CANClient:
    """
    Automatically select CAN interface based on OS:
      - Linux: use socketcan (vcan0)
      - Windows: try Vector, then fallback to virtual
    """
    system = platform.system().lower()
    log.info(f"Initializing CAN client for {system} system...")

    try:
        if system == "windows":
            try:
                return CANClient(bustype="vector", channel=0, bitrate=bitrate, app_name="PythonCAN")
            except Exception:
                log.warning("Vector CAN not found, using virtual CAN bus")
                return CANClient(bustype="virtual")
        else:
            # Linux
            return CANClient(bustype="socketcan", channel=channel, bitrate=bitrate)
    except Exception as e:
        log.error(f"Failed to initialize CAN bus: {e}")
        log.info("Using virtual CAN as fallback.")
        return CANClient(bustype="virtual")