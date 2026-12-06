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
    
    def calculate_cost(self, elevator:Elevator, passenger:Passenger):
        current_time = passenger.request.time
        new_passenger_id = passenger.request.passenger_id
                
                
        before = elevator.project(current_time)
        after = elevator.project(current_time, passenger)
        
        exsisting_passenger_delta = 0 
        
        new_passenger_duration = after[new_passenger_id]-current_time
        
        for passenger_id, drop_off_time in before.items(): 
            exsisting_passenger_delta += after[passenger_id]-drop_off_time
        
        return new_passenger_duration+exsisting_passenger_delta
    
    def select_elevator(self, passenger, elevators)->Elevator:
        
        selected = elevators[0]
        min_cost = float("inf")
        for elevator in elevators:
            cost = self.calculate_cost(elevator, passenger)
            if cost < min_cost: 
                min_cost = cost 
                selected = elevator    
        
        return selected
        
        