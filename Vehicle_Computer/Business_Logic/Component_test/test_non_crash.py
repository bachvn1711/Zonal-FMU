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

def test_case_parallel_parking(client):
    spacing = 0.5
    stp_set_toward(client,'Front',spacing)
    stp_set_in_range(client,'Front',spacing)
    assert expected_camera_active(client,'Front',expected=Camera_Active_ten.low_rate_e,sampling=spacing,retry=5)
    stp_set_out_range(client,'Front',spacing)
    assert expected_camera_active(client, 'Front',expected=Camera_Active_ten.off_e, sampling=spacing,retry=5)

    stp_set_toward(client,'LeftSide',spacing)
    stp_set_in_range(client,'LeftSide',spacing)
    assert expected_camera_active(client,'LeftSide',expected=Camera_Active_ten.low_rate_e,sampling=spacing,retry=5)
    stp_set_standstill(client,'LeftSide',spacing)
    start_time = time.time()
    elapsed_expected = 10.0
    assert expected_camera_active(client, 'LeftSide',expected=Camera_Active_ten.off_e, sampling=spacing,timeout=elapsed_expected+1.0)
    end_time = time.time()
    elapsed = end_time - start_time
    print(f"{'LeftSide'} pre-capture: Camera active time = {elapsed:.2f} seconds")

    # Check timing constraints
    assert elapsed_expected-1.0 <= elapsed <= elapsed_expected+1.0, f"Camera active duration out of expected range: {elapsed:.2f} sec"

    stp_set_away(client,'LeftSide',spacing)
    assert expected_camera_active(client, 'LeftSide',expected=Camera_Active_ten.low_rate_e, sampling=spacing,retry=5)
    stp_set_out_range(client,'LeftSide',spacing)

    stp_set_away(client,'Rear',spacing)
    stp_set_in_range(client,'Rear',spacing)
    assert expected_camera_active(client, 'Rear',expected=Camera_Active_ten.low_rate_e, sampling=spacing,retry=5)
    stp_set_out_range(client,'Rear',spacing)
    assert expected_camera_active(client, 'Rear',expected=Camera_Active_ten.off_e, sampling=spacing,retry=5)

def test_case_parallel_passing(client):
    spacing = 0.5
    stp_set_toward(client,'Front',spacing)
    stp_set_in_range(client,'Front',spacing)
    assert expected_camera_active(client,'Front',expected=Camera_Active_ten.low_rate_e,sampling=spacing,retry=5)
    stp_set_out_range(client,'Front',spacing)
    assert expected_camera_active(client, 'Front',expected=Camera_Active_ten.off_e, sampling=spacing,retry=5)

    stp_set_toward(client,'LeftSide',spacing)
    stp_set_in_range(client,'LeftSide',spacing)
    assert expected_camera_active(client,'LeftSide',expected=Camera_Active_ten.low_rate_e,sampling=spacing,retry=5)
    stp_set_away(client,'LeftSide',spacing)
    assert expected_camera_active(client, 'LeftSide',expected=Camera_Active_ten.low_rate_e, sampling=spacing,retry=5)
    stp_set_out_range(client,'LeftSide',spacing)

    stp_set_away(client,'Rear',spacing)
    stp_set_in_range(client,'Rear',spacing)
    assert expected_camera_active(client, 'Rear',expected=Camera_Active_ten.low_rate_e, sampling=spacing,retry=5)
    stp_set_out_range(client,'Rear',spacing)
    assert expected_camera_active(client, 'Rear',expected=Camera_Active_ten.off_e, sampling=spacing,retry=5)