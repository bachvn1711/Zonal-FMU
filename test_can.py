import logging
from socket_can_client import create_default_client  # your fixed CAN module

# --- Logging setup ---
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

def main():
    """Receive CAN messages from any external sender."""
    # On Windows, this will use UDP multicast.
    # On Linux, it will use socketcan (vcan0 or specified channel).
    can_client = create_default_client()
    log.info("Listening for CAN messages... (Press Ctrl+C to stop)")

    try:
        while True:
            # Wait up to 5 seconds for a CAN message
            msg = can_client.recv(timeout=5)
            if msg:
                log.info(f"Received CAN frame: ID=0x{msg.get_arbitration_id():X}, Data={list(msg.get_data())}")
            else:
                log.info("No CAN frame received in 5 seconds, still listening...")
    except KeyboardInterrupt:
        log.info("Receiver stopped by user.")
    finally:
        can_client.stop()
        log.info("CAN client stopped.")

if __name__ == "__main__":
    main()
