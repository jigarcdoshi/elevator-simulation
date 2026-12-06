from .elevator import Elevator
from .models import Passenger, PassengerState, Request
from .dispatchers import Dispatcher
from collections import defaultdict

import logging
logger = logging.getLogger(__name__)
 
class Simulation(): 
    def __init__(self, num_floors, num_elevators, capacity, dispatcher:Dispatcher, priority_threshold=600):
        self.current_time = 0
        self.dispatcher = dispatcher
        if priority_threshold < 0: 
            raise ValueError("Priority threshold cannot be negative")
        if num_floors < 2: 
            raise ValueError(f"Building Configuration issue: num of floors less than 2")
        self.num_floors = num_floors

        if num_elevators < 1: 
            raise ValueError(f"Building Configuration issue: No elevators")
        self.num_elevators = num_elevators
        self.passengers = []
        
        if capacity < 1: 
            raise ValueError("Elevator has no passenger capacity")
        
        self.elevators = []
        for i in range(num_elevators):
            elevator = Elevator(elevator_id=i, capacity=capacity, max_floor=num_floors, priority_threshold=priority_threshold)
            self.elevators.append(elevator)

        self.position_history = []
       
    def update_position_history(self):
        self.position_history.append( (self.current_time, self.current_positions))
    
    @property
    def current_positions(self): 
        return [elevator.current_floor for elevator in self.elevators ]    
        
        
    def validate_requests(self, request: Request) -> None:
        if request.time < 0: 
            raise ValueError("Time cannot be negative")
        if (not(1 <= request.source <= self.num_floors) 
            or not(1 <= request.dest <= self.num_floors)):
            raise ValueError("Request floor is out of building boundary")
        if (request.source == request.dest): 
            raise ValueError("Source and destination cannot be same")
        
    def run(self, requests, max_time=100_000):
        request_dict = defaultdict(list)
        seen_passenger_ids = set()
        
        for request in requests:
            try:
                self.validate_requests(request)
                if request.passenger_id in seen_passenger_ids:
                    raise ValueError(f"Duplicate Passenger ID: {request.passenger_id}")
            except ValueError as e: 
                logger.warning("Skipping request %s: %s",
                    request.passenger_id, e)
                continue
            
            seen_passenger_ids.add(request.passenger_id)
            request_dict[request.time].append(request)
            
        all_passengers_arrived = False
        
        while True: # for every time tick until all passengers are dropped and all requests are processed
            if self.current_time > max_time:
                raise RuntimeError(f"Simulation exceeded maximum time of {max_time} ticks")
            
            #get all requests at current timestamp
            incoming_requests = request_dict.pop(self.current_time, [])
                    
            # process all requests
            for request in incoming_requests:
                passenger = Passenger(request)
                
                # assign elevators 
                selected_elevator:Elevator = self.dispatcher.select_elevator(passenger, self.elevators)
                passenger.assigned_elevator = selected_elevator.elevator_id
                
                #add passenger to passengers list
                self.passengers.append(passenger)
                
                selected_elevator.assign(passenger)
                                
            # handling passenger pickup and drop off and updating elevator's state 
            # i.e next direction, capacity and passenger list
            for elevator in self.elevators:
                dropped, boarded = elevator.service_floor(self.current_time)

                for passenger in dropped:
                    passenger.arrive(self.current_time)

                for passenger in boarded:
                    passenger.board(self.current_time)
                
            # update elevator position history 
            self.update_position_history()
            
            # check termination condition 
            all_passengers_arrived = all(passenger.state == PassengerState.ARRIVED 
                                        for passenger in self.passengers)
                
            simulation_stop = all_passengers_arrived and not(len(request_dict))
            if simulation_stop:
                break 
            
            # move elevators 
            for elevator in self.elevators:
                elevator.move()
            
            # next time tick
            self.current_time += 1 