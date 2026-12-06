"""CSV input and output for the elevator simulator."""
import csv
import json
from pathlib import Path
from .models import Request


def read_requests(path):
    requests = []
    with open(path, newline='', encoding='utf-8-sig') as file:
        reader = csv.reader(file, skipinitialspace=True)
        for line_no, row in enumerate(reader, 1):
            row = [value.strip() for value in row]
            if not any(row):
                continue
            if [v.lower() for v in row] in (["time", "id", "source", "dest"], ["time", "passenger_id", "source", "dest"]):
                continue
            if len(row) != 4:
                raise ValueError(f'{path}:{line_no}: expected time,id,source,dest')
            try:
                time, passenger_id, source, dest = row
                if not passenger_id:
                    raise ValueError('empty passenger ID')
                requests.append(Request(int(time), passenger_id, int(source), int(dest)))
            except ValueError as exc:
                raise ValueError(f'{path}:{line_no}: {exc}') from exc
    return requests


def write_positions(path, position_history, num_elevators):
    with open(path, 'w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(['time'] + [f'E{i}' for i in range(num_elevators)])
        for time, positions in position_history:
            writer.writerow([time, *positions])


def write_passengers(path, passengers):
    with open(path, 'w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(['id', 'source', 'dest', 'request_time', 'elevator',
                         'pickup_time', 'drop_off_time', 'wait_time', 'total_time'])
        for p in passengers:
            writer.writerow([p.request.passenger_id, p.request.source, p.request.dest,
                             p.request.time, p.assigned_elevator, p.pickup_time,
                             p.drop_off_time, p.wait_time, p.total_time])


def write_summary(path, summary):
    Path(path).write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
