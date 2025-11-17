import pytest
from time import sleep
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
def initialize(client):
    spacing = 0.5
    init(True, spacing=spacing)
    stp_set_radar_app(client, True,spacing)

def test_case_multiple_crash(client):
    print("THIS TEST CASE IS UNDER IMPLEMENTATION")
    worker = [None, None]
    stp_set_radar_app(client, True)

    # Front Crash
    stp_set_in_range(client, 'Front')
    assert expected_camera_active(client, 'Front', Camera_Active_ten.low_rate_e)
    stp_set_toward(client, 'Front')
    stp_set_crash(client, FRONT_CRASH)
    assert expected_camera_active(client, 'Front', Camera_Active_ten.full_rate_e, sampling=1.0, retry=5)
    assert expected_upload_stage(client, Upload_SetStage_ten.start_e, sampling=1.0, retry=5)
    run_upload_simulation(client, worker, 0, 25, 'Front')

    # Left Side Crash
    stp_set_in_range(client, 'LeftSide')
    assert expected_camera_active(client, 'LeftSide', Camera_Active_ten.low_rate_e)
    stp_set_toward(client, 'LeftSide')
    stp_set_crash(client, LEFTSIDE_CRASH)
    run_upload_simulation(client, worker, 1, 10, 'LeftSide')
    assert expected_camera_active(client, 'LeftSide', Camera_Active_ten.full_rate_e, sampling=1.0, retry=5)
    assert expected_upload_stage(client, Upload_SetStage_ten.start_e, sampling=1.0, retry=5)

    # Clean-up
    stp_set_away(client, 'LeftSide')
    stp_set_out_range(client, 'LeftSide')
    stp_set_away(client, 'Front')
    stp_set_out_range(client, 'Front')

def test_case_parallel_crash(client):
    print("THIS TEST CASE IS UNDER IMPLEMENTATION")