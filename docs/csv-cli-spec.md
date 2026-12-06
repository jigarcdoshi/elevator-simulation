# Specification: CSV I/O and command-line application

**Status:** Implemented; end-to-end sample verified locally. Retrospective specification reconstructed from development discussions.

## Objective
Provide an executable Python package that reads passenger requests, selects one or all dispatchers, invokes the existing simulation and exports reproducible results without changing scheduling behavior.

## Input and CLI contract
Input CSV columns: `time,id,source,dest` (optional header; `passenger_id` is also accepted in the header). Read integer timestamp and floors and a nonempty string ID into `Request`. Ignore blank rows, trim whitespace, accept UTF-8 with optional BOM. Malformed rows raise a descriptive error including file and line. Semantic validation and duplicate handling remain the simulation's responsibility.

```powershell
python -m elevator_sim requests.csv --algorithm all
```

| Option | Default |
|---|---|
| `--floors` | 20 |
| `--elevators` | 4 |
| `--capacity` | 8 |
| `--max-wait-time` | 600 |
| `--algorithm` | all (or roundrobin, nearestcar, costbased) |
| `--out` | output |

## Implementation and output contract
`__main__.py` parses arguments, reads requests via `files.py`, creates a fresh Simulation and dispatcher for each selected algorithm, calls `run()` and `summarize()`, and writes outputs to `<out>/<algorithm>/`. Use only the standard library. Print a compact summary and output location; report file, configuration or runtime errors with a nonzero exit status.

| File | Schema |
|---|---|
| positions.csv | `time,E0,E1,...` — one row for each recorded tick |
| passengers.csv | `id,source,dest,request_time,elevator,pickup_time,drop_off_time,wait_time,total_time` |
| summary.json | passenger_count, wait_time and total_time (min/max/avg when nonempty), algorithm, simulation_ticks, num_floors, num_elevators, capacity, max_wait_time, request_count |

## Acceptance criteria and verification
- Running the sample with `--algorithm all` creates separate results for three strategies, all serving 10 passengers: verified by local CLI output.
- Observed completion timestamps: Round Robin 43, Nearest Car 37, Cost-Based 31. Average waits: 6.50, 2.90, 2.30 ticks respectively.
- Output schemas match the dashboard contract; Cost-Based positions and summary were supplied for UI development.
- Missing file reports a meaningful error; observed during the initial run before moving the input file to the project root.
- Header handling, malformed rows, custom configuration and empty input are specified; dedicated CLI/parser automated integration tests have not been demonstrated and remain follow-up work.

## AI delegation and ownership
Developer defined package boundaries, CLI workflow, output requirements and configuration decisions. AI implemented `files.py`, `__main__.py` and the sample CSV. Developer integrated the files, resolved the input path issue and executed all three strategies locally.
