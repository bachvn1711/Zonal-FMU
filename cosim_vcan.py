import os
import time
import threading
import logging
from fmpy import read_model_description, extract
from fmpy.fmi2 import FMU2Slave
from socket_can_client import create_default_client  # corrected CAN client

# --- Logging setup ---
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

# --- Configuration ---
VECU_AIRBAG_FMU_PATH = os.path.join('..', '..', 'Airbag_ECU', 'SiL_Specific', 'vECU_Airbag.fmu')
VSENSOR_FMU_PATH = os.path.join('..', '..', 'Airbag_ECU', 'SiL_Specific', 'vSensor.fmu')

START_TIME = 0.0
STOP_TIME = None
STEP_SIZE = 0.001

# CAN config
CAN_CHANNEL = "239.0.0.1"   # used for UDP multicast (Windows)
CAN_BITRATE = 500000
CAN_ID_RX = 0x58A           # listen this
CAN_ID_TX = 0x31C           # send this every 20 ms

last_received_value = 0     # from CAN 0x58A


# -------------------------------------------------------------------------
# CAN Listener Thread
# -------------------------------------------------------------------------
def can_listener():
    global last_received_value

    log.info("[CAN-LISTENER] Opening CAN channel (UDP multicast for Windows)...")
    can_rx = create_default_client()   # on Windows → UDP multicast

    while True:
        msg = can_rx.recv(timeout=1)
        if msg is None:
            continue

        arb_id = msg.get_arbitration_id()
        data = list(msg.get_data())

        if arb_id == CAN_ID_RX:
            last_received_value = data[0]
            log.info(f"[CAN RX] ID=0x{arb_id:X} DATA={data}")

    can_rx.stop()


# -------------------------------------------------------------------------
# Co-simulation Thread
# -------------------------------------------------------------------------
def run_cosim():
    log.info("--- Starting Co-simulation (CAN → FMU → CAN) ---")

    airbag_desc = read_model_description(VECU_AIRBAG_FMU_PATH)
    sensor_desc = read_model_description(VSENSOR_FMU_PATH)

    unzip_airbag = extract(VECU_AIRBAG_FMU_PATH)
    unzip_sensor = extract(VSENSOR_FMU_PATH)

    airbag = FMU2Slave(
        guid=airbag_desc.guid,
        modelIdentifier=airbag_desc.coSimulation.modelIdentifier,
        unzipDirectory=unzip_airbag
    )
    sensor = FMU2Slave(
        guid=sensor_desc.guid,
        modelIdentifier=sensor_desc.coSimulation.modelIdentifier,
        unzipDirectory=unzip_sensor
    )

    for fmu in [sensor, airbag]:
        fmu.instantiate()
        fmu.setupExperiment(startTime=START_TIME)
        fmu.enterInitializationMode()
        fmu.exitInitializationMode()

    airbag_vr = {v.name: v.valueReference for v in airbag_desc.modelVariables}
    sensor_vr = {v.name: v.valueReference for v in sensor_desc.modelVariables}

    # CAN TX client
    can_tx = create_default_client()

    current_time = 0.0
    last_tx_time = time.time()

    try:
        while True:

            # feed the sensor FMU with CAN value from 0x58A
            sensor.setInteger([sensor_vr["CrashInfo"]], [last_received_value])
            sensor.doStep(currentCommunicationPoint=current_time, communicationStepSize=STEP_SIZE)

            # propagate sensor output → airbag FMU
            sensor_values = [
                sensor.getReal([sensor_vr[f"Sensor{i}_Output"]])[0]
                for i in range(1, 7)
            ]
            for i, v in enumerate(sensor_values, start=1):
                airbag.setReal([airbag_vr[f"VR_IN_SENSOR_{i}_F32"]], [v])

            airbag.doStep(currentCommunicationPoint=current_time, communicationStepSize=STEP_SIZE)

            data_from_airbag = airbag.getInteger([airbag_vr['VR_OUT_DETECTED_CRASH_TYPE_U8']])[0]

            # --- SEND CAN EVERY 20ms ---
            now = time.time()
            if now - last_tx_time >= 0.020:
                data = [0, 0, 0, data_from_airbag]
                can_tx.send(CAN_ID_TX, data)
                log.info(f"[CAN TX] Sent ID=0x{CAN_ID_TX:X} DATA={data}")
                last_tx_time = now

            current_time += STEP_SIZE
            time.sleep(STEP_SIZE)

    except KeyboardInterrupt:
        log.info("Stopped by user.")

    finally:
        can_tx.stop()
        for fmu in [airbag, sensor]:
            fmu.terminate()
            fmu.freeInstance()

        log.info("--- Simulation finished ---")


# -------------------------------------------------------------------------
# Main
# -------------------------------------------------------------------------
if __name__ == "__main__":
    if not os.path.exists(VECU_AIRBAG_FMU_PATH) or not os.path.exists(VSENSOR_FMU_PATH):
        log.error("FMU files not found!")
        exit(1)

    threading.Thread(target=can_listener, daemon=True).start()
    run_cosim()
