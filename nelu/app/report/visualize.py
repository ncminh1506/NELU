"""Map rendering for experiment reports (spec section 18 -- color rules).

    RED    -> Critical / blocked
    ORANGE -> High risk
    YELLOW -> Medium risk
    GREEN  -> Safe
    BLUE   -> Water

Every map produced here must follow this palette consistently so scenarios
are visually comparable.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from app.gis.map_loader import GisWorld
from app.models.flood import FloodField
from app.models.sos import SOSEvent

COLOR_CRITICAL = "#dc2626"
COLOR_HIGH = "#ea580c"
COLOR_MEDIUM = "#eab308"
COLOR_SAFE = "#16a34a"
COLOR_WATER = "#2563eb"
COLOR_ROUTE_BEFORE = "#94a3b8"
COLOR_ROUTE_AFTER = "#a855f7"

_PRIORITY_COLOR = {
    "CRITICAL": COLOR_CRITICAL,
    "HIGH": COLOR_HIGH,
    "MEDIUM": COLOR_MEDIUM,
    "LOW": COLOR_SAFE,
}


def render_scenario_map(
    world: GisWorld,
    flood: FloodField,
    graph: nx.Graph,
    sos_events: list[SOSEvent],
    sos_xy: list[tuple[float, float]],
    scenario_name: str,
    output_path: Path,
    route_before_xy: list[tuple[float, float]] | None = None,
    route_after_xy: list[tuple[float, float]] | None = None,
) -> None:
    fig, ax = plt.subplots(figsize=(10, 7), dpi=130)

    ax.imshow(
        flood.depth,
        origin="lower",
        extent=[0, world.width, 0, world.height],
        cmap="Blues",
        vmin=0,
        vmax=max(float(flood.depth.max()), 0.5),
        alpha=0.55,
        zorder=0,
    )

    for u, v, data in graph.edges(data=True):
        ux, uy = graph.nodes[u]["x"], graph.nodes[u]["y"]
        vx, vy = graph.nodes[v]["x"], graph.nodes[v]["y"]
        if data.get("blocked"):
            color, lw, alpha = COLOR_CRITICAL, 1.4, 0.9
        elif data.get("flood_risk", 0) >= 0.5:
            color, lw, alpha = COLOR_HIGH, 1.1, 0.8
        elif data.get("flood_risk", 0) >= 0.2:
            color, lw, alpha = COLOR_MEDIUM, 0.9, 0.7
        else:
            color, lw, alpha = "#475569", 0.6, 0.5
        ax.plot([ux, vx], [uy, vy], color=color, linewidth=lw, alpha=alpha, zorder=1)

    if world.hospitals:
        hx, hy = zip(*world.hospitals)
        ax.scatter(hx, hy, marker="P", s=90, c="white", edgecolors="black", linewidths=1.2, zorder=4, label="Hospital")
    if world.rescue_stations:
        rx, ry = zip(*world.rescue_stations)
        ax.scatter(rx, ry, marker="s", s=70, c=COLOR_SAFE, edgecolors="black", linewidths=0.8, zorder=4, label="Rescue Station")

    for sos, (x, y) in zip(sos_events, sos_xy):
        color = _PRIORITY_COLOR.get(sos.priority_class or "LOW", COLOR_SAFE)
        ax.scatter(x, y, c=color, s=28, edgecolors="black", linewidths=0.4, zorder=5)

    if route_before_xy and len(route_before_xy) > 1:
        bx, by = zip(*route_before_xy)
        ax.plot(bx, by, color=COLOR_ROUTE_BEFORE, linewidth=2.4, linestyle="--", zorder=6)
    if route_after_xy and len(route_after_xy) > 1:
        ax_, ay_ = zip(*route_after_xy)
        ax.plot(ax_, ay_, color=COLOR_ROUTE_AFTER, linewidth=2.6, zorder=7)

    legend_elements = [
        Line2D([0], [0], color="#475569", lw=2, label="Road (safe)"),
        Line2D([0], [0], color=COLOR_MEDIUM, lw=2, label="Road (medium risk)"),
        Line2D([0], [0], color=COLOR_HIGH, lw=2, label="Road (high risk)"),
        Line2D([0], [0], color=COLOR_CRITICAL, lw=2, label="Road (blocked)"),
        Patch(facecolor=COLOR_WATER, alpha=0.55, label="Flood water"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=COLOR_CRITICAL, markeredgecolor="black", markersize=8, label="SOS: CRITICAL"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=COLOR_HIGH, markeredgecolor="black", markersize=8, label="SOS: HIGH"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=COLOR_MEDIUM, markeredgecolor="black", markersize=8, label="SOS: MEDIUM"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=COLOR_SAFE, markeredgecolor="black", markersize=8, label="SOS: LOW"),
        Line2D([0], [0], color=COLOR_ROUTE_BEFORE, lw=2, linestyle="--", label="Route (before flood)"),
        Line2D([0], [0], color=COLOR_ROUTE_AFTER, lw=2, label="Route (flood-aware A*)"),
    ]
    ax.legend(handles=legend_elements, loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=8, frameon=False)

    ax.set_title(f"NeLu Simulation -- Scenario: {scenario_name}", fontsize=13, weight="bold")
    ax.set_xlabel("Easting (m, local projection)")
    ax.set_ylabel("Northing (m, local projection)")
    ax.set_xlim(0, world.width)
    ax.set_ylim(0, world.height)
    ax.set_aspect("equal")
    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)
