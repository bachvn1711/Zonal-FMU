import asyncio
import logging
from kuksa_client.grpc import VSSClient
from concurrent.futures import ThreadPoolExecutor
import asyncio
from signal_vss_subscribe_module import VSSSubscriber

# Usage example (main async routine)
async def main():
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    vss_signal_list = [
        "Vehicle.Chassis.ParkingBrake.IsEngaged",
        "Vehicle.Exterior.Radar.Front.IsObjectInRange",
        "Vehicle.Exterior.Radar.Rear.IsObjectInRange",
        "Vehicle.Exterior.Radar.LeftSide.IsObjectInRange",
        "Vehicle.Exterior.Radar.RightSide.IsObjectInRange",
        "Vehicle.Exterior.Radar.Front.ObjectDirection",
        "Vehicle.Exterior.Radar.Rear.ObjectDirection",
        "Vehicle.Exterior.Radar.LeftSide.ObjectDirection",
        "Vehicle.Exterior.Radar.RightSide.ObjectDirection",
        "Vehicle.Exterior.Radar.Application.IsEnabled",
        "Vehicle.Exterior.Camera.Front.Activate",
        "Vehicle.Exterior.Camera.Rear.Activate",
        "Vehicle.Exterior.Camera.LeftSide.Activate",
        "Vehicle.Exterior.Camera.RightSide.Activate",
        "Vehicle.LocalStorage.WriteFileName",
        "Vehicle.Connectivity.Emergency.Notify.Email",
    #     "Vehicle.Connectivity.Emergency.Notify.SMS",
        "Vehicle.Connectivity.Emergency.Upload.Stage",
        "Vehicle.Connectivity.Emergency.Upload.Status",
        "Vehicle.CrashOutput.InjectionCrashType",
        "Vehicle.CrashOutput.DetectionCrashType",
        "Vehicle.CrashOutput.AirbagECU.TriggerWakeUp",
        "Vehicle.Cabin.Infotainment.HitAndRun.Activate",
    ]

    subscriber = VSSSubscriber()
    await subscriber.start(vss_signal_list)

if __name__ == "__main__":
    asyncio.run(main())

# python C:\Users\NOD9HC\Downloads\DonNguyen\basis_commands\python\InfrantAirbagECU\HieuBui\hit_and_run\Sub_System\Vehicle_Computer\Business_Logic\vss_signal_test\test_aio_subscriber_VSS_signal.py
