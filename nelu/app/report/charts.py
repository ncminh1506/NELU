"""Cross-scenario comparison charts for the HTML report."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SCENARIO_ORDER = ["A", "B", "C", "D"]
SCENARIO_COLORS = {"A": "#16a34a", "B": "#eab308", "C": "#ea580c", "D": "#dc2626"}
PRIORITY_COLORS = {"CRITICAL": "#dc2626", "HIGH": "#ea580c", "MEDIUM": "#eab308", "LOW": "#16a34a"}


def _scenario_labels(summary: dict) -> list[str]:
    return [f"{k}\n{summary['scenarios'][k]['scenario']['name']}" for k in SCENARIO_ORDER]


def render_mesh_chart(summary: dict, output_path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), dpi=130)
    labels = _scenario_labels(summary)
    delivery = [summary["scenarios"][k]["mesh"]["delivery_rate"] * 100 for k in SCENARIO_ORDER]
    reach = [summary["scenarios"][k]["mesh"]["gateway_reachability"] * 100 for k in SCENARIO_ORDER]
    colors = [SCENARIO_COLORS[k] for k in SCENARIO_ORDER]

    axes[0].bar(labels, delivery, color=colors)
    axes[0].set_title("Mesh Packet Delivery Ratio (%)")
    axes[0].set_ylim(0, 100)
    for i, v in enumerate(delivery):
        axes[0].text(i, v + 1.5, f"{v:.0f}%", ha="center", fontsize=9)

    axes[1].bar(labels, reach, color=colors)
    axes[1].set_title("Avg. Gateway Reachability (%)")
    axes[1].set_ylim(0, 100)
    for i, v in enumerate(reach):
        axes[1].text(i, v + 1.5, f"{v:.0f}%", ha="center", fontsize=9)

    fig.tight_layout()
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)


def render_ai_chart(summary: dict, output_path: Path) -> None:
    models = list(summary["ai_metrics"].keys())
    metrics = ["accuracy", "precision", "recall", "f1"]
    x = np.arange(len(metrics))
    width = 0.25

    fig, ax = plt.subplots(figsize=(9, 4.5), dpi=130)
    palette = ["#2563eb", "#16a34a", "#ea580c"]
    for i, model in enumerate(models):
        values = [summary["ai_metrics"][model][m] for m in metrics]
        ax.bar(x + (i - 1) * width, values, width, label=model, color=palette[i % len(palette)])

    ax.set_xticks(x, [m.capitalize() for m in metrics])
    ax.set_ylim(0, 1.05)
    ax.set_title("Triage Model Comparison (vs. rule-engine labels, held-out test set)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)


def render_priority_chart(summary: dict, output_path: Path) -> None:
    classes = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    labels = _scenario_labels(summary)
    fig, ax = plt.subplots(figsize=(9, 4.5), dpi=130)
    bottom = np.zeros(len(SCENARIO_ORDER))
    for cls in classes:
        counts = np.array([
            summary["scenarios"][k]["sos"]["priority_counts"].get(cls, 0) for k in SCENARIO_ORDER
        ], dtype=float)
        ax.bar(labels, counts, bottom=bottom, label=cls, color=PRIORITY_COLORS[cls])
        bottom += counts
    ax.set_title("SOS Priority Distribution by Scenario")
    ax.set_ylabel("Number of SOS events")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)


def render_routing_chart(summary: dict, output_path: Path) -> None:
    labels = _scenario_labels(summary)
    before = [summary["scenarios"][k]["routing"]["avg_travel_time_before_s"] or 0 for k in SCENARIO_ORDER]
    after = [summary["scenarios"][k]["routing"]["avg_travel_time_after_s"] or 0 for k in SCENARIO_ORDER]
    x = np.arange(len(labels))
    width = 0.35

    fig, ax = plt.subplots(figsize=(9, 4.5), dpi=130)
    ax.bar(x - width / 2, before, width, label="Before flood (shortest path)", color="#94a3b8")
    ax.bar(x + width / 2, after, width, label="After flood (flood-aware A*)", color="#a855f7")
    ax.set_xticks(x, labels)
    ax.set_ylabel("Avg. travel time (s)")
    ax.set_title("Route Travel Time: Before vs. Flood-Aware Routing")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)


def render_flood_chart(summary: dict, output_path: Path) -> None:
    labels = _scenario_labels(summary)
    mean_depth = [summary["scenarios"][k]["flood"]["mean_depth_m"] for k in SCENARIO_ORDER]
    blocked_pct = [summary["scenarios"][k]["roads"]["blocked_fraction"] * 100 for k in SCENARIO_ORDER]
    colors = [SCENARIO_COLORS[k] for k in SCENARIO_ORDER]

    fig, axes = plt.subplots(1, 2, figsize=(10, 4), dpi=130)
    axes[0].bar(labels, mean_depth, color=colors)
    axes[0].set_title("Mean Water Depth (m)")
    axes[1].bar(labels, blocked_pct, color=colors)
    axes[1].set_title("Blocked Road Edges (%)")
    axes[1].set_ylim(0, 100)
    fig.tight_layout()
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)


def render_all_charts(summary: dict, output_dir: Path) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    charts = {
        "mesh": output_dir / "chart_mesh.png",
        "ai": output_dir / "chart_ai.png",
        "priority": output_dir / "chart_priority.png",
        "routing": output_dir / "chart_routing.png",
        "flood": output_dir / "chart_flood.png",
    }
    render_mesh_chart(summary, charts["mesh"])
    render_ai_chart(summary, charts["ai"])
    render_priority_chart(summary, charts["priority"])
    render_routing_chart(summary, charts["routing"])
    render_flood_chart(summary, charts["flood"])
    return charts
