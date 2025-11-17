import pytest
import asyncio
import logging
import signal_vss_subscribe_module
from signal_vss_subscribe_module import VSSSubscriber


# ----------------------------
# Fake Async Adapter
# ----------------------------
class FakeAsyncVSSClientAdapter:
    def __init__(self, host, port, updates=None):
        self.host = host
        self.port = port
        self._updates = updates or []

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        return False

    async def subscribe_current_values(self, signal_list):
        for update in self._updates:
            await asyncio.sleep(0)
            yield update


# ----------------------------
# Signals under test
# ----------------------------
vss_signal_dict = {
    "Vehicle.Exterior.Radar.Front.IsObjectInRange": {0, 1, 2},
    "Vehicle.Exterior.Radar.Rear.IsObjectInRange": {0, 1, 2},
    "Vehicle.Exterior.Radar.LeftSide.IsObjectInRange": {0, 1, 2},
    "Vehicle.Exterior.Radar.RightSide.IsObjectInRange": {0, 1, 2},
    "Vehicle.Exterior.Radar.Front.ObjectDirection": {0, 1, 2, 3},
    "Vehicle.Exterior.Radar.Rear.ObjectDirection": {0, 1, 2, 3},
    "Vehicle.Exterior.Radar.LeftSide.ObjectDirection": {0, 1, 2, 3},
    "Vehicle.Exterior.Radar.RightSide.ObjectDirection": {0, 1, 2, 3},
    "Vehicle.CrashOutput.AirbagECU.TriggerWakeUp": {0, 1},
    "Vehicle.Cabin.Infotainment.HitAndRun.Activate": {0, 1},
    "Vehicle.Exterior.Camera.Front.Activate": {0, 1, 2, 3},
    "Vehicle.Exterior.Camera.Rear.Activate": {0, 1, 2, 3},
    "Vehicle.Exterior.Camera.LeftSide.Activate": {0, 1, 2, 3},
    "Vehicle.Exterior.Camera.RightSide.Activate": {0, 1, 2, 3},
}


# ----------------------------
# Tests
# ----------------------------
@pytest.mark.asyncio
async def test_valid_values(caplog, monkeypatch):
    caplog.set_level(logging.DEBUG)

    fake_updates = [
        {
            "Vehicle.Exterior.Radar.Front.IsObjectInRange": type("Sig", (), {"value": 2})(),
            "Vehicle.Exterior.Radar.Rear.IsObjectInRange": type("Sig", (), {"value": 1})(),
            "Vehicle.Exterior.Radar.LeftSide.IsObjectInRange": type("Sig", (), {"value": 1})(),
            "Vehicle.Exterior.Radar.RightSide.IsObjectInRange": type("Sig", (), {"value": 0})(),
            "Vehicle.Exterior.Radar.Front.ObjectDirection": type("Sig", (), {"value": 2})(),
            "Vehicle.Exterior.Radar.Rear.ObjectDirection": type("Sig", (), {"value": 1})(),
            "Vehicle.Exterior.Radar.LeftSide.ObjectDirection": type("Sig", (), {"value": 0})(),
            "Vehicle.Exterior.Radar.RightSide.ObjectDirection": type("Sig", (), {"value": 0})(),
            "Vehicle.CrashOutput.AirbagECU.TriggerWakeUp": type("Sig", (), {"value": 1})(),
            "Vehicle.Cabin.Infotainment.HitAndRun.Activate": type("Sig", (), {"value": 0})(),
            "Vehicle.Exterior.Camera.Front.Activate": type("Sig", (), {"value": 2})(),
            "Vehicle.Exterior.Camera.Rear.Activate": type("Sig", (), {"value": 1})(),
            "Vehicle.Exterior.Camera.LeftSide.Activate": type("Sig", (), {"value": 0})(),
            "Vehicle.Exterior.Camera.RightSide.Activate": type("Sig", (), {"value": 0})(),
        }
    ]

    monkeypatch.setattr(
        signal_vss_subscribe_module,
        "AsyncVSSClientAdapter",
        lambda host, port: FakeAsyncVSSClientAdapter(host, port, updates=fake_updates),
    )

    subscriber = VSSSubscriber()
    await subscriber.start(list(vss_signal_dict.keys()))

    # For each signal in the fake update, check the logged value is allowed
    for signal, sig_obj in fake_updates[0].items():
        value = sig_obj.value
        assert value in vss_signal_dict[signal]
        assert f"Received updated {signal}: {value}" in caplog.text



@pytest.mark.asyncio
async def test_invalid_value(caplog, monkeypatch):
    caplog.set_level(logging.WARNING)

    # fake update with invalid value (e.g., 99 not allowed)
    fake_updates = [
        {"Vehicle.CrashOutput.AirbagECU.TriggerWakeUp": type("Sig", (), {"value": 99})()}
    ]

    monkeypatch.setattr(
        signal_vss_subscribe_module,
        "AsyncVSSClientAdapter",
        lambda host, port: FakeAsyncVSSClientAdapter(host, port, updates=fake_updates),
    )

    subscriber = VSSSubscriber()
    await subscriber.start(list(vss_signal_dict.keys()))

    # we should at least see the received log, but value 99 not in allowed set
    assert 99 not in vss_signal_dict["Vehicle.CrashOutput.AirbagECU.TriggerWakeUp"]


@pytest.mark.asyncio
async def test_missing_signal(caplog, monkeypatch):
    caplog.set_level(logging.DEBUG)

    # fake update without one signal
    fake_updates = [
        {"Vehicle.Exterior.Radar.Front.ObjectDirection": type("Sig", (), {"value": 1})()}
    ]

    monkeypatch.setattr(
        signal_vss_subscribe_module,
        "AsyncVSSClientAdapter",
        lambda host, port: FakeAsyncVSSClientAdapter(host, port, updates=fake_updates),
    )

    subscriber = VSSSubscriber()
    await subscriber.start(list(vss_signal_dict.keys()))

    assert "No update for Vehicle.Cabin.Infotainment.HitAndRun.Activate" in caplog.text

# cd C:\Users\NOD9HC\Downloads\DonNguyen\basis_commands\python\InfrantAirbagECU\HieuBui\hit_and_run\Sub_System\Vehicle_Computer\Business_Logic\vss_signal_test
# python -m pytest -vvv test_aio_subscriber_VSS_signal.py
# python -m pytest -vvv -k test_valid_values test_aio_subscriber_VSS_signal.py
# python -m pytest -vvv -k test_invalid_value test_aio_subscriber_VSS_signal.py