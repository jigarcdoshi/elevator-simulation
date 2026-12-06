from .models import Passenger

def summarize(passengers: list[Passenger])->dict:
    passenger_count = len(passengers)
    if not passenger_count: 
        return {
            "passenger_count": passenger_count,
        }
    
    min_wait_times = float("inf")
    max_wait_times = float("-inf")
    
    min_total_times = float("inf")
    max_total_times = float("-inf")
    
    sum_wait_times = 0
    sum_total_times = 0
        
    for passenger in passengers:
        min_wait_times = min(min_wait_times, passenger.wait_time)
        max_wait_times = max(max_wait_times, passenger.wait_time)
        sum_wait_times += passenger.wait_time
        
        min_total_times = min(min_total_times, passenger.total_time)
        max_total_times = max(max_total_times, passenger.total_time)
        sum_total_times += passenger.total_time
        
    return {
        "passenger_count": passenger_count,
        "wait_time" : { 
            "min": min_wait_times,
            "max": max_wait_times,
            "avg": sum_wait_times/passenger_count
        },
        "total_time" : { 
            "min": min_total_times,
            "max": max_total_times,
            "avg": sum_total_times/passenger_count
        },    
    }