# This is models file which is representation of requests, passenger and direction. 

from dataclasses import dataclass
from enum import Enum, IntEnum

@dataclass(frozen=True)
class Request: 
    time: int  
    passenger_id: str 
    source: int
    dest: int

class PassengerState(Enum): 
    WAITING = "WAITING"
    BOARDED = "BOARDED"
    ARRIVED = "ARRIVED"

class Direction(IntEnum): 
    UP = 1 
    DOWN = -1
    IDLE = 0
    
class TimeError(Exception): 
    pass 

class ActionError(Exception):
    pass

class Passenger():
    def __init__(self, request:Request): 
        self.request = request
        self.state = PassengerState.WAITING
        self._assigned_elevator = None
        self.pickup_time = None
        self.drop_off_time = None
        
    @property
    def wait_time(self): 
        if self.pickup_time is None: 
            return None 
        return self.pickup_time - self.request.time
    
    @property 
    def total_time(self): 
        if self.drop_off_time is None:
            return None 
        return self.drop_off_time - self.request.time
    
    @property
    def travel_time(self):
        if self.drop_off_time is None or self.pickup_time is None:
            return None

        return self.drop_off_time - self.pickup_time
    
    @property
    def assigned_elevator(self): 
        return self._assigned_elevator
    
    @assigned_elevator.setter
    def assigned_elevator(self, elevator_num):
        if self._assigned_elevator is not None:
            raise ActionError("Elevator already assigned")

        if elevator_num is None:
            raise ActionError("Invalid elevator assignment") 
        
        self._assigned_elevator = elevator_num
    
    @property
    def direction(self) -> Direction:
        if self.request.dest > self.request.source:
            return Direction.UP
        elif self.request.dest < self.request.source:
            return Direction.DOWN
        return Direction.IDLE
    
    
    def board(self, pickup_time):
        if self.state != PassengerState.WAITING:
            raise ActionError(f"Boarding can not happen for passenger in state {self.state}")
        if pickup_time < self.request.time: 
            raise TimeError("Pickup time cannot be before request time")
        if self.assigned_elevator is None:
            raise ActionError("No elevator assigned to passenger")
        
        self.pickup_time = pickup_time 
        self.state = PassengerState.BOARDED
             
    def arrive(self, drop_off_time):
        if self.state != PassengerState.BOARDED:
            raise ActionError(f"DropOff can not happen for passenger in state {self.state}")
        if drop_off_time < self.pickup_time:
            raise TimeError("Arrival cannot precede pickup")
        
        self.drop_off_time = drop_off_time
        self.state = PassengerState.ARRIVED
    
