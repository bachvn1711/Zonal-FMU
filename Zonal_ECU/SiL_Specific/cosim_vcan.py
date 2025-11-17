import os
import time
import threading
import logging
from fmpy import read_model_description, extract
from fmpy.fmi2 import FMU2Slave
from kuksa_client.grpc import VSSClient
from socket_can_client import CANClient  

# --- Logging setup ---
logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

# --- Configuration ---
VECU_AIRBAG_FMU_PATH = os.path.join('..', '..', 'Airbag_ECU', 'SiL_Specific', 'vECU_Airbag.fmu')
VSENSOR_FMU_PATH = os.path.join('..', '..', 'Airbag_ECU', 'SiL_Specific', 'vSensor.fmu')

START_TIME = 0.0
STOP_TIME = None
STEP_SIZE = 0.001

# Kuksa config
KUKSA_IP = "127.0.0.1"
KUKSA_PORT = 55555
KUKSA_SIGNAL = "Vehicle.CrashOutput.InjectionCrashType"

# CAN config
CAN_CHANNEL = "vcan0"
CAN_BITRATE = 500000
CAN_ID_CRASH = 0x51

# --- Global variables ---
from_kuksa_CrashSignalSimulate_u8 = 0  # updated by Kuksa subscriber
to_CAN_CrashSignalTrigger = 0          # from Airbag FMU

# -----------------------------------------------------------------------------
# Kuksa subscription thread
# -----------------------------------------------------------------------------
def kuksa_listener():
    """Listen for CrashOutput.InjectionCrashType updates from Kuksa."""
    global from_kuksa_CrashSignalSimulate_u8

    log.info(f"[KUKSA] Connecting to {KUKSA_IP}:{KUKSA_PORT} ...")
    with VSSClient(KUKSA_IP, KUKSA_PORT) as client:
        log.info(f"[KUKSA] Connected. Subscribing to {KUKSA_SIGNAL}")
        for update in client.subscribe_current_values([KUKSA_SIGNAL]):
            if KUKSA_SIGNAL in update:
                new_val = update[KUKSA_SIGNAL].value
                from_kuksa_CrashSignalSimulate_u8 = int(new_val)
                log.info(f"[KUKSA] InjectionCrashType = {new_val}")

# -----------------------------------------------------------------------------
# Co-simulation (FMUs + CAN)
# -----------------------------------------------------------------------------
def run_cosim():
    """Co-simulate Airbag ECU + Sensor, send Kuksa signal to CAN."""

    # Load and initialize FMUs
    airbag_desc = read_model_description(VECU_AIRBAG_FMU_PATH)
    sensor_desc = read_model_description(VSENSOR_FMU_PATH)

    unzip_airbag = extract(VECU_AIRBAG_FMU_PATH)
    unzip_vsensor = extract(VSENSOR_FMU_PATH)

    airbag_ecu = FMU2Slave(
        guid=airbag_desc.guid,
        modelIdentifier="vECU_Airbag",
        unzipDirectory=unzip_airbag
    )

    sensor_ecu = FMU2Slave(
        guid=sensor_desc.guid,
        modelIdentifier="vSensor",
        unzipDirectory=unzip_vsensor
    )

    for fmu in [sensor_ecu, airbag_ecu]:
        fmu.instantiate()
        fmu.setupExperiment(startTime=START_TIME, stopTime=STOP_TIME)
        fmu.enterInitializationMode()
        fmu.exitInitializationMode()

    airbag_vr = {v.name: v.valueReference for v in airbag_desc.modelVariables}
    sensor_vr = {v.name: v.valueReference for v in sensor_desc.modelVariables}

    current_time = START_TIME
    log.info("--- Starting Airbag + Sensor Co-Simulation (Kuksa + CAN) ---")

    # Use your CAN client here
    try:
        can_client = CANClient(bustype="socketcan", channel=CAN_CHANNEL, bitrate=CAN_BITRATE)
        log.info(f"Connected to CAN channel {CAN_CHANNEL}")
    except Exception:
        log.warning("⚠️ vcan0 not available — using virtual bus")
        can_client = CANClient(bustype="virtual")

    try:
        while True:
            # --- Get Kuksa signal and feed to Sensor FMU ---
            sensor_ecu.setInteger([sensor_vr['CrashInfo']], [from_kuksa_CrashSignalSimulate_u8])
            sensor_ecu.doStep(currentCommunicationPoint=current_time, communicationStepSize=STEP_SIZE)

            # --- Get sensor outputs ---
            sensor_values = [
                sensor_ecu.getReal([sensor_vr[f'Sensor{i}_Output']])[0] for i in range(1, 7)
            ]
            for i, val in enumerate(sensor_values, start=1):
                airbag_ecu.setReal([airbag_vr[f'VR_IN_SENSOR_{i}_F32']], [val])

            # --- Step Airbag ECU ---
            airbag_ecu.doStep(currentCommunicationPoint=current_time, communicationStepSize=STEP_SIZE)

            # --- Get output ---
            airbag_output = airbag_ecu.getInteger([airbag_vr['VR_OUT_DETECTED_CRASH_TYPE_U8']])[0]

            # --- Send Kuksa crash value to CAN ---
            crash_value = from_kuksa_CrashSignalSimulate_u8
            data = [crash_value, 0, 0, 0, 0, 0, 0, 0]
            can_client.send(CAN_ID_CRASH, data)
            log.info(f"[{current_time:.3f}s] Sent CAN 0x{CAN_ID_CRASH:X} → {data}")

            current_time += STEP_SIZE
            time.sleep(STEP_SIZE)

    except KeyboardInterrupt:
        log.info("Simulation stopped by user.")
    finally:
        can_client.stop()
        for fmu in [sensor_ecu, airbag_ecu]:
            fmu.terminate()
            fmu.freeInstance()
        log.info("--- Simulation Finished ---")

# -----------------------------------------------------------------------------
# Main entry point
# -----------------------------------------------------------------------------
if __name__ == '__main__':
    if not os.path.exists(VECU_AIRBAG_FMU_PATH) or not os.path.exists(VSENSOR_FMU_PATH):
        log.error("ERROR: FMU files not found!")
    else:
        kuksa_thread = threading.Thread(target=kuksa_listener, daemon=True)
        kuksa_thread.start()
        run_cosim()
