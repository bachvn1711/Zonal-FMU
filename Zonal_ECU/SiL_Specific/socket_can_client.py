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
