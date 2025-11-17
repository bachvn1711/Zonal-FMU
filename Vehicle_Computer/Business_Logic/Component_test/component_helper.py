# --------------------------------------------------------------------------------
# Author: EXTERNAL Truong Quang Thinh (EMTEK, MS/PJ-EAB-IDEA1)
# Date: July-2025
# Project: Hit and Run
# Purpose: Component testing for Business logic of HnR main app
# --------------------------------------------------------------------------------
'''
Note:
The Notify Email is not using
Multi-Crash is not working yet
'''

# podman run -it --rm --network kuksa ghcr.io/eclipse-kuksa/kuksa-databroker-cli:main --server HnR:55555

from time import sleep
from enum import IntEnum
from typing import Optional
import threading

from kuksa_client.grpc import VSSClient
from kuksa_client.grpc import Datapoint

VSS_ALL = [
    'Vehicle.Chassis.ParkingBrake.IsEngaged',
    'Vehicle.Exterior.Radar.Front.IsObjectInRange',
    'Vehicle.Exterior.Radar.Rear.IsObjectInRange',
    'Vehicle.Exterior.Radar.LeftSide.IsObjectInRange',
    'Vehicle.Exterior.Radar.RightSide.IsObjectInRange',
    'Vehicle.Exterior.Radar.Front.ObjectDirection',
    'Vehicle.Exterior.Radar.Rear.ObjectDirection',
    'Vehicle.Exterior.Radar.LeftSide.ObjectDirection',
    'Vehicle.Exterior.Radar.RightSide.ObjectDirection',
    'Vehicle.Exterior.Radar.Application.IsEnabled',
    'Vehicle.Exterior.Camera.Front.Activate',
    'Vehicle.Exterior.Camera.Rear.Activate',
    'Vehicle.Exterior.Camera.LeftSide.Activate',
    'Vehicle.Exterior.Camera.RightSide.Activate',
    'Vehicle.LocalStorage.WriteFileName',
    'Vehicle.Connectivity.Emergency.Notify.Email',
    'Vehicle.Connectivity.Emergency.Upload.Stage',
    'Vehicle.Connectivity.Emergency.Upload.Status',
    'Vehicle.CrashOutput.InjectionCrashType',
    'Vehicle.CrashOutput.DetectionCrashType',
    'Vehicle.CrashOutput.AirbagECU.TriggerWakeUp',
    'Vehicle.Cabin.Infotainment.HitAndRun.Activate',
]

VSS_RADAR_RANGE = [
    'Vehicle.Exterior.Radar.Front.IsObjectInRange',
    'Vehicle.Exterior.Radar.Rear.IsObjectInRange',
    'Vehicle.Exterior.Radar.LeftSide.IsObjectInRange',
    'Vehicle.Exterior.Radar.RightSide.IsObjectInRange',
]
VSS_RADAR_DIR = [
    'Vehicle.Exterior.Radar.Front.ObjectDirection',
    'Vehicle.Exterior.Radar.Rear.ObjectDirection',
    'Vehicle.Exterior.Radar.LeftSide.ObjectDirection',
    'Vehicle.Exterior.Radar.RightSide.ObjectDirection'
]

RADAR_RANGE_INIT = {signal: Datapoint(0) for signal in VSS_RADAR_RANGE}
RADAR_DIR_INIT = {signal: Datapoint(3) for signal in VSS_RADAR_DIR}
RADAR_APP_INIT = {'Vehicle.Exterior.Radar.Application.IsEnabled': Datapoint(0)}

HNR_INIT = {'Vehicle.Cabin.Infotainment.HitAndRun.Activate': Datapoint(0)}

MEDIA_INIT = {'Vehicle.Connectivity.Emergency.Upload.Status': Datapoint(0),
              'Vehicle.Connectivity.Emergency.Upload.Stage': Datapoint(0)}

CRASH_INIT = {'Vehicle.CrashOutput.InjectionCrashType': Datapoint(0)}


kuksaDataBroker_IP = 'localhost'
kuksaDataBroker_Port = 55555
signals_from_kuksha = None
signals_to_kuksha = None

VALID_BIT = 0x7F
FRONT_CRASH = 0x11
LEFTSIDE_CRASH = 0x12
RIGHTSIDE_CRASH = 0x14
REAR_CRASH = 0x18
MICRO_CRASH = 0x10

class system_stage_ten(IntEnum):
    off_e = 0
    standby_e = 1
    precap_e = 2
    precap_wait_e = 3
    crashcap_e = 4
    postcrash_e = 5

class ParkingBrake_IsEngaged_ten(IntEnum):
    no_e = 0
    yes_e = 1
    NA_e = 2

class HitAndRun_Activate_ten(IntEnum):
    off_e = 0
    on_e = 1
    NA_e = 2

class Camera_Active_ten(IntEnum):
    off_e = 0
    low_rate_e = 1
    full_rate_e = 2
    NA_e = 3

class Radar_IsObjectInRange_ten(IntEnum):
    no_e = 0
    yes_e = 1
    NA_e = 2

class Radar_ObjectDirection_ten(IntEnum):
    standstill_e = 0
    toward_e = 1
    away_e = 2
    NA_e = 3

class Radar_ObjecInMotion_ten(IntEnum):
    no_e = 0
    yes_e = 1
    NA_e = 3

class Upload_SetStage_ten(IntEnum):
    ready_e = 0
    start_e = 1
    busy_e = 2
    NA_e = 3

class Upload_Status_ten(IntEnum):
    ready_e = 0
    start_e = 1
    busy_e = 2
    NA_e = 3

class Location_ten(IntEnum):
    front_e = 0
    rear_e = 1
    leftside_e = 2
    rightside_e = 3

class Timer_Type_ten(IntEnum):
    precap_e = 2
    crashcap_e = 4

class AirbagECU_TriggerWakeUp_ten(IntEnum):
    sleep_e = 0
    wake_up_e = 1
    NA_e = 2

def print_stp(
    *values: object,
    sep: str | None = " ",
    end: str | None = "\n",
    muted: bool
) -> None:
    if not(muted):
        print(*values,sep,end)

def get_all(client:VSSClient) -> None:
    global signals_from_kuksha
    signals_from_kuksha = client.get_current_values(VSS_ALL)

def stp_set_init_all(client:VSSClient, spacing: float = 1.0) -> None:
    print('stp_set_init_all')

    stp_set_hnr_on(client,spacing)

    for key, value in RADAR_DIR_INIT.items():      
        client.set_current_values({key:value})
        sleep(spacing)

    for key, value in RADAR_RANGE_INIT.items():      
        client.set_current_values({key:value})
        sleep(spacing)
    
    client.set_current_values(RADAR_APP_INIT)
    sleep(spacing)

    for media_signal in MEDIA_INIT.items():
        client.set_current_values(media_signal)
        sleep(spacing)

    client.set_current_values(CRASH_INIT)
    sleep(spacing)

    client.set_current_values(HNR_INIT)
    sleep(spacing)

def stp_set_hnr_on_and_init(client:VSSClient, spacing: float = 1.0) -> None:
    print('stp_set_hnr_on_and_init')

    stp_set_hnr_on(client,spacing)

    for key, value in RADAR_DIR_INIT.items():      
        client.set_current_values({key:value})
        sleep(spacing)

    for key, value in RADAR_RANGE_INIT.items():      
        client.set_current_values({key:value})
        sleep(spacing)
    
    client.set_current_values(RADAR_APP_INIT)
    sleep(spacing)

    for  key, value in MEDIA_INIT.items():
        client.set_current_values({key:value})
        sleep(spacing)

    client.set_current_values(CRASH_INIT)
    sleep(spacing)

def stp_set_hnr_off(client:VSSClient, spacing: float = 1.0) -> None:
    print('stp_set_hnr_off')
    _vss = 'Vehicle.Cabin.Infotainment.HitAndRun.Activate'
    client.set_current_values({_vss: Datapoint(HitAndRun_Activate_ten.off_e)})
    sleep(spacing)

def stp_set_hnr_on(client:VSSClient, spacing: float = 1.0) -> None:
    print('stp_set_hnr_on')
    _vss = 'Vehicle.Cabin.Infotainment.HitAndRun.Activate'
    client.set_current_values({_vss: Datapoint(HitAndRun_Activate_ten.on_e)})
    sleep(spacing)

def stp_set_radar_off(client:VSSClient, spacing: float = 1.0) -> None:
    print('stp_set_radar_on')
    _vss = 'Vehicle.Exterior.Radar.Application.IsEnabled'
    client.set_current_values({_vss: Datapoint(False)})
    sleep(spacing)

def stp_set_radar_on(client:VSSClient, spacing: float = 1.0) -> None:
    print('stp_set_radar_on')
    _vss = 'Vehicle.Exterior.Radar.Application.IsEnabled'
    client.set_current_values({_vss: Datapoint(True)})
    sleep(spacing)

def stp_set_out_range(client:VSSClient,location:str, spacing: float = 1.0) -> None:
    print('stp_set_out_range:',location)
    _vss = 'Vehicle.Exterior.Radar.{}.IsObjectInRange'.format(location)
    client.set_current_values({_vss: Datapoint(Radar_IsObjectInRange_ten.no_e)})
    sleep(spacing)

def stp_get_camera_active(client:VSSClient,location:str) -> Camera_Active_ten:
    print_stp('stp_get_camera_active',muted=True)
    _vss = 'Vehicle.Exterior.Camera.{}.Activate'.format(location)
    _value = client.get_current_values([_vss])
    return Camera_Active_ten(_value.get(_vss).value)

def stp_set_in_range(client:VSSClient,location:str, spacing: float = 1.0) -> None:
    print('stp_set_in_range:',location)
    _vss = 'Vehicle.Exterior.Radar.{}.IsObjectInRange'.format(location)
    client.set_current_values({_vss: Datapoint(Radar_IsObjectInRange_ten.yes_e)})
    sleep(spacing)

def stp_set_standstill(client:VSSClient,location:str, spacing: float = 1.0) -> None:
    print('stp_set_standstill:',location)
    _vss = 'Vehicle.Exterior.Radar.{}.ObjectDirection'.format(location)
    client.set_current_values({_vss: Datapoint(0)})
    sleep(spacing)
    
def stp_set_toward(client:VSSClient,location:str, spacing: float = 1) -> None:
    print('stp_set_toward:',location)
    _vss = 'Vehicle.Exterior.Radar.{}.ObjectDirection'.format(location)
    client.set_current_values({_vss: Datapoint(1)})
    sleep(spacing)

def stp_set_away(client:VSSClient,location:str, spacing: float = 1) -> None:
    print('stp_set_away:',location)
    _vss = 'Vehicle.Exterior.Radar.{}.ObjectDirection'.format(location)
    client.set_current_values({_vss: Datapoint(2)})
    sleep(spacing)
    
def stp_set_crash(client:VSSClient,crash_type:int, spacing: float = 1.0) -> None:
    print('stp_set_crash:',crash_type)
    client.set_current_values({'Vehicle.CrashOutput.InjectionCrashType': Datapoint(crash_type)})
    sleep(0.5)
    client.set_current_values(CRASH_INIT)

    location = ""
    match crash_type:
        case 0x11:
            location = "Front"
        case 0x12:
            location = "LeftSide"
        case 0x14:
            location = "RightSide"
        case 0x18:
            location = "Rear"
        case _:
            pass

    sleep(spacing)
    
def stp_set_upload_status(client:VSSClient, status:Upload_Status_ten, spacing: float = 1.0) -> None:
    print('stp_set_upload_status:',status)
    client.set_current_values({'Vehicle.Connectivity.Emergency.Upload.Status': Datapoint(status)})
    sleep(spacing)
    
def stp_set_upload_stage(client:VSSClient, stage:Upload_SetStage_ten, spacing: float = 1.0) -> None:
    print('stp_set_upload_stage:',stage)
    _vss = 'Vehicle.Connectivity.Emergency.Upload.Stage'
    client.set_current_values({_vss: Datapoint(stage)})
    sleep(spacing)
    
def stp_get_upload_stage(client:VSSClient) -> Upload_SetStage_ten:
    print('stp_get_upload_stage')
    _vss = 'Vehicle.Connectivity.Emergency.Upload.Stage'
    _value = client.get_current_values([_vss])
    return Upload_SetStage_ten(_value.get(_vss).value)

def stp_set_radar_app(client:VSSClient, stage:bool, spacing: float = 1) -> None:
    print('stp_set_radar_app:',stage)
    _vss = 'Vehicle.Exterior.Radar.Application.IsEnabled'
    client.set_current_values({_vss: Datapoint(stage)})
    sleep(spacing)

def stp_get_airbagecu_triggerwakeup(client:VSSClient) -> AirbagECU_TriggerWakeUp_ten:
    print('stp_get_airbagecu_triggerwakeup')
    _vss = 'Vehicle.CrashOutput.AirbagECU.TriggerWakeUp'
    _value = client.get_current_values([_vss])
    return AirbagECU_TriggerWakeUp_ten(_value.get(_vss).value)

def stp_get_email_notify(client:VSSClient) -> str:
    print('stp_get_email_notify')
    _vss = 'Vehicle.Connectivity.Emergency.Notify.Email'
    _value = client.get_current_values([_vss])
    return str(_value.get(_vss).value)

def stp_upload_simulate(client:VSSClient, duration: float, location: str) -> None:
    try:
        with VSSClient(kuksaDataBroker_IP, kuksaDataBroker_Port) as client:
            while stp_get_upload_stage(client) is not Upload_SetStage_ten.start_e:
                sleep(1)
            while stp_get_camera_active(client,location) is not Camera_Active_ten.off_e:
                sleep(1)
            stp_set_upload_status(client, Upload_Status_ten.busy_e)
            sleep(duration)
            stp_set_upload_status(client, Upload_Status_ten.ready_e)
    except Exception as e:
        print(f"An error occurred: {e}")

def expected_camera_active(client:VSSClient,
                           location:str,
                           expected:Camera_Active_ten,
                           sampling:float = 1.0,
                           retry: Optional[int] = None,
                           timeout: Optional[float] = None
                           ) -> bool:
    """
    Waits for the signal to reach an expected state.

    Use either `retry` or `timeout`, not both.
    - retry: number of attempts
    - timeout: total time to wait in seconds
    """
    if retry is not None and timeout is not None:
        raise ValueError("Use only one of 'retry' or 'timeout', not both.")

    max_attempts = retry if retry is not None else int(timeout / sampling) if timeout is not None else 5

    for _ in range(max_attempts):
        actual = stp_get_camera_active(client,location)
        if actual is expected:
            return True
        sleep(sampling)
    return False
    
def expected_upload_stage(client:VSSClient,
                           expected:Upload_SetStage_ten,
                           sampling:float = 1.0,
                           retry: Optional[int] = None,
                           timeout: Optional[float] = None
                           ) -> bool:
    """
    Waits for the signal to reach an expected state.

    Use either `retry` or `timeout`, not both.
    - retry: number of attempts
    - timeout: total time to wait in seconds
    """
    if retry is not None and timeout is not None:
        raise ValueError("Use only one of 'retry' or 'timeout', not both.")

    max_attempts = retry if retry is not None else int(timeout / sampling) if timeout is not None else 5

    for _ in range(max_attempts):
        actual = stp_get_upload_stage(client)
        if actual is expected:
            return True
        sleep(sampling)
    return False

def expected_airbagecu_triggerwakeup(client:VSSClient,
                           expected:AirbagECU_TriggerWakeUp_ten,
                           sampling:float = 1.0,
                           retry: Optional[int] = None,
                           timeout: Optional[float] = None
                           ) -> bool:
    """
    Waits for the signal to reach an expected state.

    Use either `retry` or `timeout`, not both.
    - retry: number of attempts
    - timeout: total time to wait in seconds
    """
    if retry is not None and timeout is not None:
        raise ValueError("Use only one of 'retry' or 'timeout', not both.")

    max_attempts = retry if retry is not None else int(timeout / sampling) if timeout is not None else 5

    for _ in range(max_attempts):
        actual = stp_get_airbagecu_triggerwakeup(client)
        if actual is expected:
            return True
        sleep(sampling)
    return False
def run_upload_simulation(client:VSSClient,thread:list,id:int,duration:float,location:str) -> None:
    thread[id] = threading.Thread(target=stp_upload_simulate, args=(client, duration, location))
    thread[id].start()

def init(on_hnr: bool = True, spacing: float = 1.0) -> None:
    try:
        with VSSClient(kuksaDataBroker_IP, kuksaDataBroker_Port) as client:
            if on_hnr:
                stp_set_hnr_on_and_init(client, spacing)
            else:
                stp_set_init_all(client, spacing)
    except Exception as e:
        print(f"An error occurred: {e}")

# ssh://git@sourcecode.socialcoding.bosch.com:7999/~bhu1hc/hit_and_run.git


