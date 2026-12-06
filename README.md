# Elevator System Simulation

A Python discrete-time destination-dispatch simulator that compares three elevator assignment strategies using the same building configuration and passenger requests. The simulation models capacity, direction-aware pickups, immutable assignments and eventual service, and produces per-tick elevator positions and passenger journey statistics. An optional Streamlit dashboard replays the recorded output.

## Quick start

Python 3.12 was used for local execution. The core simulator uses only the Python standard library.

From the repository root:

```bash
python -m elevator_sim requests.csv --algorithm all
```

Run a single strategy or change the building configuration:

```bash
python -m elevator_sim requests.csv --algorithm costbased
python -m elevator_sim requests.csv --floors 50 --elevators 8 --capacity 8 --priority-threshold 600 --algorithm all
python -m elevator_sim --help
```

| Option | Default | Description |
|---|---:|---|
| `--floors` | 20 | Number of floors, numbered from 1 |
| `--elevators` | 4 | Number of elevators |
| `--capacity` | 8 | Maximum onboard passengers per elevator |
| `--priority-threshold` | 600 | Priority activation threshold in ticks |
| `--algorithm` | all | `roundrobin`, `nearestcar`, `costbased`, or `all` |
| `--out` | output | Output directory |

### Interactive dashboard (optional)

```bash
python -m pip install streamlit plotly pandas
python -m elevator_sim requests.csv --algorithm all
python -m streamlit run app.py
```

Open the local URL printed by Streamlit (normally `http://localhost:8501`). Select a dispatcher, scrub the time slider or use playback controls to view elevator positions. The performance comparison tab displays passenger and completion metrics. The dashboard reads the default `output/` directory; regenerate all three outputs with the same input and configuration for a fair comparison. It does not rerun the simulation.

### Tests and benchmarks

```bash
python -m pip install pytest
python -m pytest tests -v
python -m elevator_sim.experiments
```

The experiments module contains `main()` for the traffic-pattern comparison and `run_scalability_benchmark()` for scaling scenarios. Select the desired function in its `if __name__ == "__main__"` block, or call it directly:

```bash
python -c "from elevator_sim.experiments import main; main()"
python -c "from elevator_sim.experiments import run_scalability_benchmark; run_scalability_benchmark()"
```

## Input and output

The CLI accepts a CSV containing integer request timestamps, unique passenger IDs, origin floors and destination floors. A header is optional. For example:

```csv
time,id,source,dest
0,P1,1,10
0,P2,1,15
2,P3,3,12
```

The simulation can also be used programmatically:

```python
from elevator_sim.models import Request
from elevator_sim.simulation import Simulation
from elevator_sim.dispatchers import CostBasedDispatcher
from elevator_sim.stats import summarize

simulation = Simulation(num_floors=20, num_elevators=4, capacity=8,
                        dispatcher=CostBasedDispatcher(), priority_threshold=600)
simulation.run([Request(0, "P1", 1, 10)])
print(summarize(simulation.passengers))
```

Each selected algorithm writes three files under `output/<algorithm>/`:

| File | Contents |
|---|---|
| `positions.csv` | One row per timestamp from zero through completion, with columns `time,E0,E1,...` |
| `passengers.csv` | Passenger ID, origin, destination, request time, assigned elevator, pickup and drop-off timestamps, wait and total times |
| `summary.json` | Passenger count; min, max and average wait and total times; configuration and final simulation timestamp |

Waiting time = pickup time − request time. Travel time = drop-off time − pickup time. Total time = drop-off time − request time. For empty workloads the statistics contain only a zero passenger count, plus CLI metadata in the JSON output.

## Architecture

```mermaid
flowchart TD
    CLI[CLI / experiments] --> S[Simulation]
    CSV[CSV reader / workload generator] --> S
    S --> D[Dispatcher strategy]
    D --> E[Elevator]
    S --> E
    S --> P[Passenger lifecycle]
    P --> R[Immutable Request]
    E -. Cost-based projection .-> E
    S --> H[Position history]
    S --> T[Statistics]
    H --> O[CSV / JSON output]
    T --> O
    O --> V[Streamlit viewer]
```

| Module | Responsibility |
|---|---|
| `models.py` | Immutable `Request`, `Passenger` state and timestamps, direction and state enums |
| `elevator.py` | Elevator movement, capacity, pickup/drop-off, LOOK scheduling, priority handling and route projection |
| `simulation.py` | Global clock, request validation, immediate assignment, state transitions and position logging |
| `dispatchers.py` | Abstract `Dispatcher` interface and three interchangeable implementations |
| `stats.py` | Single-pass passenger statistics |
| `files.py` | CSV parsing and CSV/JSON exports |
| `workloads.py` | Seeded synthetic traffic generation |
| `experiments.py` | Comparative benchmarks and scaling scenarios |
| `__main__.py` | CLI entry point |
| `app.py` | Optional dashboard, independent of scheduling logic |
| `tests/` | Functional and strategy-specific pytest suites |

### Simulation lifecycle

At each tick, the simulation releases requests whose timestamp equals the current clock and immediately assigns each to a specific elevator. It then services the current floor of each elevator (drop off, select direction, pick up), records actual passenger state transitions, and logs elevator positions. If work remains, elevators move by at most one floor and the clock advances by one tick. The run terminates when there are no future requests and all accepted passengers have arrived.

The input list is validated and indexed by timestamp up front to support unsorted CSV input. Future requests are not supplied to dispatchers or used to predict routes; only current arrivals and already assigned passengers influence scheduling. A streaming request feed would provide stricter separation from future input.

### Local scheduling: LOOK

Elevators maintain separate waiting and boarded passenger lists. Normal scheduling continues in the current direction while there are outstanding target floors ahead; otherwise it considers local pickups and moves toward a remaining target. Pickups require the correct floor, compatible travel direction and available capacity. Drop-offs occur before pickups. The same local scheduler is shared across all assignment strategies.

### Dispatcher strategies

| Strategy | Assignment rule | Per-request assignment cost |
|---|---|---|
| Round Robin | Cycle through elevator IDs | O(1) |
| Direction-aware Nearest Car | Distance to pickup plus a penalty for incompatible direction or movement away from the pickup | O(E) |
| Cost-Based | Evaluate marginal journey cost using hypothetical routes | O(E × T × P) upper estimate |

E is the elevator count, T the longest candidate projection duration, and P the maximum outstanding workload per candidate. These estimates exclude the cost of the actual simulation loop. Ties select the first candidate for Nearest Car and Cost-Based. The nearest strategy does not directly account for capacity or queue length.

The dispatcher interface follows the Strategy pattern: `Simulation` calls `select_elevator(passenger, elevators)` without depending on a concrete policy. New strategies can be added without changing the simulation loop.

### Cost-Based assignment and route projection

For each elevator, the dispatcher projects its current workload twice: once without the incoming passenger and once with that passenger included. It selects the lowest score:

```
cost = (predicted_new_dropoff - new_request_time)
       + sum(predicted_after[p] - predicted_before[p] for existing p)
```

This equally weights the new passenger's total journey and the net change in existing passengers' completion times. A negative existing-passenger delta is allowed. It is a greedy, online heuristic, not a global optimum.

Projection shallow-copies the elevator and independently copies its waiting and boarded lists. Passenger references are shared but treated as read-only. The clone executes the same floor-service and movement methods as the actual simulation, with a local clock; it records predicted drop-offs without updating real passenger timestamps or assignments. This avoids duplicating scheduling logic and ensures projections use the same fairness rules. Predictions exclude future arrivals and may change when subsequent requests are assigned.

The projection guard scales with floor count and outstanding passenger count instead of using a fixed 1,000-tick limit. This is a conservative safety allowance, not a proven tight bound.

### Fairness and starvation prevention

The oldest waiting passenger becomes a priority passenger when their waiting time reaches the configurable threshold. The assigned elevator stops accepting normal pickups, completes onboard drop-offs, travels to the priority passenger and boards only that passenger. Normal scheduling resumes when there is no eligible priority passenger. This policy ensures older requests are not continually bypassed, at the cost of lower utilization under sustained congestion.

The default threshold is 600 ticks, selected after benchmarking. It is a priority activation threshold, **not a guaranteed maximum waiting time**. The strict policy can substantially reduce throughput when many passengers become eligible at once. Capacity reservation is a potential improvement.

## Testing

The five intended suites contain 63 test cases (including parameterized cases):

| Suite | Cases |
|---|---:|
| Round Robin | 10 |
| Nearest Car | 13 |
| Cost-Based | 15 |
| Fairness | 8 |
| Validation and statistics | 17 |

Coverage includes capacity, direction, simultaneous and unsorted requests, idle gaps, multi-elevator assignment, projection accuracy and isolation, marginal cost, priority scheduling, invalid configuration and requests, and empty/fractional statistics. All 63 automated tests pass using python -m pytest tests. The test suite covers core simulation behavior, dispatching strategies, route projection, state isolation, fairness, configuration validation and passenger statistics.

## Benchmark findings

The following are observed local benchmark results, not theoretical predictions. Each strategy used identical requests within a scenario, with fresh simulation and dispatcher instances. Synthetic workloads used seed 42. Runtime was measured using `perf_counter()` around the simulation run; it excludes CSV exports and dashboard rendering. Execution times are single-run measurements and depend on hardware and environment.

### Traffic patterns

20 floors, 4 elevators, capacity 8, 100 passengers arriving within 200 ticks. Original fairness threshold: 50 ticks; no actual passenger wait reached that threshold in these runs.

| Traffic | Avg wait RR | Avg wait Nearest | Avg wait Cost | Avg total RR | Avg total Nearest | Avg total Cost |
|---|---:|---:|---:|---:|---:|---:|
| Uniform | 12.18 | 7.54 | 3.78 | 19.14 | 14.50 | 10.74 |
| Morning rush | 14.27 | 10.86 | 9.16 | 23.64 | 20.23 | 18.53 |
| Evening rush | 13.43 | 9.54 | 6.98 | 22.80 | 18.91 | 16.35 |
| Mixed | 15.67 | 7.81 | 4.05 | 25.45 | 17.59 | 13.83 |

Cost-Based reduced average waiting time by approximately 36–74% versus Round Robin in these workloads. Its runtime was approximately 29–41 ms versus roughly 3 ms for the simpler strategies. Morning rush showed the smallest relative gain; mixed traffic showed the largest. These are observations from one seed, not universal performance guarantees.

### Scalability and fairness experiment

An initial scaling experiment exposed a fixed projection limit and severe throughput degradation under the original 50-tick strict fairness policy. The projection limit was made workload-dependent. In the stress scenario (50 floors, 8 elevators, capacity 8, 1,000 passengers within 200 ticks), the fairness threshold was then varied while keeping the workload constant.

| Priority threshold | Avg wait RR | Avg wait Nearest | Avg wait Cost | Max wait RR | Max wait Nearest | Max wait Cost |
|---|---:|---:|---:|---:|---:|---:|
| 50 | 1825.62 | 2064.86 | 861.69 | 4076 | 7636 | 2240 |
| 600 | 114.51 | 251.71 | 65.61 | 425 | 1636 | 329 |
| 100,000 (effectively disabled) | 114.51 | 215.50 | 65.61 | 425 | 765 | 329 |

With the selected threshold of 600, the stress-test results were:

| Metric | Round Robin | Nearest Car | Cost-Based |
|---|---:|---:|---:|
| Passengers served | 1000 | 1000 | 1000 |
| Average total journey (ticks) | 131.51 | 268.71 | 82.61 |
| Completion timestamp (ticks) | 544 | 1843 | 441 |
| Execution time (ms) | 43.60 | 104.78 | 12836.27 |

At a threshold of 50, priority mode frequently prevented elevators from using their full capacity, creating a feedback loop of longer queues and more priority requests. Raising the threshold improved throughput substantially in this experiment. Nearest Car still suffered when the threshold activated. Cost-Based improved passenger outcomes but had substantially greater computational cost. This motivated the configurable 600-tick default, rather than eliminating fairness entirely.

## Assumptions and trade-offs

- One tick represents travel of at most one floor. A one-second-per-tick interpretation motivates the 600-tick default, but the simulation is not a calibrated real-time physical elevator model.
- Elevators start at floor 1, serve all floors, and have identical configurable capacity. Door operation, boarding and alighting take no extra ticks. No acceleration, breakdowns or express elevators are modeled.
- Requests specify both origin and destination. Assignment is immediate and permanent; destinations are immutable. Same-tick requests are processed in input order.
- The simulation assumes a finite input workload and uses safety limits to detect runs that fail to complete. Eventual service under the tested workloads is distinct from a hard waiting-time SLA under arbitrary continuous arrivals.
- Invalid configuration and malformed CSV rows raise errors; invalid semantic requests and duplicate accepted IDs are logged and skipped by the simulation. Statistics refer to accepted, completed passengers.
- Position history is retained in memory before export; memory grows with elevator count and number of simulated ticks.
- The model is single-threaded and deterministic for a fixed input and configuration. Benchmark runtimes may vary.

## Improvements with more time

1. Replace strict priority pickup with capacity reservation and bounded route deviations; validate starvation guarantees and throughput with sustained traffic.
2. Cache unchanged baseline projections, shortlist candidate cars, and investigate event-based internal projections while retaining one-tick actual simulation output.
3. Track outstanding passengers incrementally instead of scanning historical passenger state every tick; stream position history to disk for large runs.
4. Introduce a streaming request feed to enforce the boundary between future input and current dispatch decisions.
5. Benchmark multiple seeds, repeated execution timings, arrival rates and capacity configurations; report tail percentiles and occupancy alongside mean and maximum journey times.
6. Add randomized invariant tests and CLI/file integration tests. Explore zone-based dispatch, express elevators and more realistic door/boarding timing.

## Development time

**Total time spent: approximately 17–18 hours.**

Development followed two AI-assisted workflows:

- **Collaborative implementation:** I designed and implemented the core simulation, LOOK routing, dispatch strategies, route projection and fairness logic through incremental coding and AI-assisted design/code review. AI generated regression tests, which I ran and used to verify the implementation.
- **Specification-driven delegation:** I defined the interfaces, expected behavior and acceptance criteria for supporting tooling, then delegated workload generation, benchmark reporting, scalability harness code, CSV/CLI and dashboard implementation to AI. I implemented the benchmark orchestration myself and ran and interpreted the experiments, including the fairness threshold investigation. I executed the CLI and verified the dashboard locally.

The following specification documents capture the functional requirements, implementation contracts, design constraints and acceptance criteria used to guide AI-assisted development of the supporting components.

- [Scalability and benchmarking specification](docs/scalability-spec.md)
- [CSV and CLI specification](docs/csv-cli-spec.md)
- [Interactive dashboard specification](docs/ui-spec.md)

The 17–18 hours are my approximate total project effort, not a measured per-task time breakdown.
