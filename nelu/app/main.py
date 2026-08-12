"""NeLu simulation entry point.

Orchestrates the full pipeline described in CLAUDE.md section 2:

    Disaster Scenario -> Flood -> SOS Generation -> Offline Mesh
    -> GIS/Spatial Analysis -> AI Emergency Triage -> Flood Impact
    -> Dynamic Road Cost -> A*/Dijkstra Routing -> Rescue Decision

for each of the four scenarios (spec section 15), and writes reproducible
artifacts (metrics.json, map.png) under ``experiments/`` for the HTML
report generator (``app/report/generate.py``) to consume.
"""

from __future__ import annotations

import json
import random
import time
from collections import Counter
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

from app.ai.evaluate import evaluate_all
from app.ai.features import build_feature_vector
from app.ai.train import train_and_compare
from app.ai.triage import index_to_label, rule_based_priority
from app.config.settings import NeluConfig, load_config
from app.flood.simulator import generate_synthetic_flood
from app.gis.flood_analysis import apply_flood_to_network
from app.gis.map_loader import GisWorld, build_world, latlon_to_local
from app.gis.spatial_analysis import nearest_graph_node, nearest_point, sample_weighted_location
from app.mesh.network import MeshNetwork
from app.mesh.simulation import run_mesh_simulation
from app.models.node import MeshNode
from app.report.visualize import render_scenario_map
from app.routing.dynamic_cost import apply_dynamic_costs
from app.routing.graph import node_position
from app.simulation.generator import generate_sos_events
from app.simulation.metrics import run_routing_case, save_experiment
from app.simulation.scenario import SCENARIOS, Scenario

PROJECT_ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS_DIR = PROJECT_ROOT / "experiments"

TRAINING_SCENARIOS = [
    Scenario("T1", "train-dry", "synthetic training pool", 0.0, True, 150, 0.05, 1.0),
    Scenario("T2", "train-mild", "synthetic training pool", 0.5, True, 150, 0.10, 1.2),
    Scenario("T3", "train-severe", "synthetic training pool", 1.2, False, 150, 0.30, 2.0),
    Scenario("T4", "train-extreme", "synthetic training pool", 1.8, False, 150, 0.50, 2.5),
]


def build_ai_training_corpus(world: GisWorld, config: NeluConfig, rng: np.random.Generator) -> list:
    pool = []
    for sc in TRAINING_SCENARIOS:
        flood = generate_synthetic_flood(world.width, world.height, rng, severity=sc.flood_severity)
        pool.extend(generate_sos_events(sc, world, flood, config.routing.flood_block_threshold, rng))
    return pool


def place_mesh_nodes(world: GisWorld, num_phones: int, rng: np.random.Generator) -> list[MeshNode]:
    """Phones cluster where people live, not spread uniformly over the
    whole area -- otherwise a realistic device count is far too sparse for
    multi-hop mesh forwarding to ever succeed (population density varies
    by >10x across the map)."""
    nodes = []
    for i in range(num_phones):
        x, y = sample_weighted_location(world.population_grid, world.cell_size, world.width, world.height, rng)
        nodes.append(MeshNode(id=i, x=x, y=y, battery=float(rng.uniform(40, 100))))
    return nodes


def run_scenario(
    key: str,
    world: GisWorld,
    base_graph,
    config: NeluConfig,
    rng: np.random.Generator,
    ai_models: dict,
    primary_model_name: str,
) -> dict:
    scenario = SCENARIOS[key]

    # 1) Flood
    flood = generate_synthetic_flood(world.width, world.height, rng, severity=scenario.flood_severity)

    # 2) Dynamic road cost
    graph = base_graph.copy()
    apply_flood_to_network(graph, flood, config.routing.flood_block_threshold)
    apply_dynamic_costs(graph, config.flood, config.routing.flood_block_threshold)
    blocked_edge_count = sum(1 for _, _, d in graph.edges(data=True) if d.get("blocked"))

    # 3) SOS generation
    sos_events = generate_sos_events(
        scenario, world, flood, config.routing.flood_block_threshold, rng
    )
    sos_xy = [latlon_to_local(e.latitude, e.longitude) for e in sos_events]

    # 4) AI emergency triage (rule engine is the live decision-support
    #    output; the trained ML model is only compared for agreement).
    ml_model = ai_models[primary_model_name].model
    agreements = 0
    for sos in sos_events:
        rb = rule_based_priority(sos)
        sos.priority_score = rb.score
        sos.priority_class = rb.priority_class
        feature_vec = build_feature_vector(sos).reshape(1, -1)
        ml_label = index_to_label(int(ml_model.predict(feature_vec)[0]))
        agreements += int(ml_label == rb.priority_class)
    ml_agreement_rate = agreements / len(sos_events) if sos_events else float("nan")
    priority_counts = dict(Counter(e.priority_class for e in sos_events))

    # 5) Offline mesh communication
    num_phones = config.simulation.num_nodes
    mesh_nodes = place_mesh_nodes(world, num_phones, rng)
    offline_count = int(round(scenario.mesh_offline_node_ratio * num_phones))
    offline_ids = rng.choice(num_phones, size=offline_count, replace=False)
    for nid in offline_ids:
        mesh_nodes[nid].online = False

    # Every rescue station doubles as a fixed NB-IoT gateway / mesh relay
    # point (a real deployment would not rely on a single uplink site).
    for gw_offset, gateway_xy in enumerate(world.rescue_stations):
        mesh_nodes.append(MeshNode(
            id=num_phones + gw_offset, x=gateway_xy[0], y=gateway_xy[1], gateway=True, battery=100.0,
        ))

    mesh_only_events = [e for e in sos_events if e.communication_status == "mesh_only"]
    source_ids: set[int] = set()
    for e in mesh_only_events:
        x, y = latlon_to_local(e.latitude, e.longitude)
        best_id, best_dist = None, float("inf")
        for n in mesh_nodes[:num_phones]:
            if not n.online:
                continue
            d = (n.x - x) ** 2 + (n.y - y) ** 2
            if d < best_dist:
                best_id, best_dist = n.id, d
        if best_id is not None:
            source_ids.add(best_id)

    scaled_packet_loss = float(min(0.95, config.mesh.packet_loss * scenario.mesh_packet_loss_multiplier))
    mesh_config = replace(config.mesh, packet_loss=scaled_packet_loss)
    network = MeshNetwork(
        nodes=mesh_nodes, communication_range=config.mesh.communication_range,
        width=world.width, height=world.height, rng=rng,
    )
    _, mesh_metrics = run_mesh_simulation(network, source_nodes=list(source_ids), config=mesh_config, rng=rng)

    # 6) Dynamic flood-aware routing: before vs after, for a sample of SOS
    sample_size = min(10, len(sos_events))
    sample_idx = rng.choice(len(sos_events), size=sample_size, replace=False) if sample_size else []
    sample_events = [sos_events[i] for i in sample_idx]
    routing_cases = []
    for sos in sample_events:
        x, y = latlon_to_local(sos.latitude, sos.longitude)
        origin_node = nearest_graph_node(base_graph, (x, y))
        idx, _ = nearest_point((x, y), world.rescue_stations)
        target_node = nearest_graph_node(base_graph, world.rescue_stations[idx])
        before = run_routing_case(base_graph, origin_node, target_node, config.routing.algorithm)
        after = run_routing_case(graph, origin_node, target_node, config.routing.algorithm)
        routing_cases.append({"origin": origin_node, "target": target_node, "before": before, "after": after})

    valid_before = [c["before"] for c in routing_cases if c["before"].route_found]
    valid_after = [c["after"] for c in routing_cases if c["after"].route_found]
    routing_summary = {
        "cases_evaluated": len(routing_cases),
        "avg_length_before_m": float(np.mean([c.route_length_m for c in valid_before])) if valid_before else None,
        "avg_length_after_m": float(np.mean([c.route_length_m for c in valid_after])) if valid_after else None,
        "avg_travel_time_before_s": float(np.mean([c.travel_time_s for c in valid_before])) if valid_before else None,
        "avg_travel_time_after_s": float(np.mean([c.travel_time_s for c in valid_after])) if valid_after else None,
        "avg_flood_risk_after": float(np.mean([c.flood_risk for c in valid_after])) if valid_after else None,
        "routes_lost_to_flood": sum(1 for c in routing_cases if c["before"].route_found and not c["after"].route_found),
        "avg_routing_time_ms": float(np.mean([c["after"].routing_time_ms for c in routing_cases])) if routing_cases else None,
    }

    # Representative before/after route for the map: largest detour ratio.
    route_before_xy, route_after_xy = None, None
    best_ratio, best_case = 1.0, None
    for c in routing_cases:
        if c["before"].route_found and c["after"].route_found and c["before"].route_length_m:
            ratio = c["after"].route_length_m / c["before"].route_length_m
            if ratio > best_ratio:
                best_ratio, best_case = ratio, c
    if best_case is not None:
        before_nodes = _path_nodes(base_graph, best_case["origin"], best_case["target"], config.routing.algorithm)
        after_nodes = _path_nodes(graph, best_case["origin"], best_case["target"], config.routing.algorithm)
        route_before_xy = [node_position(base_graph, n) for n in before_nodes] or None
        route_after_xy = [node_position(graph, n) for n in after_nodes] or None

    # Story example: trace one real, concrete SOS event end-to-end (the
    # highest-priority one in this scenario) for the plain-language report.
    story_example = None
    if sos_events:
        # Prefer a mesh-relayed case so the walkthrough can show every step
        # of the pipeline actually firing (SOS -> mesh -> triage -> routing).
        mesh_candidates = [e for e in sos_events if e.communication_status == "mesh_only"]
        pool = mesh_candidates or sos_events
        top_sos = max(pool, key=lambda e: e.priority_score or 0.0)
        x, y = latlon_to_local(top_sos.latitude, top_sos.longitude)
        origin_node = nearest_graph_node(base_graph, (x, y))
        idx, dist_m = nearest_point((x, y), world.rescue_stations)
        target_node = nearest_graph_node(base_graph, world.rescue_stations[idx])
        story_before = run_routing_case(base_graph, origin_node, target_node, config.routing.algorithm)
        story_after = run_routing_case(graph, origin_node, target_node, config.routing.algorithm)
        story_example = {
            "id": top_sos.id,
            "people_count": top_sos.people_count,
            "children": top_sos.children,
            "elderly": top_sos.elderly,
            "water_depth_m": top_sos.water_depth,
            "waiting_time_h": top_sos.waiting_time,
            "battery_pct": top_sos.battery,
            "communication_status": top_sos.communication_status,
            "priority_class": top_sos.priority_class,
            "priority_score": top_sos.priority_score,
            "distance_to_rescue_m": dist_m,
            "route_before": {
                "found": story_before.route_found,
                "length_m": story_before.route_length_m,
                "travel_time_s": story_before.travel_time_s,
            },
            "route_after": {
                "found": story_after.route_found,
                "length_m": story_after.route_length_m,
                "travel_time_s": story_after.travel_time_s,
                "flood_risk": story_after.flood_risk,
                "blocked_edges": story_after.blocked_edges,
            },
        }

    # Map
    map_path = EXPERIMENTS_DIR / f"exp_{key}" / "map.png"
    render_scenario_map(
        world, flood, graph, sos_events, sos_xy, scenario.name, map_path,
        route_before_xy=route_before_xy, route_after_xy=route_after_xy,
    )

    payload = {
        "scenario": asdict(scenario),
        "flood": {
            "max_depth_m": float(flood.depth.max()),
            "mean_depth_m": float(flood.depth.mean()),
            "flooded_cell_fraction": float((flood.depth >= 0.05).mean()),
        },
        "roads": {
            "total_edges": graph.number_of_edges(),
            "blocked_edges": blocked_edge_count,
            "blocked_fraction": blocked_edge_count / graph.number_of_edges() if graph.number_of_edges() else 0.0,
        },
        "sos": {
            "count": len(sos_events),
            "priority_counts": priority_counts,
            "ml_rule_agreement_rate": ml_agreement_rate,
            "avg_water_depth_m": float(np.mean([e.water_depth for e in sos_events])) if sos_events else None,
            "avg_waiting_time_h": float(np.mean([e.waiting_time for e in sos_events])) if sos_events else None,
        },
        "mesh": asdict(mesh_metrics) | {
            "num_phones": num_phones, "num_sources": len(source_ids),
            "scaled_packet_loss": scaled_packet_loss, "num_gateways": len(world.rescue_stations),
        },
        "routing": routing_summary,
        "story_example": story_example,
        "artifacts": {"map_png": str(map_path.relative_to(PROJECT_ROOT))},
    }
    save_experiment(EXPERIMENTS_DIR / f"exp_{key}", payload)
    return payload


def _path_nodes(graph, source: int, target: int, algorithm: str) -> list[int]:
    from app.routing.astar import shortest_path_astar
    from app.routing.dijkstra import shortest_path_dijkstra

    solver = shortest_path_astar if algorithm == "astar" else shortest_path_dijkstra
    result = solver(graph, source, target)
    return result.path if result else []


def main() -> dict:
    config = load_config()
    random.seed(config.simulation.seed)
    rng_master = np.random.default_rng(config.simulation.seed)

    world = build_world(config.simulation.area_width_m, config.simulation.area_height_m, rng_master)
    base_graph = world.graph

    training_events = build_ai_training_corpus(world, config, rng_master)
    trained_models = train_and_compare(training_events, seed=config.simulation.seed)
    ai_metrics = evaluate_all(trained_models)

    scenario_payloads = {}
    for offset, key in enumerate(["A", "B", "C", "D"]):
        scenario_rng = np.random.default_rng(config.simulation.seed * 1000 + offset)
        start = time.perf_counter()
        payload = run_scenario(key, world, base_graph, config, scenario_rng, trained_models, config.triage.model)
        payload["wall_clock_s"] = time.perf_counter() - start
        scenario_payloads[key] = payload
        print(f"[NeLu] Scenario {key} ({SCENARIOS[key].name}) done in {payload['wall_clock_s']:.2f}s")

    summary = {
        "config": {
            "simulation": asdict(config.simulation),
            "mesh": asdict(config.mesh),
            "routing": asdict(config.routing),
            "flood": asdict(config.flood),
            "triage": asdict(config.triage),
        },
        "training_corpus_size": len(training_events),
        "ai_metrics": {name: asdict(m) for name, m in ai_metrics.items()},
        "scenarios": scenario_payloads,
    }
    EXPERIMENTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(EXPERIMENTS_DIR / "summary.json", "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2, default=str)

    print(f"[NeLu] Full experiment suite complete. Summary: {EXPERIMENTS_DIR / 'summary.json'}")
    return summary


if __name__ == "__main__":
    main()
