# NeLu — Disaster Management & Dynamic Routing Simulator

NeLu is a research/education Python simulation platform for GIS-based
disaster response: synthetic flood generation, crowdsourced SOS events,
AI-assisted triage, an offline phone-to-phone mesh relay, and flood-aware
A*/Dijkstra routing. See [`CLAUDE.md`](../CLAUDE.md) for the full
specification this implementation follows.

**This is a simulation, not a real-world system.** No real OpenStreetMap,
Sentinel-1, or field-deployed mesh data is used — see the "Important
Engineering Rule" (CLAUDE.md section 24) and the honesty notice in the
generated reports.

## Quick start

```bash
cd nelu
pip install -r requirements.txt
python -m pytest tests/ -v          # 14 unit tests: routing, mesh, triage, GIS
python -m app.main                  # runs scenarios A-D, writes experiments/
python -m app.report.generate            # technical HTML report
python -m app.report.generate_explainer  # plain-language HTML report
```

Both report generators read `experiments/summary.json` (produced by
`app.main`) and write a single self-contained HTML file to the project's
parent directory.

## Project layout

```
nelu/
├── config.yaml              # every tunable simulation parameter
├── app/
│   ├── config/               # config.yaml loader (dataclasses)
│   ├── models/                # SOS, road edge, flood field, mesh node
│   ├── gis/                   # synthetic city/road network, spatial ops
│   ├── flood/                 # synthetic flood generator (Sentinel-1 out of scope)
│   ├── routing/                # Dijkstra, A*, flood-aware dynamic cost
│   ├── ai/                     # rule-based triage + ML comparison (LR/RF/XGBoost)
│   ├── mesh/                   # store-and-forward phone mesh simulation
│   ├── simulation/             # scenarios A-D, SOS generator, metrics
│   ├── report/                 # chart rendering + HTML report generators
│   └── main.py                 # end-to-end experiment runner
├── tests/                      # pytest unit tests (spec section 19)
└── experiments/                 # generated per-run output (git-ignored)
```

## Scenarios

| Key | Name | Flood severity | Internet | SOS count |
|-----|------|-----------------|----------|-----------|
| A | Normal | none | yes | 15 |
| B | Urban Flood | moderate | yes | 45 |
| C | Disaster + Network Failure | high | no | 80 |
| D | Severe Disaster | extreme | no | 140 |

All four scenarios share the same synthetic city and road network; only
disaster severity and network-availability parameters change, so results
are directly comparable across scenarios.

## Known limitations

See the "Limitations & challenges" section of the generated technical
report, and the "Thật hay mô phỏng?" section of the plain-language report,
for a full list (synthetic road network instead of real OSM, weak-supervision
AI labels, packet/graph-level mesh model, distance-decay flood instead of
Sentinel-1/U-Net).
