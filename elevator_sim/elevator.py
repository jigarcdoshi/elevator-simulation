import copy
from .models import Passenger, Direction

class Elevator(): 
    def __init__(self, elevator_id, capacity, max_floor, start_floor=1): 
        self.elevator_id = elevator_id
        self.capacity = capacity
        self.current_floor = start_floor 
        self.max_floor = max_floor
        self.direction = Direction.IDLE 
        self.boarded_passengers:list[Passenger] = []
        self.waiting_passengers:list[Passenger] = []  
        
    @property
    def drop_off_floors(self): 
        return { passenger.request.dest for passenger in self.boarded_passengers }
    
    @property
    def pick_up_floors(self): 
        return { passenger.request.source for passenger in self.waiting_passengers }
    
    @property
    def target_floors(self):
        return self.pick_up_floors | self.drop_off_floors
    
    @property
    def available_capacity(self) -> int:
        return self.capacity - len(self.boarded_passengers)
    
    def get_local_pickup_direction(self) -> Direction:
        for passenger in self.waiting_passengers:
            if passenger.request.source == self.current_floor:
                return passenger.direction

        return Direction.IDLE
                
    def next_direction(self) -> Direction:
        targets = self.target_floors

        if not targets:
            return Direction.IDLE

        has_above = any(f > self.current_floor for f in targets)
        has_below = any(f < self.current_floor for f in targets)

        # Priority 1: Continue existing direction
        if self.direction == Direction.UP and has_above:
            return Direction.UP

        if self.direction == Direction.DOWN and has_below:
            return Direction.DOWN

        # Priority 2: Serve passengers at current floor
        if self.available_capacity > 0:
            local_direction = self.get_local_pickup_direction()

            if local_direction != Direction.IDLE:
                return local_direction

        # Priority 3: Move toward nearest remaining target
        remaining = targets - {self.current_floor}

        if not remaining:
            return Direction.IDLE

        nearest = min(
            remaining,
            key=lambda f: abs(f - self.current_floor)
        )

        return (
            Direction.UP
            if nearest > self.current_floor
            else Direction.DOWN
        )
    
    
    def assign(self, passenger:Passenger): 
        self.waiting_passengers.append(passenger)
        
    def move(self):
       next_floor = self.current_floor + self.direction 
       
       if not(1 <= next_floor <= self.max_floor):
           raise ValueError("Elevator movement outside building floor boundries")
       
       self.current_floor = next_floor
       
    def drop_off(self)->list[Passenger]: 
        drop_off_passenger_list = []
        remaining_passengers = [] 
        for passenger in self.boarded_passengers:
            if passenger.request.dest == self.current_floor:
                drop_off_passenger_list.append(passenger)
            else:
                remaining_passengers.append(passenger)
        
        self.boarded_passengers = remaining_passengers
        return drop_off_passenger_list
    
    def pick_up(self)->list[Passenger]: 
        pick_up_passenger_list = []
        remaining_waiting_passengers = []
        
        
        for passenger in self.waiting_passengers:
            same_floor = passenger.request.source == self.current_floor
            matching_direction = passenger.direction == self.direction
            
            has_capacity = self.available_capacity > 0 
            
            if same_floor and matching_direction and has_capacity:
                pick_up_passenger_list.append(passenger)
                self.boarded_passengers.append(passenger)
            else:
                remaining_waiting_passengers.append(passenger)
        
        self.waiting_passengers = remaining_waiting_passengers
        return pick_up_passenger_list
    
    def service_floor(self) -> tuple[list[Passenger], list[Passenger]]:
        dropped = self.drop_off()
        self.direction = self.next_direction()
        boarded = self.pick_up()

        return dropped, boarded
    
    def clone(self)->"Elevator":
        cloned = copy.copy(self)
        cloned.boarded_passengers = list(self.boarded_passengers)
        cloned.waiting_passengers = list(self.waiting_passengers)
        return cloned 

    def project(
        self,
        current_time: int,
        extra_passenger: Passenger | None = None
    ) -> dict[str, int]:
        pass 
            