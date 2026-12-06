# Specification: Interactive simulation dashboard

**Status:** Implemented; developer confirmed local launch works. Retrospective specification reconstructed from development discussions.

## Objective
Provide a lightweight Python-based replay and comparison interface for the demonstration, using recorded simulation outputs rather than introducing a new frontend service or duplicating the scheduling engine.

## Requirements
- Root-level `app.py` using Streamlit, Plotly and Pandas. Optional dependencies only; core simulation remains standard-library based.
- Read `output/{roundrobin,nearestcar,costbased}/positions.csv` and `summary.json`. Use recorded floor count and elevator columns, not a hardcoded building size.
- Dispatcher dropdown selects a recorded run. Display each elevator in a separate colored shaft; vertical axis represents floors. Horizontal timeline selects a frame and shows its actual timestamp and elevator positions. Indicate movement inferred from adjacent recorded frames.
- Provide First, Previous, Play/Pause, Next and Last controls, adjustable playback speed, and bounds-safe frame selection. Switching algorithm resets playback to its initial frame.
- Show selected-run passenger statistics and a separate performance comparison tab with average/max wait, average/max journey and completion ticks.
- Report unavailable or invalid result files; if no usable results exist, show how to generate them. Compare only runs with identical inputs and configurations.
- Do not alter simulator state or rerun scheduling from the dashboard.

## Execution
```powershell
python -m pip install streamlit plotly pandas
python -m elevator_sim requests.csv --algorithm all
python -m streamlit run app.py
```

## Acceptance criteria and verification
| Criterion | Evidence/status |
|---|---|
| Launch locally from project root | Developer confirmed the dashboard works |
| Consume actual CSV/JSON schema | Cost-Based output supplied and used for implementation |
| Select dispatcher and navigate recorded frames | Implemented; individual control checks not separately recorded |
| Render statistics and comparison charts | Implemented; visual acceptance not separately recorded |
| Handle missing output and variable dimensions | Implemented; exhaustive edge-case testing not performed |

## AI delegation and ownership
Developer proposed the timeline and floor visualization, requested a dispatcher dropdown, selected Python/Streamlit rather than React, installed dependencies and launched the dashboard. AI generated the complete application against the actual output schema. The dashboard is a presentation feature, not part of the dispatch algorithm.
