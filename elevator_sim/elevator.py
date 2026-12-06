import copy
from .models import Passenger, Direction

class Elevator(): 
    def __init__(self, elevator_id, capacity, max_floor, start_floor=1, priority_threshold=600): 
        self.elevator_id = elevator_id
        self.capacity = capacity
        self.current_floor = start_floor 
        self.max_floor = max_floor
        self.priority_threshold = priority_threshold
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
    
    def get_priority_passenger(self, current_time:int)->Passenger | None:
        if self.waiting_passengers:
            first_waiting_passenger = self.waiting_passengers[0]
            first_waiting_passenger_time = first_waiting_passenger.request.time
            
            return ( first_waiting_passenger
                if current_time-first_waiting_passenger_time >= self.priority_threshold else None)
        return None
    
    def get_priority_direction(self, priority_passenger:Passenger) -> Direction:
        # Has boarded passengers	Continue serving existing drop-off floors only
        if self.boarded_passengers:
            return self.next_direction(drop_off_only=True)

        # Empty and not at priority passenger's source	Move directly toward their source
        if self.current_floor < priority_passenger.request.source:
            return Direction.UP
        elif self.current_floor > priority_passenger.request.source:
            return Direction.DOWN
        else:
            # Empty and at priority passenger's source	Return the priority passenger's desired direction
            return priority_passenger.direction
        
        
    def next_direction(self, drop_off_only=False) -> Direction:
        
        targets = self.drop_off_floors if drop_off_only else self.target_floors
        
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
        if not drop_off_only and self.available_capacity > 0:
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
           raise ValueError("Elevator movement outside building floor boundaries")
       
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
    
    def pick_up(self, priority_passenger: Passenger|None = None)->list[Passenger]: 
        if priority_passenger is not None and self.boarded_passengers:
            return [] 
        
        pick_up_passenger_list = []
        remaining_waiting_passengers = []
        
        for passenger in self.waiting_passengers:
            same_floor = passenger.request.source == self.current_floor
            matching_direction = passenger.direction == self.direction
            
            allowed_to_board = ( priority_passenger is None or passenger is priority_passenger )
            
            has_capacity = self.available_capacity > 0 
            
            if (same_floor and matching_direction 
                and has_capacity and allowed_to_board):
                pick_up_passenger_list.append(passenger)
                self.boarded_passengers.append(passenger)
            else:
                remaining_waiting_passengers.append(passenger)
        
        self.waiting_passengers = remaining_waiting_passengers
        return pick_up_passenger_list
    
    def service_floor(self, current_time) -> tuple[list[Passenger], list[Passenger]]:
       
        dropped = self.drop_off()

        priority_passenger = self.get_priority_passenger(current_time)

        if priority_passenger is not None:
            self.direction = self.get_priority_direction(priority_passenger)
        else:
            self.direction = self.next_direction()

        boarded = self.pick_up(priority_passenger)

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
        
        cloned_elevator = self.clone()
        
        if extra_passenger is not None: 
            cloned_elevator.assign(extra_passenger)
            
        passenger_count = (
            len(cloned_elevator.waiting_passengers)
            + len(cloned_elevator.boarded_passengers)
        )

        max_time = current_time + 2 * cloned_elevator.max_floor * max(1, passenger_count)
                
        drop_off_time_map = {} 
        
        while True: # for every time tick until all passengers are dropped and all requests are processed
            if current_time > max_time:
                raise RuntimeError(f"Simulation exceeded maximum time of {max_time} ticks")

            dropped, _ = cloned_elevator.service_floor(current_time)
            
            for passenger in dropped: 
                drop_off_time_map[passenger.request.passenger_id] = current_time
        
            if not cloned_elevator.waiting_passengers and not cloned_elevator.boarded_passengers:
                break
            
            cloned_elevator.move()
            current_time += 1 
        
        return drop_off_time_map