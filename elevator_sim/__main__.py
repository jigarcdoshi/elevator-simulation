"""Run the elevator simulation from the command line."""
import argparse
from pathlib import Path
from .dispatchers import RoundRobinDispatcher, NearestElevatorDispatcher, CostBasedDispatcher
from .simulation import Simulation
from .stats import summarize
from .files import read_requests, write_positions, write_passengers, write_summary

DISPATCHERS = {
    'roundrobin': RoundRobinDispatcher,
    'nearestcar': NearestElevatorDispatcher,
    'costbased': CostBasedDispatcher,
}


def main():
    parser = argparse.ArgumentParser(description='Destination-dispatch elevator simulation')
    parser.add_argument('requests', help='Input CSV: time,id,source,dest')
    parser.add_argument('--floors', type=int, default=20)
    parser.add_argument('--elevators', type=int, default=4)
    parser.add_argument('--capacity', type=int, default=8)
    parser.add_argument(
        '--priority-threshold',
        '--max-wait-time',
        dest='priority_threshold',
        type=int,
        default=600
    )
    parser.add_argument('--algorithm', choices=[*DISPATCHERS, 'all'], default='all')
    parser.add_argument('--out', type=Path, default=Path('output'))
    args = parser.parse_args()

    try:
        requests = read_requests(args.requests)
        algorithms = DISPATCHERS if args.algorithm == 'all' else [args.algorithm]
        for name in algorithms:
            simulation = Simulation(num_floors=args.floors, num_elevators=args.elevators,
                                    capacity=args.capacity, dispatcher=DISPATCHERS[name](),
                                    priority_threshold=args.priority_threshold)
            simulation.run(requests)
            summary = summarize(simulation.passengers)
            summary.update(algorithm=name, simulation_ticks=simulation.current_time,
                           num_floors=args.floors, num_elevators=args.elevators,
                           capacity=args.capacity, priority_threshold=args.priority_threshold,
                           request_count=len(requests))
            output = args.out / name
            output.mkdir(parents=True, exist_ok=True)
            write_positions(output / 'positions.csv', simulation.position_history, args.elevators)
            write_passengers(output / 'passengers.csv', simulation.passengers)
            write_summary(output / 'summary.json', summary)
            print(f'\n{name}: {summary["passenger_count"]} passengers served; '
                  f'{simulation.current_time} ticks')
            for metric in ('wait_time', 'total_time'):
                if metric in summary:
                    values = summary[metric]
                    print(f'  {metric}: min={values["min"]}, max={values["max"]}, avg={values["avg"]:.2f}')
            print(f'  Results: {output}')
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f'Error: {exc}\n')


if __name__ == '__main__':
    main()
