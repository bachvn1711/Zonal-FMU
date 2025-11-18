import can
import time
import logging

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("CAN-Receiver")


def main():
    log.info("Starting CAN receiver on vcan0 ...")

    try:
        bus = can.interface.Bus(
            interface="socketcan",
            channel="vcan0",
            bitrate=500000
        )
    except Exception as e:
        log.error(f"Failed to open vcan0: {e}")
        return

    log.info("Listening for CAN messages... (Ctrl+C to stop)")
    
    try:
        while True:
            msg = bus.recv(timeout=1.0)   
            if msg is None:
                continue

            log.info(f"Received: ID=0x{msg.arbitration_id:X}, Data={list(msg.data)}")
    except KeyboardInterrupt:
        log.info("Stopped by user.")
    finally:
        bus.shutdown()


if __name__ == "__main__":
    main()
