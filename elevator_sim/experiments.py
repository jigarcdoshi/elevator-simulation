from time import perf_counter
from .dispatchers import (
    RoundRobinDispatcher, 
    CostBasedDispatcher, 
    NearestElevatorDispatcher
)
from .simulation import Simulation
from .stats import summarize
from .workloads import generate_requests

def main():
    num_floors = 20
    num_elevators = 4
    capacity = 8
    passenger_count = 100
    arrival_window = 200
    priority_threshold = 600
    seed = 42

    traffic_patterns = [
        "uniform",
        "morning_rush",
        "evening_rush",
        "mixed"
    ]
    for pattern in traffic_patterns:
        print(f"\nTraffic pattern: {pattern}")

        requests = generate_requests(
            num_floors,
            passenger_count,
            arrival_window,
            seed,
            traffic_pattern=pattern
        )

        results = run_benchmark(
            requests,
            num_floors,
            num_elevators,
            capacity,
            priority_threshold
        )

        display_results(results)


def run_benchmark(requests, num_floors, num_elevators,
                  capacity, priority_threshold=600) -> dict:
    
    dispatchers = {
        "RoundRobin": RoundRobinDispatcher(),
        "NearestElevator": NearestElevatorDispatcher(),
        "CostBased": CostBasedDispatcher()
    }
    results = {}
    
    for name, dispatcher in dispatchers.items():
        simulation = Simulation(num_floors, num_elevators, capacity, dispatcher, priority_threshold)
        start_time = perf_counter()
        simulation.run(requests)
        execution_time_ms = (perf_counter()-start_time)*1000
        results[name] = {
            "execution_time_ms" : execution_time_ms,
            "simulation_ticks" : simulation.current_time,
            "values" : summarize(simulation.passengers)
        }
    return results 


def display_results(results: dict):

    print("\n" + "=" * 80)
    print("DISPATCHER PERFORMANCE COMPARISON")
    print("=" * 80)

    print(f"{'Metric':<28}", end="")
    for name in results:
        print(f"{name:>17}", end="")
    print()

    print("-" * 80)

    metrics = [
        ("Passengers served", "passenger_count", None),
        ("Minimum wait time", "wait_time", "min"),
        ("Maximum wait time", "wait_time", "max"),
        ("Average wait time", "wait_time", "avg"),
        ("Minimum total time", "total_time", "min"),
        ("Maximum total time", "total_time", "max"),
        ("Average total time", "total_time", "avg"),
        ("Simulation ticks", "simulation_ticks", None),
        ("Execution time (ms)", "execution_time_ms", None)
    ]

    for label, key, subkey in metrics:
        print(f"{label:<28}", end="")

        for result in results.values():
            if key in result:
                value = result[key]
            elif subkey is not None:
                value = result["values"].get(key, {}).get(subkey)
            else:
                value = result["values"].get(key)

            if isinstance(value, float):
                print(f"{value:>17.2f}", end="")
            elif value is None:
                print(f"{'N/A':>17}", end="")
            else:
                print(f"{value:>17}", end="")

        print()

    print("=" * 80)

def run_scalability_benchmark():

    scenarios = [
        ("Baseline",          20, 4, 100, 200),
        ("Moderate load",     20, 4, 250, 200),
        ("Heavy load",        20, 4, 500, 200),
        ("More elevators",    20, 8, 500, 200),
        ("Larger building",   50, 8, 500, 200),
        ("Stress test",       50, 8, 1000, 200)
    ]

    capacity = 8
    priority_threshold = 600
    seed = 42

    for name, floors, elevators, passengers, window in scenarios:

        print(f"\nScenario: {name}")
        print(f"Floors: {floors}, Elevators: {elevators}, "
              f"Passengers: {passengers}, Arrival window: {window}")

        requests = generate_requests(
            floors,
            passengers,
            window,
            seed,
            traffic_pattern="uniform"
        )

        results = run_benchmark(
            requests,
            floors,
            elevators,
            capacity,
            priority_threshold
        )

        display_results(results)


if __name__ == "__main__":
    main()
    run_scalability_benchmark()