from .elevator import Elevator
from .models import Passenger, Direction
from abc import ABC, abstractmethod

class Dispatcher(ABC):
    @abstractmethod
    def select_elevator(self, passenger:Passenger, elevators:list[Elevator]):
        pass 

class RoundRobinDispatcher(Dispatcher):
    def __init__(self):
        self.next_index = 0 
        
    def select_elevator(self, passenger, elevators)->Elevator:
        selected = elevators[self.next_index]
        self.next_index +=1
        self.next_index %= len(elevators)
        return selected
            
class NearestElevatorDispatcher(Dispatcher):
    def select_elevator(self, passenger, elevators)->Elevator:
       
        min_distance = float("inf")
        selected = elevators[0]
        
        for elevator in elevators:
            penalty =  2 * elevator.max_floor
            distance = abs(elevator.current_floor - passenger.request.source)
            
            heading_away = (
                (elevator.direction == Direction.UP and
                elevator.current_floor > passenger.request.source)
                or
                (elevator.direction == Direction.DOWN and
                elevator.current_floor < passenger.request.source)
            )

            if elevator.direction != Direction.IDLE:
                if elevator.direction != passenger.direction or heading_away:
                    distance += penalty
                    
            if distance < min_distance:
                min_distance = distance
                selected = elevator
        
        return selected 

class CostBasedDispatcher(Dispatcher):
    def __init__(self):
            pass 
        
    def select_elevator(self, passenger, elevators)->Elevator:
        pass 
        
        