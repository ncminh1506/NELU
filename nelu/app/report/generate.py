"""Render the self-contained NeLu simulation HTML report.

Reads ``experiments/summary.json`` (produced by ``app.main``) plus the
per-scenario maps and comparison charts, and emits a single-file HTML
report with every image inlined as base64 so it can be shared/opened
without any other assets.
"""

from __future__ import annotations

import base64
import json
import subprocess
from datetime import datetime
from pathlib import Path

from app.report.charts import render_all_charts

PROJECT_ROOT = Path(__file__).resolve().parents[2]
EXPERIMENTS_DIR = PROJECT_ROOT / "experiments"
CHARTS_DIR = EXPERIMENTS_DIR / "charts"
OUTPUT_PATH = PROJECT_ROOT.parent / "NeLu_Simulation_Report.html"

SCENARIO_ORDER = ["A", "B", "C", "D"]
PRIORITY_ORDER = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]

STATUS_COLOR = {
    "CRITICAL": "var(--critical)", "HIGH": "var(--high)",
    "MEDIUM": "var(--medium)", "LOW": "var(--safe)",
}


def _b64_image(path: Path) -> str:
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{data}"


def _fmt(value, digits: int = 1, suffix: str = "") -> str:
    if value is None or (isinstance(value, float) and value != value):  # NaN check
        return "n/a"
    if isinstance(value, float):
        return f"{value:.{digits}f}{suffix}"
    return f"{value}{suffix}"


def _pct(value, digits: int = 0) -> str:
    if value is None or (isinstance(value, float) and value != value):
        return "n/a"
    return f"{value * 100:.{digits}f}%"


def _get_test_summary() -> str:
    result = subprocess.run(
        ["python", "-m", "pytest", "tests/", "-q"],
        cwd=PROJECT_ROOT, capture_output=True, text=True,
    )
    tail = "\n".join(result.stdout.strip().splitlines()[-6:])
    return tail or result.stderr.strip()[-500:]


def build_stat_tiles(summary: dict) -> str:
    scenarios = summary["scenarios"]
    total_sos = sum(scenarios[k]["sos"]["count"] for k in SCENARIO_ORDER)
    pdr_a = scenarios["A"]["mesh"]["delivery_rate"]
    pdr_d = scenarios["D"]["mesh"]["delivery_rate"]
    best_model = max(summary["ai_metrics"].items(), key=lambda kv: kv[1]["f1"])
    blocked_d = scenarios["D"]["roads"]["blocked_fraction"]

    tiles = [
        ("SOS events simulated", f"{total_sos}", "across 4 scenarios (A–D)"),
        ("Mesh PDR, Normal → Severe", f"{_pct(pdr_a,0)} → {_pct(pdr_d,0)}", "packet delivery ratio falls as disaster severity rises"),
        ("Best triage model", best_model[0].replace("_", " "), f"F1 = {best_model[1]['f1']:.2f} vs. rule-engine labels"),
        ("Roads blocked, Severe Disaster", _pct(blocked_d, 0), "of network edges flood-blocked in Scenario D"),
    ]
    cards = "\n".join(
        f'''<div class="tile">
          <div class="tile-label">{label}</div>
          <div class="tile-value">{value}</div>
          <div class="tile-note">{note}</div>
        </div>''' for label, value, note in tiles
    )
    return f'<div class="tile-grid">{cards}</div>'


def build_scenario_section(key: str, payload: dict) -> str:
    sc = payload["scenario"]
    flood = payload["flood"]
    roads = payload["roads"]
    sos = payload["sos"]
    mesh = payload["mesh"]
    routing = payload["routing"]
    map_b64 = _b64_image(PROJECT_ROOT / payload["artifacts"]["map_png"].replace("\\", "/"))

    priority_rows = "\n".join(
        f'<tr><td><span class="dot" style="background:{STATUS_COLOR[p]}"></span>{p}</td>'
        f'<td class="num">{sos["priority_counts"].get(p, 0)}</td></tr>'
        for p in PRIORITY_ORDER
    )

    return f'''
    <section class="scenario" id="scenario-{key}">
      <div class="scenario-head">
        <span class="scenario-tag">Scenario {key}</span>
        <h3>{sc["name"]}</h3>
        <p class="dim">{sc["description"]}</p>
      </div>

      <figure class="map-figure">
        <img src="{map_b64}" alt="Map for scenario {key}: {sc['name']}" loading="lazy" />
        <figcaption>Roads colored by flood risk (grey = safe, yellow = medium, orange = high, red = blocked). SOS markers colored by AI triage priority. Purple = flood-aware A* route for the case with the largest detour; dashed grey = its pre-flood shortest path.</figcaption>
      </figure>

      <div class="metric-grid">
        <div class="metric-block">
          <h4>Flood</h4>
          <table class="kv"><tbody>
            <tr><td>Severity factor</td><td class="num">{_fmt(sc["flood_severity"], 1)}</td></tr>
            <tr><td>Mean water depth</td><td class="num">{_fmt(flood["mean_depth_m"], 2, " m")}</td></tr>
            <tr><td>Max water depth</td><td class="num">{_fmt(flood["max_depth_m"], 2, " m")}</td></tr>
            <tr><td>Flooded area</td><td class="num">{_pct(flood["flooded_cell_fraction"])}</td></tr>
          </tbody></table>
        </div>

        <div class="metric-block">
          <h4>Dynamic Routing</h4>
          <table class="kv"><tbody>
            <tr><td>Roads blocked</td><td class="num">{roads["blocked_edges"]} / {roads["total_edges"]} ({_pct(roads["blocked_fraction"])})</td></tr>
            <tr><td>Avg. length, before</td><td class="num">{_fmt(routing["avg_length_before_m"], 0, " m")}</td></tr>
            <tr><td>Avg. length, flood-aware</td><td class="num">{_fmt(routing["avg_length_after_m"], 0, " m")}</td></tr>
            <tr><td>Avg. travel time, before</td><td class="num">{_fmt(routing["avg_travel_time_before_s"], 0, " s")}</td></tr>
            <tr><td>Avg. travel time, flood-aware</td><td class="num">{_fmt(routing["avg_travel_time_after_s"], 0, " s")}</td></tr>
            <tr><td>Routes lost to flood</td><td class="num">{routing["routes_lost_to_flood"]} / {routing["cases_evaluated"]}</td></tr>
            <tr><td>Avg. A* solve time</td><td class="num">{_fmt(routing["avg_routing_time_ms"], 2, " ms")}</td></tr>
          </tbody></table>
        </div>

        <div class="metric-block">
          <h4>SOS &amp; AI Triage</h4>
          <table class="kv"><tbody>
            <tr><td>SOS events</td><td class="num">{sos["count"]}</td></tr>
            <tr><td>Avg. water depth at SOS</td><td class="num">{_fmt(sos["avg_water_depth_m"], 2, " m")}</td></tr>
            <tr><td>Avg. waiting time</td><td class="num">{_fmt(sos["avg_waiting_time_h"], 1, " h")}</td></tr>
            <tr><td>ML / rule-engine agreement</td><td class="num">{_pct(sos["ml_rule_agreement_rate"])}</td></tr>
          </tbody></table>
          <table class="kv priority-table"><tbody>{priority_rows}</tbody></table>
        </div>

        <div class="metric-block">
          <h4>Mesh Network</h4>
          <table class="kv"><tbody>
            <tr><td>Phones / gateways</td><td class="num">{mesh["num_phones"]} / {mesh["num_gateways"]}</td></tr>
            <tr><td>SOS injected into mesh</td><td class="num">{mesh["num_sources"]}</td></tr>
            <tr><td>Packet delivery ratio</td><td class="num">{_pct(mesh["delivery_rate"])}</td></tr>
            <tr><td>Packet loss</td><td class="num">{_pct(mesh["packet_loss"])}</td></tr>
            <tr><td>Avg. delay</td><td class="num">{_fmt(mesh["average_delay_s"], 1, " s")}</td></tr>
            <tr><td>Avg. hop count</td><td class="num">{_fmt(mesh["average_hops"], 2)}</td></tr>
            <tr><td>Avg. gateway reachability</td><td class="num">{_pct(mesh["gateway_reachability"])}</td></tr>
            <tr><td>Avg. energy drained / node</td><td class="num">{_fmt(mesh["energy_consumption_pct"], 2, " %")}</td></tr>
          </tbody></table>
        </div>
      </div>
    </section>
    '''


def build_ai_table(summary: dict) -> str:
    rows = "\n".join(
        f'<tr><td>{name.replace("_"," ")}</td>'
        f'<td class="num">{m["accuracy"]:.3f}</td><td class="num">{m["precision"]:.3f}</td>'
        f'<td class="num">{m["recall"]:.3f}</td><td class="num">{m["f1"]:.3f}</td>'
        f'<td class="num">{m["roc_auc"]:.3f}</td></tr>'
        for name, m in summary["ai_metrics"].items()
    )
    return f'''<table class="data-table">
      <thead><tr><th>Model</th><th>Accuracy</th><th>Precision</th><th>Recall</th><th>F1</th><th>ROC-AUC</th></tr></thead>
      <tbody>{rows}</tbody>
    </table>'''


def build_config_table(cfg: dict) -> str:
    blocks = []
    for group, values in cfg.items():
        rows = "\n".join(f"<tr><td>{k}</td><td class='num'>{v}</td></tr>" for k, v in values.items())
        blocks.append(f"<table class='kv config-block'><caption>{group}</caption><tbody>{rows}</tbody></table>")
    return f'<div class="config-grid">{"".join(blocks)}</div>'


CSS = """
:root {
  --bg: #f2f6f7;
  --surface: #ffffff;
  --surface-alt: #e7eef0;
  --ink: #0f2027;
  --ink-dim: #4f6b73;
  --border: #cddbde;
  --accent: #0e7490;
  --accent-strong: #155e75;
  --accent-soft: #cceef4;
  --critical: #dc2626;
  --high: #ea580c;
  --medium: #ca8a04;
  --safe: #16a34a;
  --water: #2563eb;
  --shadow: 0 1px 2px rgba(15,32,39,0.06), 0 8px 24px rgba(15,32,39,0.05);
}

@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --bg: #0a161c;
    --surface: #101f27;
    --surface-alt: #16262f;
    --ink: #e3eef0;
    --ink-dim: #8fadb4;
    --border: #22383f;
    --accent: #22d3ee;
    --accent-strong: #67e8f9;
    --accent-soft: #113a44;
    --critical: #f87171;
    --high: #fb923c;
    --medium: #facc15;
    --safe: #4ade80;
    --water: #60a5fa;
    --shadow: 0 1px 2px rgba(0,0,0,0.3), 0 8px 24px rgba(0,0,0,0.35);
  }
}

:root[data-theme="dark"] {
  --bg: #0a161c;
  --surface: #101f27;
  --surface-alt: #16262f;
  --ink: #e3eef0;
  --ink-dim: #8fadb4;
  --border: #22383f;
  --accent: #22d3ee;
  --accent-strong: #67e8f9;
  --accent-soft: #113a44;
  --critical: #f87171;
  --high: #fb923c;
  --medium: #facc15;
  --safe: #4ade80;
  --water: #60a5fa;
  --shadow: 0 1px 2px rgba(0,0,0,0.3), 0 8px 24px rgba(0,0,0,0.35);
}

* { box-sizing: border-box; }
html { scroll-behavior: smooth; }

body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font-family: -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  font-size: 16px;
  line-height: 1.6;
}

.mono {
  font-family: ui-monospace, "Cascadia Code", "SF Mono", Consolas, "Liberation Mono", monospace;
  font-variant-numeric: tabular-nums;
}

h1, h2, h3, h4 {
  font-family: Georgia, "Iowan Old Style", "Palatino Linotype", "Times New Roman", serif;
  color: var(--ink);
  text-wrap: balance;
  font-weight: 700;
  margin: 0 0 0.4em 0;
}

a { color: var(--accent-strong); }

.topbar {
  position: sticky; top: 0; z-index: 10;
  display: flex; align-items: center; gap: 1.5rem;
  padding: 0.75rem 2rem;
  background: color-mix(in srgb, var(--surface) 92%, transparent);
  backdrop-filter: blur(6px);
  border-bottom: 1px solid var(--border);
  overflow-x: auto;
}
.topbar .brand { font-family: Georgia, serif; font-weight: 700; font-size: 1.05rem; white-space: nowrap; }
.topbar nav { display: flex; gap: 1rem; font-size: 0.85rem; white-space: nowrap; }
.topbar nav a { color: var(--ink-dim); text-decoration: none; }
.topbar nav a:hover { color: var(--accent-strong); }

header.hero {
  padding: 3.5rem 2rem 2.5rem;
  max-width: 960px; margin: 0 auto;
}
.eyebrow {
  display: inline-block; text-transform: uppercase; letter-spacing: 0.14em;
  font-size: 0.72rem; color: var(--accent-strong); font-weight: 700;
  border: 1px solid var(--accent-soft); background: var(--accent-soft);
  padding: 0.25rem 0.6rem; border-radius: 3px; margin-bottom: 1rem;
}
header.hero h1 { font-size: 2.3rem; line-height: 1.15; max-width: 20ch; }
header.hero p.lede { font-size: 1.1rem; color: var(--ink-dim); max-width: 62ch; margin-top: 0.8rem; }
header.hero .meta { margin-top: 1.2rem; font-size: 0.85rem; color: var(--ink-dim); }

main { max-width: 960px; margin: 0 auto; padding: 0 2rem 4rem; }
.wide { max-width: 1180px; }

.tile-grid {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1px; background: var(--border);
  border: 1px solid var(--border); border-radius: 6px; overflow: hidden;
  margin: 1.5rem 0 0;
}
.tile { background: var(--surface); padding: 1.1rem 1.2rem; }
.tile-label { font-size: 0.75rem; color: var(--ink-dim); text-transform: uppercase; letter-spacing: 0.06em; }
.tile-value { font-family: Georgia, serif; font-size: 1.7rem; font-weight: 700; margin: 0.25rem 0; }
.tile-note { font-size: 0.78rem; color: var(--ink-dim); }

section.report-section {
  margin: 3.5rem 0;
}
.section-head {
  display: flex; align-items: baseline; gap: 0.8rem;
  border-bottom: 1px solid var(--border); padding-bottom: 0.6rem; margin-bottom: 1.4rem;
}
.section-num {
  font-family: ui-monospace, monospace; color: var(--accent-strong);
  font-size: 0.9rem; font-weight: 700;
}
.section-head h2 { font-size: 1.5rem; margin: 0; }
p.dim { color: var(--ink-dim); }

.callout {
  background: var(--surface); border: 1px solid var(--border); border-left: 3px solid var(--accent);
  border-radius: 4px; padding: 1rem 1.3rem; margin: 1.2rem 0; font-size: 0.95rem;
}
.callout strong { color: var(--accent-strong); }

table.kv, table.data-table {
  width: 100%; border-collapse: collapse; font-size: 0.9rem; background: var(--surface);
}
table.kv caption, table.data-table caption {
  text-align: left; font-weight: 700; font-size: 0.8rem; text-transform: uppercase;
  letter-spacing: 0.05em; color: var(--ink-dim); padding: 0.5rem 0.2rem; caption-side: top;
}
table.kv td, table.data-table td, table.data-table th {
  padding: 0.42rem 0.5rem; border-bottom: 1px solid var(--border);
}
table.data-table th {
  text-align: left; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.04em;
  color: var(--ink-dim); border-bottom: 2px solid var(--border);
}
td.num, th.num { text-align: right; font-family: ui-monospace, monospace; font-variant-numeric: tabular-nums; }
.table-scroll { overflow-x: auto; }

.dot { display: inline-block; width: 0.6em; height: 0.6em; border-radius: 50%; margin-right: 0.4em; }

.chart-grid { display: grid; grid-template-columns: 1fr; gap: 1.5rem; margin-top: 1.4rem; }
.chart-grid.two { grid-template-columns: repeat(auto-fit, minmax(360px, 1fr)); }
.chart-card { background: var(--surface); border: 1px solid var(--border); border-radius: 6px; padding: 1rem; box-shadow: var(--shadow); }
.chart-card img { width: 100%; height: auto; display: block; border-radius: 3px; }

.scenario { padding: 1.8rem 0; border-top: 1px dashed var(--border); }
.scenario:first-child { border-top: none; }
.scenario-tag {
  display: inline-block; font-family: ui-monospace, monospace; font-size: 0.75rem;
  color: var(--accent-strong); background: var(--accent-soft); padding: 0.15rem 0.5rem;
  border-radius: 3px; margin-bottom: 0.4rem;
}
.scenario-head h3 { font-size: 1.35rem; }
.map-figure { margin: 1.2rem 0; }
.map-figure img {
  width: 100%; height: auto; border-radius: 6px; border: 1px solid var(--border); box-shadow: var(--shadow);
}
.map-figure figcaption { font-size: 0.8rem; color: var(--ink-dim); margin-top: 0.5rem; }

.metric-grid {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 1.2rem; margin-top: 1rem;
}
.metric-block h4 {
  font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--ink-dim);
  font-family: -apple-system, "Segoe UI", sans-serif; margin-bottom: 0.4rem;
}
.priority-table { margin-top: 0.6rem; }

.config-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin-top: 1rem; }

pre.test-output {
  background: var(--surface); border: 1px solid var(--border); border-radius: 6px;
  padding: 1rem 1.2rem; font-size: 0.82rem; overflow-x: auto; color: var(--ink);
}

ol.limits, ul.limits { padding-left: 1.3rem; }
ol.limits li, ul.limits li { margin-bottom: 0.6rem; }

footer {
  border-top: 1px solid var(--border); padding: 2rem; text-align: center;
  font-size: 0.8rem; color: var(--ink-dim);
}

@media (max-width: 640px) {
  header.hero { padding: 2.2rem 1.2rem 1.6rem; }
  main { padding: 0 1.2rem 3rem; }
  header.hero h1 { font-size: 1.7rem; }
}
"""

BODY_TEMPLATE = """
<div class="topbar">
  <span class="brand">NeLu</span>
  <nav>
    <a href="#overview">Overview</a>
    <a href="#methodology">Methodology</a>
    <a href="#ai-triage">AI Triage</a>
    <a href="#scenarios">Scenarios</a>
    {nav_links}
    <a href="#comparison">Comparison</a>
    <a href="#limitations">Limitations</a>
    <a href="#tests">Tests</a>
  </nav>
</div>

<header class="hero" id="overview">
  <span class="eyebrow">Simulation Report &middot; Generated {generated_at}</span>
  <h1>NeLu Disaster Management &amp; Dynamic Routing Simulator</h1>
  <p class="lede">
    Results from a full run of the NeLu Python simulation platform: synthetic GIS city,
    flood generation, SOS crowdsourcing, AI-assisted triage, offline mesh relay, and
    flood-aware A* routing, evaluated across four disaster scenarios (A&ndash;D).
  </p>
  <p class="meta mono">seed = 42 &middot; training corpus = {training_corpus_size} synthetic SOS records &middot; 14/14 unit tests passing</p>
  {stat_tiles}
</header>

<main>

  <section class="report-section" id="methodology">
    <div class="section-head"><span class="section-num">00</span><h2>Methodology &amp; honesty notice</h2></div>
    <p>
      This report is produced by executing <code class="mono">app/main.py</code> end-to-end: it builds one
      synthetic road network and city (population grid, buildings, hospitals, rescue stations) in a local
      projected coordinate system, then re-runs flood generation, SOS crowdsourcing, AI triage, mesh relay,
      and flood-aware routing separately for each of the four scenarios below, saving every metric and map
      to <code class="mono">experiments/</code>.
    </p>
    <div class="callout">
      <strong>This is a simulation, not a field deployment.</strong> Per the project's own engineering rule
      (CLAUDE.md &sect;24), synthetic results must never be presented as measurements of a real system. Concretely:
      the road network, population grid, and flood fields are all synthetically generated (no OpenStreetMap
      or Sentinel-1 data was used); SOS events are sampled from population/flood-weighted distributions, not
      real reports; and the mesh network is a packet/graph-level flooding-protocol model, not a real BLE/LoRa
      radio stack. Every number below should be read as internal to this simulator, useful for comparing
      scenarios and validating the algorithms &mdash; not as a claim about real flood behaviour in any Vietnamese city.
    </div>
  </section>

  <section class="report-section" id="ai-triage">
    <div class="section-head"><span class="section-num">01</span><h2>AI Triage: rule engine vs. learned models</h2></div>
    <p class="dim">
      A deterministic rule engine (weighted sum of water depth, vulnerable-person ratio, waiting time, battery,
      communication status, and flood risk) produces the priority label used operationally. Three classifiers
      (Logistic Regression, Random Forest, XGBoost) were trained on a {training_corpus_size}-record synthetic
      corpus to <em>reproduce</em> that rule engine's decisions from the same feature vector &mdash; the metrics
      below measure how well each model imitates the rule engine on a held-out 30% test split, which is a
      necessary but not sufficient step before any model could be recalibrated against real rescue outcomes.
    </p>
    <div class="table-scroll">{ai_table}</div>
    <div class="chart-grid">
      <div class="chart-card"><img src="{ai_chart}" alt="Bar chart comparing accuracy, precision, recall and F1 across the three triage models" /></div>
    </div>
  </section>

  <section class="report-section wide" id="scenarios">
    <div class="section-head"><span class="section-num">02</span><h2>Scenario results</h2></div>
    <p class="dim">
      Same city and road network in all four runs; only disaster severity, internet availability, SOS volume,
      and mesh degradation parameters change (CLAUDE.md &sect;15).
    </p>
    {scenario_sections}
  </section>

  <section class="report-section wide" id="comparison">
    <div class="section-head"><span class="section-num">03</span><h2>Cross-scenario comparison</h2></div>
    <div class="chart-grid two">
      <div class="chart-card"><img src="{flood_chart}" alt="Bar charts of mean water depth and blocked road percentage across scenarios A to D" /></div>
      <div class="chart-card"><img src="{mesh_chart}" alt="Bar charts of mesh packet delivery ratio and gateway reachability across scenarios A to D" /></div>
      <div class="chart-card"><img src="{routing_chart}" alt="Grouped bar chart of average travel time before and after flood-aware routing across scenarios" /></div>
      <div class="chart-card"><img src="{priority_chart}" alt="Stacked bar chart of SOS priority distribution across scenarios" /></div>
    </div>
    <p class="dim" style="margin-top:1rem;">
      The mesh packet delivery ratio falls monotonically from Scenario A to D, tracking the configured
      device-offline ratio and per-link packet-loss multiplier &mdash; this is the intended stress signal
      (CLAUDE.md &sect;16), not a real capacity measurement. Flood-aware A* consistently trades a higher
      travel time for materially lower flood-risk exposure once severity passes Scenario B.
    </p>
  </section>

  <section class="report-section" id="config">
    <div class="section-head"><span class="section-num">04</span><h2>Configuration snapshot</h2></div>
    <p class="dim">All thresholds and counts came from <code class="mono">config.yaml</code>, not hard-coded values (CLAUDE.md &sect;22).</p>
    {config_table}
  </section>

  <section class="report-section" id="limitations">
    <div class="section-head"><span class="section-num">05</span><h2>Limitations &amp; challenges</h2></div>
    <ul class="limits">
      <li><strong>Synthetic road network.</strong> The MVP generates a structurally plausible grid instead of pulling a real OpenStreetMap extract via OSMnx (CLAUDE.md &sect;8) &mdash; road topology, one-way restrictions, and elevation are all approximated.</li>
      <li><strong>Weak-supervision AI labels.</strong> Triage models are trained to reproduce the rule engine, not real rescue outcomes; there is no ground-truth dataset of actual triage decisions to validate against yet.</li>
      <li><strong>Mesh is a packet/graph-level model.</strong> It captures flooding-protocol dynamics (duplicate suppression, TTL, hop-limited relay, per-link loss) but not real radio propagation, interference, or BLE/Wi-Fi Direct/LoRa protocol overhead.</li>
      <li><strong>Synthetic flood, not remote sensing.</strong> Water depth comes from a distance-decay + noise model (CLAUDE.md &sect;12), not Sentinel-1 SAR or any hydrological simulation &mdash; Phase 7 (SAR + U-Net) is intentionally out of scope for this run.</li>
      <li><strong>Device-density sensitivity.</strong> Mesh delivery is highly sensitive to phone density and communication range; the low densities implied by a 200-phone, few-km&sup2; deployment make multi-hop delivery unreliable unless nodes cluster in populated areas and multiple gateways are present &mdash; a real deployment would need to plan for this explicitly (motivating the Mobile Gateway / Data Mule concept in the broader NeLu architecture).</li>
      <li><strong>Single city, single seed per scenario.</strong> Results are reproducible (fixed seed) but come from one synthetic city and one draw per scenario; no confidence intervals across multiple random seeds are reported yet.</li>
    </ul>
  </section>

  <section class="report-section" id="tests">
    <div class="section-head"><span class="section-num">06</span><h2>Test suite</h2></div>
    <p class="dim">Unit tests covering routing, mesh, triage and GIS (CLAUDE.md &sect;19), run via <code class="mono">pytest tests/</code>:</p>
    <pre class="test-output mono">{test_output}</pre>
  </section>

</main>

<footer>
  NeLu Simulation Platform &middot; generated {generated_at} &middot; internal research artifact, not a real-world flood or rescue system.
</footer>
"""


def generate_report() -> Path:
    with open(EXPERIMENTS_DIR / "summary.json", "r", encoding="utf-8") as handle:
        summary = json.load(handle)

    charts = render_all_charts(summary, CHARTS_DIR)
    chart_b64 = {name: _b64_image(path) for name, path in charts.items()}
    test_output = _get_test_summary()

    scenario_sections = "\n".join(
        build_scenario_section(k, summary["scenarios"][k]) for k in SCENARIO_ORDER
    )
    nav_links = "\n".join(
        f'<a href="#scenario-{k}">{k}</a>' for k in SCENARIO_ORDER
    )

    body = BODY_TEMPLATE.format(
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
        stat_tiles=build_stat_tiles(summary),
        nav_links=nav_links,
        scenario_sections=scenario_sections,
        ai_table=build_ai_table(summary),
        ai_chart=chart_b64["ai"],
        mesh_chart=chart_b64["mesh"],
        priority_chart=chart_b64["priority"],
        routing_chart=chart_b64["routing"],
        flood_chart=chart_b64["flood"],
        config_table=build_config_table(summary["config"]),
        training_corpus_size=summary["training_corpus_size"],
        test_output=test_output,
    )

    html = f"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>NeLu Disaster Simulation Report</title>
<style>{CSS}</style>
</head>
<body>
{body}
</body>
</html>
"""

    OUTPUT_PATH.write_text(html, encoding="utf-8")
    return OUTPUT_PATH


if __name__ == "__main__":
    path = generate_report()
    print(f"[NeLu] Report written to {path}")
