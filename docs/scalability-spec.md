# Specification: Benchmarking and scalability

**Status:** Implemented and exercised locally. Retrospective specification reconstructed from development discussions.

## Objective and scope
Compare Round Robin, direction-aware Nearest Car and Cost-Based dispatch on identical reproducible workloads; distinguish simulated passenger experience from actual computation time; identify bottlenecks without redesigning the simulation engine.

## Implementation contract
- `workloads.py`: `generate_requests(num_floors, passenger_count, arrival_window, seed=42, traffic_pattern="uniform") -> list[Request]`. Generate unique IDs, timestamps in `[0, arrival_window)`, valid distinct source/destination floors, and return requests ordered by time. Support uniform, morning rush (ground to upper floors), evening rush (upper floors to ground), and mixed (approximately equal morning/evening traffic).
- `experiments.py`: `run_benchmark(requests, num_floors, num_elevators, capacity, priority_threshold)` constructs fresh dispatcher and simulation instances for each strategy and runs the same request list. Measure wall-clock elapsed milliseconds with `perf_counter()` around `Simulation.run()` only. Reuse `summarize()`; return per-strategy `values`, `simulation_ticks`, and `execution_time_ms`.
- `display_results(results)` prints passenger count, min/max/mean wait and total times, completion timestamp and runtime. Handle absent statistics as N/A.
- `run_scalability_benchmark()` varies workload and building dimensions with capacity 8, seed 42 and uniform traffic. Do not expose future requests to dispatch decisions.

## Experiment matrix
| Scenario | Floors | Cars | Passengers | Arrival window (ticks) |
|---|---:|---:|---:|---:|
| Baseline | 20 | 4 | 100 | 200 |
| Moderate | 20 | 4 | 250 | 200 |
| Heavy | 20 | 4 | 500 | 200 |
| More elevators | 20 | 8 | 500 | 200 |
| Larger building | 50 | 8 | 500 | 200 |
| Stress | 50 | 8 | 1000 | 200 |

Run the stress scenario with fairness thresholds 50, 600 and 100,000 while holding other parameters constant. Retain projection safety checks; a workload-dependent allowance may replace a fixed limit if legitimate routes exceed it.

## Acceptance criteria and verification
- All strategies complete and serve the expected number of passengers for each scenario: observed in local runs after adjusting the projection guard.
- Comparisons use the same seed, requests and building configuration within a scenario: established by benchmark orchestration.
- Record actual results, not assumed superiority. At threshold 600, stress-test average waits were 114.51, 251.71 and 65.61 ticks respectively; runtimes were 43.60, 104.78 and 12,836.27 ms.
- Document strict fairness throughput degradation and cost projection overhead. The selected 600-tick threshold is configurable, not an SLA. Multiple-seed trials and repeated runtime measurements remain future work.

## AI delegation and ownership
Developer implemented benchmark orchestration, ran the experiments, investigated the projection limit and selected the fairness threshold. AI supplied synthetic workload generation, report formatting and the scalability harness, and assisted interpretation. Verification evidence is the observed terminal output; no claim of exhaustive scalability testing is made.
