import pytest
from kuksa_client.grpc import VSSClient
from component_helper import *  # Import all your helper and setup functions
import time

# Define constants for reuse
KUKSA_HOST = 'localhost'
KUKSA_PORT = 55555

@pytest.fixture(scope="module")
def client():
    with VSSClient(KUKSA_HOST, KUKSA_PORT) as client:
        yield client

@pytest.fixture(autouse=True)
def initialize(client: VSSClient):
    spacing = 0.5
    init(True, spacing=spacing)
    stp_set_radar_app(client, False, spacing)

def test_case_front_crash(client: VSSClient):
    worker = [None]
    location = 'Front'
    id = 0
    duration = 10
    spacing = 0.5
    
    assert expected_camera_active(client, location, Camera_Active_ten.off_e, sampling=spacing, retry=5)
    assert expected_airbagecu_triggerwakeup(client, AirbagECU_TriggerWakeUp_ten.wake_up_e, sampling=spacing, retry=5)
    stp_set_radar_app(client, True, spacing)
    assert expected_airbagecu_triggerwakeup(client, AirbagECU_TriggerWakeUp_ten.sleep_e, sampling=spacing, retry=5)
    
    stp_set_toward(client, location, spacing)
    stp_set_in_range(client, location, spacing)
    assert expected_camera_active(client, location, Camera_Active_ten.low_rate_e, sampling=spacing, retry=5)

    stp_set_crash(client, FRONT_CRASH, spacing)
    assert expected_camera_active(client, location, Camera_Active_ten.full_rate_e, sampling=spacing, retry=5)
    print(stp_get_email_notify(client))
    start_time = time.time()
    assert expected_upload_stage(client, Upload_SetStage_ten.start_e, sampling=spacing, retry=5)

    run_upload_simulation(client, worker, id, duration, location)
    stp_set_away(client, location, spacing)
    stp_set_out_range(client, location, spacing)
    
    elapsed_expected = 20.0
    tolerant = 1.0
    assert expected_camera_active(client, location, Camera_Active_ten.off_e, sampling=spacing, timeout=elapsed_expected+tolerant)
    end_time = time.time()
    elapsed = end_time - start_time
    print(f"{location} crash: Camera active time = {elapsed:.2f} seconds")
    # Check timing constraints
    assert elapsed_expected-1.0 <= elapsed <= elapsed_expected+1.0, f"Camera active duration out of expected range: {elapsed:.2f} sec"
    
    assert expected_airbagecu_triggerwakeup(client, AirbagECU_TriggerWakeUp_ten.sleep_e, sampling=spacing, retry=5)

def test_case_leftside_crash(client: VSSClient):
    worker = [None]
    location = 'LeftSide'
    id = 0
    duration = 10
    spacing = 0.5
    
    assert expected_camera_active(client, location, Camera_Active_ten.off_e, sampling=spacing, retry=5)
    assert expected_airbagecu_triggerwakeup(client, AirbagECU_TriggerWakeUp_ten.wake_up_e, sampling=spacing, retry=5)
    stp_set_radar_app(client, True, spacing)
    assert expected_airbagecu_triggerwakeup(client, AirbagECU_TriggerWakeUp_ten.sleep_e, sampling=spacing, retry=5)
    
    stp_set_toward(client, location, spacing)
    stp_set_in_range(client, location, spacing)
    assert expected_camera_active(client, location, Camera_Active_ten.low_rate_e, sampling=spacing, retry=5)

    stp_set_crash(client, LEFTSIDE_CRASH, spacing)
    assert expected_camera_active(client, location, Camera_Active_ten.full_rate_e, sampling=spacing, retry=5)
    print(stp_get_email_notify(client))
    start_time = time.time()
    assert expected_upload_stage(client, Upload_SetStage_ten.start_e, sampling=spacing, retry=5)

    run_upload_simulation(client, worker, id, duration, location)
    stp_set_away(client, location, spacing)
    stp_set_out_range(client, location, spacing)
    
    elapsed_expected = 20.0
    tolerant = 1.0
    assert expected_camera_active(client, location, Camera_Active_ten.off_e, sampling=spacing, timeout=elapsed_expected+tolerant)
    end_time = time.time()
    elapsed = end_time - start_time
    print(f"{location} crash: Camera active time = {elapsed:.2f} seconds")
    # Check timing constraints
    assert elapsed_expected-1.0 <= elapsed <= elapsed_expected+1.0, f"Camera active duration out of expected range: {elapsed:.2f} sec"
    
    assert expected_airbagecu_triggerwakeup(client, AirbagECU_TriggerWakeUp_ten.sleep_e, sampling=spacing, retry=5)

def test_case_rightside_crash(client: VSSClient):
    worker = [None]
    location = 'RightSide'
    id = 0
    duration = 5
    spacing = 0.5
    
    assert expected_camera_active(client, location, Camera_Active_ten.off_e, sampling=spacing, retry=5)
    assert expected_airbagecu_triggerwakeup(client, AirbagECU_TriggerWakeUp_ten.wake_up_e, sampling=spacing, retry=5)
    stp_set_radar_app(client, True, spacing)
    assert expected_airbagecu_triggerwakeup(client, AirbagECU_TriggerWakeUp_ten.sleep_e, sampling=spacing, retry=5)
    
    stp_set_toward(client, location, spacing)
    stp_set_in_range(client, location, spacing)
    assert expected_camera_active(client, location, Camera_Active_ten.low_rate_e, sampling=spacing, retry=5)

    stp_set_crash(client, RIGHTSIDE_CRASH, spacing=0.5)
    assert expected_camera_active(client, location, Camera_Active_ten.full_rate_e, sampling=spacing, retry=5)
    print(stp_get_email_notify(client))
    start_time = time.time()
    assert expected_upload_stage(client, Upload_SetStage_ten.start_e, sampling=spacing, retry=5)

    run_upload_simulation(client, worker, id, duration, location)
    stp_set_away(client, location, spacing)
    stp_set_out_range(client, location, spacing)
    
    elapsed_expected = 20.0
    tolerant = 1.0
    assert expected_camera_active(client, location, Camera_Active_ten.off_e, sampling=spacing, timeout=elapsed_expected+tolerant)
    end_time = time.time()
    elapsed = end_time - start_time
    print(f"{location} crash: Camera active time = {elapsed:.2f} seconds")
    # Check timing constraints
    assert elapsed_expected-1.0 <= elapsed <= elapsed_expected+1.0, f"Camera active duration out of expected range: {elapsed:.2f} sec"
    
    assert expected_airbagecu_triggerwakeup(client, AirbagECU_TriggerWakeUp_ten.sleep_e, sampling=spacing, retry=5)

def test_case_rear_crash(client: VSSClient):
    worker = [None]
    location = 'Rear'
    id = 0
    duration = 10
    spacing = 0.5
    
    assert expected_camera_active(client, location, Camera_Active_ten.off_e, sampling=spacing, retry=5)
    assert expected_airbagecu_triggerwakeup(client, AirbagECU_TriggerWakeUp_ten.wake_up_e, sampling=spacing, retry=5)
    stp_set_radar_app(client, True, spacing)
    assert expected_airbagecu_triggerwakeup(client, AirbagECU_TriggerWakeUp_ten.sleep_e, sampling=spacing, retry=5)
    stp_set_toward(client, location, spacing)
    stp_set_in_range(client, location, spacing)
    assert expected_camera_active(client, location, Camera_Active_ten.low_rate_e, sampling=spacing, retry=5)

    stp_set_crash(client, REAR_CRASH)
    assert expected_camera_active(client, location, Camera_Active_ten.full_rate_e, sampling=spacing, retry=5)
    print(stp_get_email_notify(client))
    start_time = time.time()
    assert expected_upload_stage(client, Upload_SetStage_ten.start_e, sampling=spacing, retry=5)

    run_upload_simulation(client, worker, id, duration, location)
    stp_set_away(client, location)
    stp_set_out_range(client, location)
    
    elapsed_expected = 20.0
    tolerant = 1.0
    assert expected_camera_active(client, location, Camera_Active_ten.off_e, sampling=spacing, timeout=elapsed_expected+tolerant)
    end_time = time.time()
    elapsed = end_time - start_time
    print(f"{location} crash: Camera active time = {elapsed:.2f} seconds")
    # Check timing constraints
    assert elapsed_expected-1.0 <= elapsed <= elapsed_expected+1.0, f"Camera active duration out of expected range: {elapsed:.2f} sec"
    
    assert expected_airbagecu_triggerwakeup(client, AirbagECU_TriggerWakeUp_ten.sleep_e, sampling=spacing, retry=5)
    
def test_case_front_crash_no_radar(client: VSSClient):
    worker = [None]
    location = 'Front'
    id = 0
    duration = 10
    spacing = 0.5
    
    assert expected_airbagecu_triggerwakeup(client, AirbagECU_TriggerWakeUp_ten.wake_up_e, sampling=spacing, retry=5)
    stp_set_toward(client, location, spacing)
    stp_set_in_range(client, location, spacing)
    assert expected_camera_active(client, location, Camera_Active_ten.off_e, sampling=spacing, retry=5)
    
    stp_set_crash(client, FRONT_CRASH, spacing)
    assert expected_camera_active(client, location, Camera_Active_ten.full_rate_e, sampling=spacing, retry=5)
    print(stp_get_email_notify(client))
    start_time = time.time()
    assert expected_upload_stage(client, Upload_SetStage_ten.start_e, sampling=spacing, retry=5)

    run_upload_simulation(client, worker, id, duration, location)
    stp_set_away(client, location, spacing)
    stp_set_out_range(client, location, spacing)
    assert expected_airbagecu_triggerwakeup(client, AirbagECU_TriggerWakeUp_ten.wake_up_e, sampling=spacing, retry=5)
    
    elapsed_expected = 20.0
    tolerant = 1.0
    assert expected_camera_active(client, location, Camera_Active_ten.off_e, sampling=spacing, timeout=elapsed_expected+tolerant)
    
    end_time = time.time()
    elapsed = end_time - start_time
    print(f"{location} crash: Camera active time = {elapsed:.2f} seconds")
    # Check timing constraints
    assert elapsed_expected-1.0 <= elapsed <= elapsed_expected+1.0, f"Camera active duration out of expected range: {elapsed:.2f} sec"

def test_case_leftside_crash_no_radar(client: VSSClient):
    worker = [None]
    location = 'LeftSide'
    id = 0
    duration = 10
    spacing = 0.5
    
    assert expected_airbagecu_triggerwakeup(client, AirbagECU_TriggerWakeUp_ten.wake_up_e, sampling=spacing, retry=5)
    stp_set_toward(client, location, spacing)
    stp_set_in_range(client, location, spacing)
    assert expected_camera_active(client, location, Camera_Active_ten.off_e, sampling=spacing, retry=5)

    stp_set_crash(client, LEFTSIDE_CRASH, spacing)
    assert expected_camera_active(client, location, Camera_Active_ten.full_rate_e, sampling=spacing, retry=5)
    print(stp_get_email_notify(client))
    start_time = time.time()
    assert expected_upload_stage(client, Upload_SetStage_ten.start_e, sampling=spacing, retry=5)

    run_upload_simulation(client, worker, id, duration, location)
    stp_set_away(client, location, spacing)
    stp_set_out_range(client, location, spacing)
    assert expected_airbagecu_triggerwakeup(client, AirbagECU_TriggerWakeUp_ten.wake_up_e, sampling=spacing, retry=5)
    
    elapsed_expected = 20.0
    tolerant = 1.0
    assert expected_camera_active(client, location, Camera_Active_ten.off_e, sampling=spacing, timeout=elapsed_expected+tolerant)
    
    end_time = time.time()
    elapsed = end_time - start_time
    print(f"{location} crash: Camera active time = {elapsed:.2f} seconds")
    # Check timing constraints
    assert elapsed_expected-1.0 <= elapsed <= elapsed_expected+1.0, f"Camera active duration out of expected range: {elapsed:.2f} sec"

def test_case_rightside_crash_no_radar(client: VSSClient):
    worker = [None]
    location = 'RightSide'
    id = 0
    duration = 5
    spacing = 0.5
    
    assert expected_airbagecu_triggerwakeup(client, AirbagECU_TriggerWakeUp_ten.wake_up_e, sampling=spacing, retry=5)
    stp_set_toward(client, location, spacing)
    stp_set_in_range(client, location, spacing)
    assert expected_camera_active(client, location, Camera_Active_ten.off_e, sampling=spacing, retry=5)

    stp_set_crash(client, RIGHTSIDE_CRASH, spacing=0.5)
    assert expected_camera_active(client, location, Camera_Active_ten.full_rate_e, sampling=spacing, retry=5)
    print(stp_get_email_notify(client))
    start_time = time.time()
    assert expected_upload_stage(client, Upload_SetStage_ten.start_e, sampling=spacing, retry=5)

    run_upload_simulation(client, worker, id, duration, location)
    stp_set_away(client, location, spacing)
    stp_set_out_range(client, location, spacing)
    assert expected_airbagecu_triggerwakeup(client, AirbagECU_TriggerWakeUp_ten.wake_up_e, sampling=spacing, retry=5)
    
    elapsed_expected = 20.0
    tolerant = 1.0
    assert expected_camera_active(client, location, Camera_Active_ten.off_e, sampling=spacing, timeout=elapsed_expected+tolerant)
    
    end_time = time.time()
    elapsed = end_time - start_time
    print(f"{location} crash: Camera active time = {elapsed:.2f} seconds")
    # Check timing constraints
    assert elapsed_expected-1.0 <= elapsed <= elapsed_expected+1.0, f"Camera active duration out of expected range: {elapsed:.2f} sec"

def test_case_rear_crash_no_radar(client: VSSClient):
    worker = [None]
    location = 'Rear'
    id = 0
    duration = 10
    spacing = 0.5
    
    assert expected_airbagecu_triggerwakeup(client, AirbagECU_TriggerWakeUp_ten.wake_up_e, sampling=spacing, retry=5)
    stp_set_toward(client, location, spacing)
    stp_set_in_range(client, location, spacing)
    assert expected_camera_active(client, location, Camera_Active_ten.off_e, sampling=spacing, retry=5)

    stp_set_crash(client, REAR_CRASH)
    assert expected_camera_active(client, location, Camera_Active_ten.full_rate_e, sampling=spacing, retry=5)
    print(stp_get_email_notify(client))
    start_time = time.time()
    assert expected_upload_stage(client, Upload_SetStage_ten.start_e, sampling=spacing, retry=5)

    run_upload_simulation(client, worker, id, duration, location)
    stp_set_away(client, location)
    stp_set_out_range(client, location)
    assert expected_airbagecu_triggerwakeup(client, AirbagECU_TriggerWakeUp_ten.wake_up_e, sampling=spacing, retry=5)
    
    elapsed_expected = 20.0
    tolerant = 1.0
    assert expected_camera_active(client, location, Camera_Active_ten.off_e, sampling=spacing, timeout=elapsed_expected+tolerant)
    
    end_time = time.time()
    elapsed = end_time - start_time
    print(f"{location} crash: Camera active time = {elapsed:.2f} seconds")
    # Check timing constraints
    assert elapsed_expected-1.0 <= elapsed <= elapsed_expected+1.0, f"Camera active duration out of expected range: {elapsed:.2f} sec"