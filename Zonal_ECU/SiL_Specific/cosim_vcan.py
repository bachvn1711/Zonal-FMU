# import os
# import time
# import threading
# import logging
# from fmpy import read_model_description, extract
# from fmpy.fmi2 import FMU2Slave
# from kuksa_client.grpc import VSSClient
# from socket_can_client import CANClient  

# # --- Logging setup ---
# logging.basicConfig(level=logging.INFO)
# log = logging.getLogger(__name__)

# # --- Configuration ---
# VECU_AIRBAG_FMU_PATH = os.path.join('..', '..', 'Airbag_ECU', 'SiL_Specific', 'vECU_Airbag.fmu')
# VSENSOR_FMU_PATH = os.path.join('..', '..', 'Airbag_ECU', 'SiL_Specific', 'vSensor.fmu')

# START_TIME = 0.0
# STOP_TIME = None
# STEP_SIZE = 0.01

# # Kuksa config
# KUKSA_IP = "127.0.0.1"
# KUKSA_PORT = 55555
# KUKSA_SIGNAL = "Vehicle.CrashOutput.InjectionCrashType"

# # CAN config
# CAN_CHANNEL = "vcan0"
# CAN_BITRATE = 500000
# CAN_ID_CRASH = 0x31C
# CAN_ID_INJECTCRASH = 0x58A

# # --- Global variables ---
# from_kuksa_CrashSignalSimulate_u8 = 0  # updated by Kuksa subscriber
# to_CAN_CrashSignalTrigger = 0          # from Airbag FMU

# # -----------------------------------------------------------------------------
# # Kuksa subscription thread
# # -----------------------------------------------------------------------------
# def kuksa_listener():
#     """Listen for CrashOutput.InjectionCrashType updates from Kuksa."""
#     global from_kuksa_CrashSignalSimulate_u8

#     log.info(f"[KUKSA] Connecting to {KUKSA_IP}:{KUKSA_PORT} ...")
#     with VSSClient(KUKSA_IP, KUKSA_PORT) as client:
#         log.info(f"[KUKSA] Connected. Subscribing to {KUKSA_SIGNAL}")
#         for update in client.subscribe_current_values([KUKSA_SIGNAL]):
#             if KUKSA_SIGNAL in update:
#                 new_val = update[KUKSA_SIGNAL].value
#                 from_kuksa_CrashSignalSimulate_u8 = int(new_val)
#                 log.info(f"[KUKSA] InjectionCrashType = {new_val}")

# # -----------------------------------------------------------------------------
# # Co-simulation (FMUs + CAN)
# # -----------------------------------------------------------------------------
# def run_cosim():
#     """Co-simulate Airbag ECU + Sensor, send Kuksa signal to CAN."""

#     # Load and initialize FMUs
#     airbag_desc = read_model_description(VECU_AIRBAG_FMU_PATH)
#     sensor_desc = read_model_description(VSENSOR_FMU_PATH)

#     unzip_airbag = extract(VECU_AIRBAG_FMU_PATH)
#     unzip_vsensor = extract(VSENSOR_FMU_PATH)

#     airbag_ecu = FMU2Slave(
#         guid=airbag_desc.guid,
#         modelIdentifier="vECU_Airbag",
#         unzipDirectory=unzip_airbag
#     )

#     sensor_ecu = FMU2Slave(
#         guid=sensor_desc.guid,
#         modelIdentifier="vSensor",
#         unzipDirectory=unzip_vsensor
#     )

#     for fmu in [sensor_ecu, airbag_ecu]:
#         fmu.instantiate()
#         fmu.setupExperiment(startTime=START_TIME, stopTime=STOP_TIME)
#         fmu.enterInitializationMode()
#         fmu.exitInitializationMode()

#     airbag_vr = {v.name: v.valueReference for v in airbag_desc.modelVariables}
#     sensor_vr = {v.name: v.valueReference for v in sensor_desc.modelVariables}

#     current_time = START_TIME
#     log.info("--- Starting Airbag + Sensor Co-Simulation (Kuksa + CAN) ---")

#     # Use your CAN client here
#     try:
#         can_client = CANClient(bustype="socketcan", channel=CAN_CHANNEL, bitrate=CAN_BITRATE)
#         log.info(f"Connected to CAN channel {CAN_CHANNEL}")
#     except Exception:
#         log.warning("⚠️ vcan0 not available — using virtual bus")
#         can_client = CANClient(bustype="virtual")

#     try:
#         while True:
#             # --- Get Kuksa signal and feed to Sensor FMU ---
#             sensor_ecu.setInteger([sensor_vr['CrashInfo']], [from_kuksa_CrashSignalSimulate_u8])
#             sensor_ecu.doStep(currentCommunicationPoint=current_time, communicationStepSize=STEP_SIZE)

#             # --- Get sensor outputs ---
#             sensor_values = [
#                 sensor_ecu.getReal([sensor_vr[f'Sensor{i}_Output']])[0] for i in range(1, 7)
#             ]
#             for i, val in enumerate(sensor_values, start=1):
#                 airbag_ecu.setReal([airbag_vr[f'VR_IN_SENSOR_{i}_F32']], [val])

#             # --- Step Airbag ECU ---
#             airbag_ecu.doStep(currentCommunicationPoint=current_time, communicationStepSize=STEP_SIZE)

#             # --- Get output ---
#             airbag_output = airbag_ecu.getInteger([airbag_vr['VR_OUT_DETECTED_CRASH_TYPE_U8']])[0]

#             # --- Send Kuksa crash value to CAN ---
#             crash_value = from_kuksa_CrashSignalSimulate_u8
#             data = [crash_value, 0, 0, 0, 0, 0, 0, 0]
#             can_client.send(CAN_ID_CRASH, data)
#             log.info(f"[{current_time:.3f}s] Sent CAN 0x{CAN_ID_CRASH:X} → {data}")

#             current_time += STEP_SIZE
#             time.sleep(STEP_SIZE)

#     except KeyboardInterrupt:
#         log.info("Simulation stopped by user.")
#     finally:
#         can_client.stop()
#         for fmu in [sensor_ecu, airbag_ecu]:
#             fmu.terminate()
#             fmu.freeInstance()
#         log.info("--- Simulation Finished ---")

# # -----------------------------------------------------------------------------
# # Main entry point
# # -----------------------------------------------------------------------------
# if __name__ == '__main__':
#     if not os.path.exists(VECU_AIRBAG_FMU_PATH) or not os.path.exists(VSENSOR_FMU_PATH):
#         log.error("ERROR: FMU files not found!")
#     else:
#         kuksa_thread = threading.Thread(target=kuksa_listener, daemon=True)
#         kuksa_thread.start()
#         run_cosim()



import os
import time
import threading
import logging
from fmpy import read_model_description, extract
from fmpy.fmi2 import FMU2Slave
from socket_can_client import CANClient  

# --- Logging setup ---
logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

# --- Configuration ---
VECU_AIRBAG_FMU_PATH = os.path.join('..', '..', 'Airbag_ECU', 'SiL_Specific', 'vECU_Airbag.fmu')
VSENSOR_FMU_PATH = os.path.join('..', '..', 'Airbag_ECU', 'SiL_Specific', 'vSensor.fmu')

START_TIME = 0.0
STOP_TIME = None
STEP_SIZE = 0.01

# CAN config
CAN_CHANNEL = "vcan0"
CAN_BITRATE = 500000
CAN_ID_CRASH = 0x31C       # output
CAN_ID_INJECT = 0x58A      # input

# --- Global variable ---
injectCrashValue = 0         # byte0 of CAN 0x58A


# -----------------------------------------------------------------------------
# CAN listener thread (receive CAN ID 0x58A)
# -----------------------------------------------------------------------------
def can_listener():
    """Listen for CAN ID 0x58A and update injectCrashValue."""
    global injectCrashValue

    log.info(f"[CAN-LISTENER] Opening CAN channel {CAN_CHANNEL} ...")

    can_rx = CANClient(bustype="socketcan", channel=CAN_CHANNEL, bitrate=CAN_BITRATE)

    log.info("[CAN-LISTENER] Listening for CAN ID 0x58A...")
    while True:
        msg = can_rx.recv(timeout=1.0)
        if msg is None:
            continue

        if msg.get_arbitration_id() == CAN_ID_INJECT and len(msg.get_data()) == 8:
            injectCrashValue = int(msg.get_data()[0])
            log.info(f"[CAN-LISTENER] Received CAN 0x58A → crash={injectCrashValue}")


# -----------------------------------------------------------------------------
# Co-simulation (FMUs + CAN)
# -----------------------------------------------------------------------------
def run_cosim():
    """Run Sensor + Airbag FMU, output multiple CAN messages every 10 ms."""

    # Load FMUs
    airbag_desc = read_model_description(VECU_AIRBAG_FMU_PATH)
    sensor_desc = read_model_description(VSENSOR_FMU_PATH)

    unzip_airbag = extract(VECU_AIRBAG_FMU_PATH)
    unzip_sensor = extract(VSENSOR_FMU_PATH)

    airbag_ecu = FMU2Slave(
        guid=airbag_desc.guid,
        modelIdentifier="vECU_Airbag",
        unzipDirectory=unzip_airbag
    )

    sensor_ecu = FMU2Slave(
        guid=sensor_desc.guid,
        modelIdentifier="vSensor",
        unzipDirectory=unzip_sensor
    )

    # init FMUs
    for fmu in [sensor_ecu, airbag_ecu]:
        fmu.instantiate()
        fmu.setupExperiment(startTime=START_TIME, stopTime=STOP_TIME)
        fmu.enterInitializationMode()
        fmu.exitInitializationMode()

    airbag_vr = {v.name: v.valueReference for v in airbag_desc.modelVariables}
    sensor_vr = {v.name: v.valueReference for v in sensor_desc.modelVariables}

    log.info("--- Co-Simulation Started ---")

    # CAN sender
    can_tx = CANClient(bustype="socketcan", channel=CAN_CHANNEL, bitrate=CAN_BITRATE)

    current_time = START_TIME
    last_tx_time = time.time()     # timer 

    try:
        while True:

            sensor_ecu.setInteger([sensor_vr['CrashInfo']], [injectCrashValue])
            sensor_ecu.doStep(currentCommunicationPoint=current_time, communicationStepSize=STEP_SIZE)

            # propagate sensors to airbag ECU
            sensor_values = [
                sensor_ecu.getReal([sensor_vr[f'Sensor{i}_Output']])[0]
                for i in range(1, 7)
            ]
            for i, val in enumerate(sensor_values, start=1):
                airbag_ecu.setReal([airbag_vr[f'VR_IN_SENSOR_{i}_F32']], [val])

            airbag_ecu.doStep(currentCommunicationPoint=current_time, communicationStepSize=STEP_SIZE)
            current_time += STEP_SIZE

            # --- CAN SENDING TASK  -------------------------------------
            if (time.time() - last_tx_time) >= 0.010:  # 10ms fixed rate

                # Msg 1: Crash output (4 bytes)
                data_crash = [0, 0, 0, injectCrashValue]
                can_tx.send(0x31C, data_crash)
                log.info(f"SEND 0x31C → {data_crash}")

            #     # Msg 2: Sensor summary (3 sensors -> 6 bytes)
            #     s1 = int(sensor_values[0]) & 0xFF
            #     s2 = int(sensor_values[1]) & 0xFF
            #     s3 = int(sensor_values[2]) & 0xFF
            #     data_sensor = [s1, s2, s3, 0, 0, 0]
            #     can_tx.send(0x400, data_sensor)
            #     log.info(f"SEND 0x400 → {data_sensor}")

            #     # Msg 3: Any other message you want
            #     other = [1, 2, 3, 4]
            #     can_tx.send(0x123, other)
            #     can_tx.send(0x113, other)
            #     can_tx.send(0x103, other)
            #     can_tx.send(0x13, other)
            #     can_tx.send(0x23, other)
            #     can_tx.send(0x133, other)
            #     can_tx.send(0x223, other)
            #     log.info(f"SEND 0x123 → {other}")
            #     log.info(f"SEND 0x113 → {other}")
            #     log.info(f"SEND 0x103 → {other}")
            #     log.info(f"SEND 0x13 → {other}")
            #     log.info(f"SEND 0x23 → {other}")
            #     log.info(f"SEND 0x133 → {other}")
            #     log.info(f"SEND 0x223 → {other}")

            #     last_tx_time = time.time()    # reset timer

            # time.sleep(0.001)

    except KeyboardInterrupt:
        log.info("Simulation stopped by user.")
    finally:
        can_tx.stop()
        for fmu in [sensor_ecu, airbag_ecu]:
            fmu.terminate()
            fmu.freeInstance()
        log.info("--- Simulation Finished ---")


if __name__ == "__main__":
    threading.Thread(target=can_listener, daemon=True).start()
    run_cosim()
