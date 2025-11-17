# --------------------------------------------------------------------------------
# Author: EXTERNAL Truong Quang Thinh (EMTEK, MS/PJ-EAB-IDEA1)
# Date: Aug-2025
# Project: Hit and Run
# Purpose: Implement the business logic of the Hit and Run feature 
#          by handling several vehicle sensor signals and camera actuators
# License: T.B.D by Thang Nguyen (MS/EAB-VM)
# --------------------------------------------------------------------------------

import time
import asyncio
import signal

from enum import IntEnum
from typing import Dict,Set,List
from sdv.vdb.reply import DataPointReply
from sdv.vehicle_app import VehicleApp
from vehicle import Vehicle, vehicle
from functools import partial
from typing import Callable, Any
from kuksa_client.grpc import VSSClient
from kuksa_client.grpc import Datapoint

class code_stage_ten(IntEnum):
    development_e = 0
    testing_e = 1
    release_e = 2

all_stage = [code_stage_ten.development_e,code_stage_ten.testing_e,code_stage_ten.release_e]

CODE_STAGE = code_stage_ten.development_e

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

class RadarData_class:
    def __init__(self, location:Location_ten):
        self.IsObjectInRange: Radar_IsObjectInRange_ten = Radar_IsObjectInRange_ten.NA_e
        self.ObjectDirection: Radar_ObjectDirection_ten = Radar_ObjectDirection_ten.NA_e
        self.Location = location
    
    def reset(self):
        self.IsObjectInRange: Radar_IsObjectInRange_ten = Radar_IsObjectInRange_ten.NA_e
        self.ObjectDirection: Radar_ObjectDirection_ten = Radar_ObjectDirection_ten.NA_e

class Radar_class:
    def __init__(self):
        self.Front = RadarData_class(Location_ten.front_e)
        self.Rear = RadarData_class(Location_ten.rear_e)
        self.LeftSide = RadarData_class(Location_ten.leftside_e)
        self.RightSide = RadarData_class(Location_ten.rightside_e)

    def reset_all(self):
        self.Front.reset()
        self.Rear.reset()
        self.LeftSide.reset()
        self.RightSide.reset()

    def __iter__(self):
        return iter([
            ("Front", self.Front),
            ("Rear", self.Rear),
            ("LeftSide", self.LeftSide),
            ("RightSide", self.RightSide),
        ])

def dir_to_motion(obj_dir_en: Radar_ObjectDirection_ten) -> Radar_ObjecInMotion_ten:
    if(obj_dir_en is Radar_ObjectDirection_ten.standstill_e or obj_dir_en is Radar_ObjectDirection_ten.NA_e):
        return Radar_ObjecInMotion_ten.no_e
    else:
        return Radar_ObjecInMotion_ten.yes_e

def print_terminal(arg, code_stage: [code_stage_ten] = [code_stage_ten.development_e,code_stage_ten.testing_e]) -> None: 
    if CODE_STAGE in code_stage:
        print(arg)

class AsyncTimer_class:
    def __init__(self, delay, callback):
        self.delay = delay
        self.callback = callback
        self._task = None  # Holds the running asyncio task

    async def _timer_task(self):
        """Private method to wait for the delay and then call the callback."""
        try:
            print_terminal("timeout in {}s".format(self.delay))
            await asyncio.sleep(self.delay)  # Wait for the delay
            await self.callback()  # Call the callback function
        except asyncio.CancelledError:
            print_terminal("timer canceled")

    def start(self):
        """Start or restart the timer."""
        self.cancel()  # Cancel any existing timer
        self._task = asyncio.create_task(self._timer_task())  # Start new timer

    def is_running(self):
        """Check if the timer is currently running."""
        return self._task is not None and not self._task.done()
        
    def cancel(self):
        """Cancel the current timer if running."""
        if self._task is not None:
            self._task.cancel()
            self._task = None

    def __str__(self):
        if isinstance(self.callback, partial):
            func_name = self.callback.func.__name__
            args = self.callback.args
            return f"Timer(callback={func_name}, args={args}, delay={self.delay}s)"
        else:
            return f"Timer(callback={self.callback.__name__}, delay={self.delay}s)"

class CameraTimer_class:
    def __init__(self, location: Location_ten,
    precap_wait_time: float,
    crashcap_wait_time: float,
    precap_callback:Callable[..., Any],
    crashcap_callback:Callable[..., Any]):
        self.precap_timer = AsyncTimer_class(precap_wait_time, partial(precap_callback, location))
        self.crashcap_timer = AsyncTimer_class(crashcap_wait_time, partial(crashcap_callback, location))

class Camera_class:
    def __init__(self, precap_callback:Callable[..., Any], crashcap_callback:Callable[..., Any]):
        self.PRECAP_WAIT_TIME: float = 10.0
        self.CRASHCAP_WAIT_TIME: float = 20.0
        self.Front = CameraTimer_class(Location_ten.front_e,self.PRECAP_WAIT_TIME,self.CRASHCAP_WAIT_TIME,precap_callback,crashcap_callback)
        self.Rear = CameraTimer_class(Location_ten.rear_e,self.PRECAP_WAIT_TIME,self.CRASHCAP_WAIT_TIME,precap_callback,crashcap_callback)
        self.LeftSide = CameraTimer_class(Location_ten.leftside_e,self.PRECAP_WAIT_TIME,self.CRASHCAP_WAIT_TIME,precap_callback,crashcap_callback)
        self.RightSide = CameraTimer_class(Location_ten.rightside_e,self.PRECAP_WAIT_TIME,self.CRASHCAP_WAIT_TIME,precap_callback,crashcap_callback)
    
    def any_precap_timer_is_running(self) -> bool:
        if(self.Front.precap_timer.is_running() or self.LeftSide.precap_timer.is_running() or self.RightSide.precap_timer.is_running() or self.Rear.precap_timer.is_running()):
            return True
        else:
            return False

    def any_crashcap_timer_is_running(self) -> bool:
        if(self.Front.crashcap_timer.is_running() or self.LeftSide.crashcap_timer.is_running() or self.RightSide.crashcap_timer.is_running() or self.Rear.crashcap_timer.is_running()):
            return True
        else:
            return False

    def any_timer_is_running(self) -> bool:
        if(self.any_precap_timer_is_running() or self.any_crashcap_timer_is_running()):
            return True
        else:
            return False
    
    def cancel_all_precap_timer(self) -> None:
        self.Front.precap_timer.cancel()
        self.LeftSide.precap_timer.cancel()
        self.RightSide.precap_timer.cancel()
        self.Rear.precap_timer.cancel()

    def cancel_all_crashcap_timer(self) -> None:
        self.Front.crashcap_timer.cancel()
        self.LeftSide.crashcap_timer.cancel()
        self.RightSide.crashcap_timer.cancel()
        self.Rear.crashcap_timer.cancel()

class SystemStage_class:
    def __init__(self):
        self._stage: Dict[Location_ten,system_stage_ten] = {
            Location_ten.front_e:system_stage_ten.off_e,
            Location_ten.rear_e:system_stage_ten.off_e,
            Location_ten.leftside_e:system_stage_ten.off_e,
            Location_ten.rightside_e:system_stage_ten.off_e,
        }
        self.all_are_off:bool = True
        self.all_are_standby:bool = False

    def _update_global_status(self):
        if self.are_all_in_stage(system_stage_ten.off_e):
            self.all_are_off = True
        else:
            self.all_are_off = False

        if self.are_all_in_stage(system_stage_ten.standby_e):
            self.all_are_standby = True
        else:
            self.all_are_standby = False
    
    def is_any_in_stage(self,stage:system_stage_ten) -> bool:
        if stage in self._stage.values():
            return True
        else:
            return False
    
    def are_all_in_stage(self,stage:system_stage_ten) -> bool:
        _stage_set: Set[system_stage_ten] = set(self._stage.values())
        if len(_stage_set) == 1 and _stage_set.pop() is stage:
            return True
        else:
            return False
    
    def get_stage(self,location: Location_ten) -> system_stage_ten:
        return self._stage[location]
    
    def set_stage(self,location: Location_ten,stage: system_stage_ten) -> None:
        self._stage[location] = stage
        self._update_global_status()

    def set_all_to_stage(self,stage: system_stage_ten) -> None:
        self._stage[Location_ten.front_e] = stage
        self._stage[Location_ten.rear_e] = stage
        self._stage[Location_ten.leftside_e] = stage
        self._stage[Location_ten.rightside_e] = stage
        self._update_global_status()
            

    def which_are_in_stage(self,stage: system_stage_ten) -> List[Location_ten]:
        return [_location for _location, _stage in self._stage.items() if _stage is stage]

    def which_are_not_in_stage(self,stage: system_stage_ten) -> List[Location_ten]:
        return [_location for _location, _stage in self._stage.items() if _stage is not stage]

class TestApp(VehicleApp):
    def __init__(self, vehicle_client: Vehicle):
        super().__init__()
        self.Vehicle = vehicle_client
        self.set_system_stage_off_task = None
        self.disable_radar_application_task = None
        self.radar_obj = None
        self.camera_obj = None
        self.system_obj: SystemStage_class = SystemStage_class()
        self.init()

    def init(self):
        self.HitAndRun_Activate_signal: HitAndRun_Activate_ten = HitAndRun_Activate_ten.NA_e
        self.ParkingBrake_IsEngaged_signal: ParkingBrake_IsEngaged_ten = ParkingBrake_IsEngaged_ten.yes_e
        self.Upload_SetStage_signal: Upload_SetStage_ten = Upload_SetStage_ten.NA_e
        self.Upload_Status_signal: Upload_Status_ten = Upload_Status_ten.NA_e
        self.AirbagECU_TriggerWakeUp_signal: AirbagECU_TriggerWakeUp_ten = AirbagECU_TriggerWakeUp_ten.NA_e
        self.Radar_Application_IsEnabled_signal: bool = False
        self.CrashOutput_DetectionCrashType_signal: int = 0xFF

        if(self.radar_obj is None):
            self.radar_obj: Radar_class = Radar_class()
        else:
            self.radar_obj.reset_all()

        if(self.camera_obj is None):
            self.camera_obj: Camera_class = Camera_class(self.timer_precap_callback, self.timer_crashcap_callback)
        else:
            self.camera_obj.cancel_all_precap_timer()
            self.camera_obj.cancel_all_crashcap_timer()
    
    async def HitAndRun_Activate_On(self):
        self.ParkingBrake_IsEngaged_signal = (await self.Vehicle.Chassis.ParkingBrake.IsEngaged.get()).value
        self.Upload_Status_signal = (await self.Vehicle.Connectivity.Emergency.Upload.Status.get()).value
        if(self.Upload_Status_signal is Upload_Status_ten.ready_e):
            self.set_Upload_SetStage_signal(Upload_SetStage_ten.ready_e)
        self.Radar_Application_IsEnabled_signal = (await self.Vehicle.Exterior.Radar.Application.IsEnabled.get()).value
        self.radar_obj.Front.IsObjectInRange = (await self.Vehicle.Exterior.Radar.Front.IsObjectInRange.get()).value
        self.radar_obj.Rear.IsObjectInRange = (await self.Vehicle.Exterior.Radar.Rear.IsObjectInRange.get()).value
        self.radar_obj.LeftSide.IsObjectInRange = (await self.Vehicle.Exterior.Radar.LeftSide.IsObjectInRange.get()).value
        self.radar_obj.RightSide.IsObjectInRange = (await self.Vehicle.Exterior.Radar.RightSide.IsObjectInRange.get()).value

    async def timer_precap_callback(self,location:Location_ten) -> None:
        print_terminal("timer_precap_callback",all_stage)
        await self.set_Camera_Activate_signal(Camera_Active_ten.off_e, location)
        await self.set_system_stage(system_stage_ten.standby_e,location)
        print_terminal("timeout->"+str(location),all_stage)

    async def timer_crashcap_callback(self,location:Location_ten) -> None:
        print_terminal("timer_crashcap_callback",all_stage)
        await self.set_Camera_Activate_signal(Camera_Active_ten.off_e, location)
        await self.set_system_stage(system_stage_ten.standby_e,location)
        print_terminal("timeout->"+str(location),all_stage)

    async def set_system_stage(self, stage: system_stage_ten, location: Location_ten) -> None:
        print_terminal("set_system_stage:"+str(stage))
        if(self.system_obj.get_stage(location) is not stage):
            self.system_obj.set_stage(location,stage)
        await self.process_system_stage()

    async def set_timer(self,location: Location_ten, timer_type: Timer_Type_ten):
        print_terminal('set_timer:'+str(location)+': '+str(timer_type))
        match location:
            case Location_ten.front_e:
                if(timer_type is Timer_Type_ten.precap_e):
                    self.camera_obj.Front.precap_timer.start()
                else:
                    self.camera_obj.Front.crashcap_timer.start()
            case Location_ten.leftside_e:
                if(timer_type is Timer_Type_ten.precap_e):
                    self.camera_obj.LeftSide.precap_timer.start()
                else:
                    self.camera_obj.LeftSide.crashcap_timer.start()                    
            case Location_ten.rightside_e:
                if(timer_type is Timer_Type_ten.precap_e):
                    self.camera_obj.RightSide.precap_timer.start()
                else:
                    self.camera_obj.RightSide.crashcap_timer.start()
            case Location_ten.rear_e:
                if(timer_type is Timer_Type_ten.precap_e):
                    self.camera_obj.Rear.precap_timer.start()
                else:
                    self.camera_obj.Rear.crashcap_timer.start()
        if(self.camera_obj.any_precap_timer_is_running()):
            if(self.system_obj.get_stage(location) is system_stage_ten.precap_e):
                await self.set_system_stage(system_stage_ten.precap_wait_e,location)

    async def cancel_timer(self,location: Location_ten, timer_type: Timer_Type_ten):
        print_terminal('cancel_timer:'+str(location)+': '+str(timer_type))
        match location:
            case Location_ten.front_e:
                if(timer_type is Timer_Type_ten.precap_e):
                    self.camera_obj.Front.precap_timer.cancel()
                else:
                    self.camera_obj.Front.crashcap_timer.cancel()
            case Location_ten.leftside_e:
                if(timer_type is Timer_Type_ten.precap_e):
                    self.camera_obj.LeftSide.precap_timer.cancel()
                else:
                    self.camera_obj.LeftSide.crashcap_timer.cancel()                    
            case Location_ten.rightside_e:
                if(timer_type is Timer_Type_ten.precap_e):
                    self.camera_obj.RightSide.precap_timer.cancel()
                else:
                    self.camera_obj.RightSide.crashcap_timer.cancel()
            case Location_ten.rear_e:
                if(timer_type is Timer_Type_ten.precap_e):
                    self.camera_obj.Rear.precap_timer.cancel()
                else:
                    self.camera_obj.Rear.crashcap_timer.cancel()

    async def set_HitAndRun_Activate_signal(self,value: HitAndRun_Activate_ten) -> None:
        print_terminal("set_HitAndRun_Activate_signal")
        await self.Vehicle.Cabin.Infotainment.HitAndRun.Activate.set(value)
        _value = (await self.Vehicle.Cabin.Infotainment.HitAndRun.Activate.get()).value
        while value != _value:
            _value = (await self.Vehicle.Cabin.Infotainment.HitAndRun.Activate.get()).value
        else:
            await asyncio.sleep(0.5)
        print_terminal("Done->"+str(value))
    
    async def set_Upload_SetStage_signal(self,value: Upload_SetStage_ten) -> None:
        print_terminal("set_Upload_SetStage_signal")
        await self.Vehicle.Connectivity.Emergency.Upload.Stage.set(value)
        _value = (await self.Vehicle.Connectivity.Emergency.Upload.Stage.get()).value
        while value != _value:
            _value = (await self.Vehicle.Connectivity.Emergency.Upload.Stage.get()).value
        else:
            await asyncio.sleep(0.5)
        print_terminal("Done->"+str(value))

    async def set_Notify_Email_signal(self,value: str) -> None:
        print_terminal("set_Notify_Email_signal")
        await self.Vehicle.Connectivity.Emergency.Notify.Email.set(value)
        _value = (await self.Vehicle.Connectivity.Emergency.Notify.Email.get()).value
        while value != _value:
            _value = (await self.Vehicle.Connectivity.Emergency.Notify.Email.get()).value
            await asyncio.sleep(0.1)
        else:
            await asyncio.sleep(0.5)
        print_terminal("Done->"+str(value))

    async def set_LocalStorage_WriteFileName_signal(self,value: str) -> None:
        print_terminal("set_LocalStorage_WriteFileName_signal")
        await self.Vehicle.LocalStorage.WriteFileName.set(value)
        _value = (await self.Vehicle.LocalStorage.WriteFileName.get()).value
        while value != _value:
            _value = (await self.Vehicle.LocalStorage.WriteFileName.get()).value
        else:
            await asyncio.sleep(0.5)
        print_terminal("Done->"+str(value))

    async def set_Camera_Activate_signal(self,value: Camera_Active_ten, location: Location_ten) -> None:
        print_terminal("set_Camera_Activate_signal")
        _target = None
        match location:
            case Location_ten.front_e:
                _target = self.Vehicle.Exterior.Camera.Front.Activate
            case Location_ten.rear_e:
                _target = self.Vehicle.Exterior.Camera.Rear.Activate
            case Location_ten.leftside_e:
                _target = self.Vehicle.Exterior.Camera.LeftSide.Activate
            case Location_ten.rightside_e:
                _target = self.Vehicle.Exterior.Camera.RightSide.Activate
            case _:
                print_terminal("Undefined Camera direction")
        
        if(_target is not None):
            await _target.set(value)
            _value = (await _target.get()).value
            while value != _value:
                _value = (await _target.get()).value
                pass
            else:
                await asyncio.sleep(0.5)
            print_terminal("Done->"+str(location)+": "+str(value))
    
    async def set_AirbagECU_TriggerWakeUp_signal(self, value: AirbagECU_TriggerWakeUp_ten) -> None:
        # due to this signal trigger frequently, adapt it into trigger on change to reduce processing time.
        if(self.AirbagECU_TriggerWakeUp_signal is not value):
            print_terminal("set_AirbagECU_TriggerWakeUp_signal")
            await self.Vehicle.CrashOutput.AirbagECU.TriggerWakeUp.set(value)
            _value = (await self.Vehicle.CrashOutput.AirbagECU.TriggerWakeUp.get()).value
            while value != _value:
                _value = (await self.Vehicle.CrashOutput.AirbagECU.TriggerWakeUp.get()).value
            else:
                await asyncio.sleep(0.5)
            self.AirbagECU_TriggerWakeUp_signal = _value
            print_terminal("Done->"+str(value))

    async def get_Camera_Activate_signal(self, direction: Location_ten) -> Camera_Active_ten:
        print_terminal("get_Camera_Activate_signal:\n"+str(direction))
        _target = None
        match direction:
            case Location_ten.front_e:
                _target = self.Vehicle.Exterior.Camera.Front.Activate
            case Location_ten.rear_e:
                _target = self.Vehicle.Exterior.Camera.Rear.Activate
            case Location_ten.leftside_e:
                _target = self.Vehicle.Exterior.Camera.LeftSide.Activate
            case Location_ten.rightside_e:
                _target = self.Vehicle.Exterior.Camera.RightSide.Activate
            case _:
                print_terminal("Undefined Camera direction")

        _value = (await _target.get()).value
        return Camera_Active_ten(_value)
    
    async def retry_set_Upload_SetStage_signal(self):
        print_terminal("retry_set_Upload_SetStage_signal")
        while self.Upload_Status_signal is not Upload_Status_ten.ready_e:
            await asyncio.sleep(1)
        await self.set_Upload_SetStage_signal(Upload_SetStage_ten.start_e)

    async def process_CrashOutput_DetectionCrashType_signal(self,value:int) -> None:
        print_terminal("process_CrashOutput_DetectionCrashType_signal")
        _VALID_BIT = 0x7F
        _FRONT_CRASH = 0x01
        _LEFTSIDE_CRASH = 0x02
        _RIGHTSIDE_CRASH = 0x04
        _REAR_CRASH = 0x08
        _MICRO_CRASH = 0x10
        
        _valid_value = value & _VALID_BIT
        _is_micro_crash: bool = bool((_valid_value & _MICRO_CRASH)>>4)
        _is_front_crash: bool = bool(_valid_value & _FRONT_CRASH)
        _is_leftside_crash: bool = bool((_valid_value & _LEFTSIDE_CRASH)>>1)
        _is_rightside_crash: bool =  bool((_valid_value & _RIGHTSIDE_CRASH)>>2)
        _is_rear_crash: bool = bool((_valid_value & _REAR_CRASH)>>3)
        
        if(_is_front_crash):
            await self.set_system_stage(system_stage_ten.crashcap_e,Location_ten.front_e)
            await self.set_Camera_Activate_signal(Camera_Active_ten.full_rate_e, Location_ten.front_e)
            await self.set_timer(Location_ten.front_e,Timer_Type_ten.crashcap_e)
        if(_is_leftside_crash):
            await self.set_system_stage(system_stage_ten.crashcap_e,Location_ten.leftside_e)
            await self.set_Camera_Activate_signal(Camera_Active_ten.full_rate_e, Location_ten.leftside_e)       
            await self.set_timer(Location_ten.leftside_e,Timer_Type_ten.crashcap_e)
        if(_is_rightside_crash):
            await self.set_system_stage(system_stage_ten.crashcap_e,Location_ten.rightside_e)
            await self.set_Camera_Activate_signal(Camera_Active_ten.full_rate_e, Location_ten.rightside_e)
            await self.set_timer(Location_ten.rightside_e,Timer_Type_ten.crashcap_e)
        if(_is_rear_crash):
            await self.set_system_stage(system_stage_ten.crashcap_e,Location_ten.rear_e)
            await self.set_Camera_Activate_signal(Camera_Active_ten.full_rate_e, Location_ten.rear_e)
            await self.set_timer(Location_ten.rear_e,Timer_Type_ten.crashcap_e)

        _is_any_crash: bool = self.system_obj.is_any_in_stage(system_stage_ten.crashcap_e)

        if(_is_any_crash):
            if(self.Upload_Status_signal is Upload_Status_ten.ready_e):
                await self.set_Upload_SetStage_signal(Upload_SetStage_ten.start_e)
            elif(self.Upload_Status_signal is Upload_Status_ten.busy_e):
                asyncio.create_task(self.retry_set_Upload_SetStage_signal())       
            
        if(_is_any_crash and _is_micro_crash):
            print_terminal("micro crash")
        elif(_is_any_crash):
            print_terminal("standard crash")
        
        print_terminal("Done->"+str(value))

    async def process_ParkingBrake_IsEngaged_signal(self,value:ParkingBrake_IsEngaged_ten) -> None:
        print_terminal("process_ParkingBrake_IsEngaged_signal")
        # No further process

    async def process_Radar_ObjectDirection_signal(self,value:RadarData_class) -> None:
        print_terminal("process_Radar_ObjectDirection_signal")
        _data = value.ObjectDirection
        _location = value.Location
        _in_range = value.IsObjectInRange
        if(_in_range is Radar_IsObjectInRange_ten.yes_e):
            match _data:
                case Radar_ObjectDirection_ten.standstill_e:
                    await self.set_timer(_location,Timer_Type_ten.precap_e)
                case Radar_ObjectDirection_ten.toward_e:
                    await self.cancel_timer(_location,Timer_Type_ten.precap_e)
                    _value = await self.get_Camera_Activate_signal(_location)
                    _Camera_Activate_signal = Camera_Active_ten(_value)
                    if(_Camera_Activate_signal is Camera_Active_ten.off_e):
                        await self.set_Camera_Activate_signal(Camera_Active_ten.low_rate_e,Location_ten(_location))
                case Radar_ObjectDirection_ten.away_e:
                    await self.cancel_timer(_location,Timer_Type_ten.precap_e)
                    _value = await self.get_Camera_Activate_signal(_location)
                    _Camera_Activate_signal = Camera_Active_ten(_value)
                    if(_Camera_Activate_signal is Camera_Active_ten.off_e):
                        await self.set_Camera_Activate_signal(Camera_Active_ten.low_rate_e,_location)                
                case Radar_ObjectDirection_ten.NA_e:
                    await self.cancel_timer(_location,Timer_Type_ten.precap_e)
                case _:
                    print_terminal("Unxepected Front_ObjectDirection_signal value",all_stage)
            print_terminal("Processed->"+str(_location)+": "+str(_data))

    async def process_Radar_IsObjectInRange_signal(self,value:RadarData_class) -> None:
        print_terminal("process_Radar_IsObjectInRange_signal")
        _data = value.IsObjectInRange
        _location = value.Location
        match _data:
            case Radar_IsObjectInRange_ten.no_e:
                if(self.system_obj.get_stage(_location) is system_stage_ten.crashcap_e):
                    # In the crash capturing stage, even if the object is out of range, the camera will continue recording until timeout.
                    pass
                else:
                    await self.set_system_stage(system_stage_ten.standby_e, _location)
                    await self.cancel_timer(_location, Timer_Type_ten.precap_e)
                    await self.set_Camera_Activate_signal(Camera_Active_ten.off_e, _location)
            case Radar_IsObjectInRange_ten.yes_e:
                await self.set_system_stage(system_stage_ten.precap_e, _location)
                await self.set_Camera_Activate_signal(Camera_Active_ten.low_rate_e, _location)
            case Radar_IsObjectInRange_ten.NA_e:
                await self.set_system_stage(system_stage_ten.standby_e, _location)
                await self.cancel_timer(_location, Timer_Type_ten.precap_e)
            case _:
                print_terminal("Unexpected Front_IsObjectInRange_signal value", all_stage)
        print_terminal("Processed->"+str(_location)+": "+str(_data))

    async def set_system_stage_off(self):
        print_terminal("set_system_stage_off")
        _is_printed: bool = False
        while not(self.system_obj.all_are_standby):
            if(not(_is_printed)):
                print_terminal("Waiting for standby: {}".format(self.system_obj.which_are_not_in_stage(system_stage_ten.standby_e)),all_stage)
                _is_printed = True
            else:
                print_terminal("...",all_stage)
            await asyncio.sleep(1)
        print("shutting down Hit and Run application")
        self.system_obj.set_all_to_stage(system_stage_ten.off_e)
        await self.process_system_stage()

    async def process_HitAndRun_Activate_signal(self,value:HitAndRun_Activate_ten) -> None:
        print_terminal("process_HitAndRun_Activate_signal")
        match value:
            case HitAndRun_Activate_ten.off_e:
                if(self.set_system_stage_off_task and not self.set_system_stage_off_task.done()):
                    self.set_system_stage_off_task.cancel()
                if(not(self.system_obj.all_are_off)):
                    self.set_system_stage_off_task = asyncio.create_task(self.set_system_stage_off())
            case HitAndRun_Activate_ten.on_e:
                if(self.set_system_stage_off_task and not self.set_system_stage_off_task.done()):
                    self.set_system_stage_off_task.cancel()                
                if(self.ParkingBrake_IsEngaged_signal is ParkingBrake_IsEngaged_ten.yes_e):
                    self.system_obj.set_all_to_stage(system_stage_ten.standby_e)
                    await self.process_system_stage()
                    await self.HitAndRun_Activate_On()
                else:
                    print_terminal("Enable the Hit and Run application only during parking.",all_stage)
            case HitAndRun_Activate_ten.NA_e:
                if(self.set_system_stage_off_task and not self.set_system_stage_off_task.done()):
                    self.set_system_stage_off_task.cancel()
                if(not(self.system_obj.all_are_off)):
                    self.set_system_stage_off_task = asyncio.create_task(self.set_system_stage_off())
            case _:
                print_terminal("Unexpected HitAndRun_Activate_signal value")
        print_terminal("Processed->"+str(value))

    async def process_Upload_Status_signal(self,value:Upload_Status_ten) -> None:
        print_terminal("process_Upload_Status_signal")
        if(value is Upload_Status_ten.ready_e):
            await self.set_Upload_SetStage_signal(Upload_SetStage_ten.ready_e)
        print_terminal("Processed->"+str(value))
        
    async def disable_radar_application(self) -> None:
        print_terminal("disable_radar_application")
        _is_printed = False
        while self.system_obj.is_any_in_stage(system_stage_ten.crashcap_e):
            if not(_is_printed):
                print_terminal("Crashing: {}, waiting for finish record".format(self.system_obj.which_are_in_stage(system_stage_ten.crashcap_e)), all_stage)
                _is_printed = True
            else:
                print_terminal("...",all_stage)
            await asyncio.sleep(1)
        print_terminal("shutting down radars")
        self.system_obj.set_all_to_stage(system_stage_ten.standby_e)
        await self.process_system_stage()
        self.camera_obj.cancel_all_precap_timer()
        self.radar_obj.reset_all()        

    async def process_Radar_Application_IsEnabled_signal(self,is_enable:bool) -> None:
        print_terminal("process_Radar_Application_IsEnabled_signal")
        if is_enable:
            if(self.disable_radar_application_task and not self.disable_radar_application_task.done()):
                self.disable_radar_application_task.cancel()
            await self.process_system_stage()
        else:
            if(self.disable_radar_application_task and not self.disable_radar_application_task.done()):
                self.disable_radar_application_task.cancel()
            self.disable_radar_application_task = asyncio.create_task(self.disable_radar_application())

        print_terminal("Processed->"+str(is_enable))

    async def process_system_stage(self) -> None:
        print_terminal("process_system_stage")
        if (self.system_obj.all_are_standby):
            if(self.Radar_Application_IsEnabled_signal is True):
                await self.set_AirbagECU_TriggerWakeUp_signal(AirbagECU_TriggerWakeUp_ten.sleep_e)
            else:
                await self.set_AirbagECU_TriggerWakeUp_signal(AirbagECU_TriggerWakeUp_ten.wake_up_e)
        elif (self.system_obj.all_are_off):
            self.init()
        else:
            await self.set_AirbagECU_TriggerWakeUp_signal(AirbagECU_TriggerWakeUp_ten.wake_up_e)

    async def handle_HitAndRun_Activate_signal(self, data:DataPointReply) -> None:
        print_terminal("handle_HitAndRun_Activate_signal")
        _value = ((data.get(self.Vehicle.Cabin.Infotainment.HitAndRun.Activate)).value)
        _HitAndRun_Activate_signal = HitAndRun_Activate_ten(_value)
        if(self.HitAndRun_Activate_signal is not _HitAndRun_Activate_signal):
            self.HitAndRun_Activate_signal = _HitAndRun_Activate_signal
            await self.process_HitAndRun_Activate_signal(self.HitAndRun_Activate_signal)

    async def handle_Front_IsObjectInRange_signal(self, data:DataPointReply) -> None:
        if(not(self.system_obj.all_are_off) and self.Radar_Application_IsEnabled_signal is True):
            print_terminal("handle_Front_IsObjectInRange_signal")
            _value = ((data.get(self.Vehicle.Exterior.Radar.Front.IsObjectInRange)).value)
            _Front_IsObjectInRange_signal = Radar_IsObjectInRange_ten(_value)
            if(self.radar_obj.Front.IsObjectInRange is not _Front_IsObjectInRange_signal):
                self.radar_obj.Front.IsObjectInRange = _Front_IsObjectInRange_signal
                await self.process_Radar_IsObjectInRange_signal(self.radar_obj.Front)

    async def handle_Front_ObjectDirection_signal(self, data:DataPointReply) -> None:
        if(not(self.system_obj.all_are_off) and self.Radar_Application_IsEnabled_signal is True):
            print_terminal("handle_Front_ObjectDirection_signal")
            _value = ((data.get(self.Vehicle.Exterior.Radar.Front.ObjectDirection)).value)
            _Front_ObjectDirection_signal = Radar_ObjectDirection_ten(_value)
            if(self.radar_obj.Front.ObjectDirection is not _Front_ObjectDirection_signal):
                self.radar_obj.Front.ObjectDirection = _Front_ObjectDirection_signal      
                await self.process_Radar_ObjectDirection_signal(self.radar_obj.Front)

    async def handle_LeftSide_IsObjectInRange_signal(self, data:DataPointReply) -> None:
        if(not(self.system_obj.all_are_off) and self.Radar_Application_IsEnabled_signal is True):
            print_terminal("handle_LeftSide_IsObjectInRange_signal")
            _value = ((data.get(self.Vehicle.Exterior.Radar.LeftSide.IsObjectInRange)).value)
            _LeftSide_IsObjectInRange_signal = Radar_IsObjectInRange_ten(_value)
            if(self.radar_obj.LeftSide.IsObjectInRange is not _LeftSide_IsObjectInRange_signal):
                self.radar_obj.LeftSide.IsObjectInRange = _LeftSide_IsObjectInRange_signal
                await self.process_Radar_IsObjectInRange_signal(self.radar_obj.LeftSide)

    async def handle_LeftSide_ObjectDirection_signal(self, data:DataPointReply) -> None:
        if(not(self.system_obj.all_are_off) and self.Radar_Application_IsEnabled_signal is True):
            print_terminal("handle_LeftSide_ObjectDirection_signal")
            _value = ((data.get(self.Vehicle.Exterior.Radar.LeftSide.ObjectDirection)).value)
            _LeftSide_ObjectDirection_signal = Radar_ObjectDirection_ten(_value)
            if(self.radar_obj.LeftSide.ObjectDirection is not _LeftSide_ObjectDirection_signal):
                self.radar_obj.LeftSide.ObjectDirection = _LeftSide_ObjectDirection_signal      
                await self.process_Radar_ObjectDirection_signal(self.radar_obj.LeftSide)

    async def handle_RightSide_IsObjectInRange_signal(self, data:DataPointReply) -> None:
        if(not(self.system_obj.all_are_off) and self.Radar_Application_IsEnabled_signal is True):
            print_terminal("handle_RightSide_IsObjectInRange_signal")
            _value = ((data.get(self.Vehicle.Exterior.Radar.RightSide.IsObjectInRange)).value)
            _RightSide_IsObjectInRange_signal = Radar_IsObjectInRange_ten(_value)
            if(self.radar_obj.RightSide.IsObjectInRange is not _RightSide_IsObjectInRange_signal):
                self.radar_obj.RightSide.IsObjectInRange = _RightSide_IsObjectInRange_signal
                await self.process_Radar_IsObjectInRange_signal(self.radar_obj.RightSide)

    async def handle_RightSide_ObjectDirection_signal(self, data:DataPointReply) -> None:
        if(not(self.system_obj.all_are_off) and self.Radar_Application_IsEnabled_signal is True):
            print_terminal("handle_RightSide_ObjectDirection_signal")
            _value = ((data.get(self.Vehicle.Exterior.Radar.RightSide.ObjectDirection)).value)
            _RightSide_ObjectDirection_signal = Radar_ObjectDirection_ten(_value)
            if(self.radar_obj.RightSide.ObjectDirection is not _RightSide_ObjectDirection_signal):
                self.radar_obj.RightSide.ObjectDirection = _RightSide_ObjectDirection_signal      
                await self.process_Radar_ObjectDirection_signal(self.radar_obj.RightSide)

    async def handle_Rear_IsObjectInRange_signal(self, data:DataPointReply) -> None:
        if(not(self.system_obj.all_are_off) and self.Radar_Application_IsEnabled_signal is True):
            print_terminal("handle_Rear_IsObjectInRange_signal")
            _value = ((data.get(self.Vehicle.Exterior.Radar.Rear.IsObjectInRange)).value)
            _Rear_IsObjectInRange_signal = Radar_IsObjectInRange_ten(_value)
            if(self.radar_obj.Rear.IsObjectInRange is not _Rear_IsObjectInRange_signal):
                self.radar_obj.Rear.IsObjectInRange = _Rear_IsObjectInRange_signal
                await self.process_Radar_IsObjectInRange_signal(self.radar_obj.Rear)

    async def handle_Rear_ObjectDirection_signal(self, data:DataPointReply) -> None:
        if(not(self.system_obj.all_are_off) and self.Radar_Application_IsEnabled_signal is True):
            print_terminal("handle_Rear_ObjectDirection_signal")
            _value = ((data.get(self.Vehicle.Exterior.Radar.Rear.ObjectDirection)).value)
            _Rear_ObjectDirection_signal = Radar_ObjectDirection_ten(_value)
            if(self.radar_obj.Rear.ObjectDirection is not _Rear_ObjectDirection_signal):
                self.radar_obj.Rear.ObjectDirection = _Rear_ObjectDirection_signal      
                await self.process_Radar_ObjectDirection_signal(self.radar_obj.Rear)

    async def handle_ParkingBrake_IsEngaged_signal(self, data:DataPointReply) -> None:
        print_terminal("handle_ParkingBrake_IsEngaged_signal - STUB: yes_e")
        # _value = ((data.get(self.Vehicle.Chassis.ParkingBrake.IsEngaged)).value)
        _value = ParkingBrake_IsEngaged_ten.yes_e
        _ParkingBrake_IsEngaged_signal = ParkingBrake_IsEngaged_ten(_value)
        if(self.ParkingBrake_IsEngaged_signal is not _ParkingBrake_IsEngaged_signal):
            self.ParkingBrake_IsEngaged_signal = _ParkingBrake_IsEngaged_signal
            await self.process_ParkingBrake_IsEngaged_signal(self.ParkingBrake_IsEngaged_signal)

    async def handle_CrashOutput_DetectionCrashType_signal(self, data:DataPointReply) -> None:
        if(not(self.system_obj.all_are_off)):
            print_terminal("handle_CrashOutput_DetectionCrashType_signal")
            _value = ((data.get(self.Vehicle.CrashOutput.DetectionCrashType)).value)
            _CrashOutput_DetectionCrashType_signal = int(_value)
            if(self.CrashOutput_DetectionCrashType_signal != _CrashOutput_DetectionCrashType_signal):
                self.CrashOutput_DetectionCrashType_signal = _CrashOutput_DetectionCrashType_signal
                await self.process_CrashOutput_DetectionCrashType_signal(self.CrashOutput_DetectionCrashType_signal)

    async def handle_Upload_Status_signal(self, data:DataPointReply) -> None:
        print_terminal("handle_Upload_Status_signal")
        _value = ((data.get(self.Vehicle.Connectivity.Emergency.Upload.Status)).value)
        _Upload_Status_signal = Upload_Status_ten(_value)
        if(self.Upload_Status_signal is not _Upload_Status_signal):
            self.Upload_Status_signal = _Upload_Status_signal
            await self.process_Upload_Status_signal(self.Upload_Status_signal)
    
    async def handle_Radar_Application_IsEnabled_signal(self, data:DataPointReply) -> None:
        print_terminal("handle_Radar_Application_IsEnabled_signal")
        _value = ((data.get(self.Vehicle.Exterior.Radar.Application.IsEnabled)).value)
        _Radar_Application_IsEnabled_signal = bool(_value)
        if(self.Radar_Application_IsEnabled_signal is not _Radar_Application_IsEnabled_signal):
            self.Radar_Application_IsEnabled_signal = _Radar_Application_IsEnabled_signal
            await self.process_Radar_Application_IsEnabled_signal(self.Radar_Application_IsEnabled_signal)

    async def on_start(self):
        await self.Vehicle.Exterior.Radar.Front.IsObjectInRange.subscribe(self.handle_Front_IsObjectInRange_signal)
        await self.Vehicle.Exterior.Radar.Front.ObjectDirection.subscribe(self.handle_Front_ObjectDirection_signal)
        await self.Vehicle.Exterior.Radar.LeftSide.IsObjectInRange.subscribe(self.handle_LeftSide_IsObjectInRange_signal)
        await self.Vehicle.Exterior.Radar.LeftSide.ObjectDirection.subscribe(self.handle_LeftSide_ObjectDirection_signal)   
        await self.Vehicle.Exterior.Radar.RightSide.IsObjectInRange.subscribe(self.handle_RightSide_IsObjectInRange_signal)
        await self.Vehicle.Exterior.Radar.RightSide.ObjectDirection.subscribe(self.handle_RightSide_ObjectDirection_signal)
        await self.Vehicle.Exterior.Radar.Rear.IsObjectInRange.subscribe(self.handle_Rear_IsObjectInRange_signal)
        await self.Vehicle.Exterior.Radar.Rear.ObjectDirection.subscribe(self.handle_Rear_ObjectDirection_signal)
        await self.Vehicle.Cabin.Infotainment.HitAndRun.Activate.subscribe(self.handle_HitAndRun_Activate_signal)
        await self.Vehicle.Chassis.ParkingBrake.IsEngaged.subscribe(self.handle_ParkingBrake_IsEngaged_signal)
        await self.Vehicle.CrashOutput.DetectionCrashType.subscribe(self.handle_CrashOutput_DetectionCrashType_signal)
        await self.Vehicle.Connectivity.Emergency.Upload.Status.subscribe(self.handle_Upload_Status_signal)
        await self.Vehicle.Exterior.Radar.Application.IsEnabled.subscribe(self.handle_Radar_Application_IsEnabled_signal)

async def main():
    vehicle_app = TestApp(vehicle)
    await vehicle_app.run()

if __name__ == "__main__":
    LOOP = asyncio.get_event_loop()
    LOOP.run_until_complete(main())
    LOOP.close()