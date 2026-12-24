"""C4: sequence charts build from fixture output in the nexcraftviz harness."""
from __future__ import annotations

import json
import math
from pathlib import Path

from nexcraftviz.spec.validate import validate

_OUTPUT = Path(__file__).resolve().parent / "fixtures" / "sequence_chart_output.json"


def _heatmap(rows: list[dict]) -> dict:
    return {
        "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
        "mark": "rect",
        "data": {"values": rows},
        "encoding": {
            "x": {"field": "step", "type": "ordinal"},
            "y": {"field": "event", "type": "nominal"},
            "color": {"field": "share", "type": "quantitative"},
        },
    }


def _bars(clusters: list[dict]) -> dict:
    return {
        "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
        "mark": "bar",
        "data": {"values": clusters},
        "encoding": {
            "x": {"field": "cluster_id", "type": "nominal"},
            "y": {"field": "size", "type": "quantitative"},
        },
    }


def _network(nodes: list[dict], edges: list[dict]) -> dict:
    n = max(len(nodes), 1)
    pos = {}
    for i, node in enumerate(nodes):
        angle = 2 * math.pi * i / n
        pos[str(node.get("id"))] = (math.cos(angle), math.sin(angle))
    node_rows = []
    for node in nodes:
        nid = str(node.get("id"))
        x, y = pos.get(nid, (0.0, 0.0))
        node_rows.append({"id": nid, "count": node.get("count", 1), "x": x, "y": y})
    edge_rows = []
    for edge in edges:
        src, tgt = str(edge.get("source")), str(edge.get("target"))
        x, y = pos.get(src, (0.0, 0.0))
        x2, y2 = pos.get(tgt, (0.0, 0.0))
        edge_rows.append({
            "source": src, "target": tgt, "count": edge.get("count", 1),
            "x": x, "y": y, "x2": x2, "y2": y2,
        })
    return {
        "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
        "layer": [
            {
                "mark": "rule",
                "data": {"values": edge_rows},
                "encoding": {
                    "x": {"field": "x", "type": "quantitative"},
                    "y": {"field": "y", "type": "quantitative"},
                    "x2": {"field": "x2"},
                    "y2": {"field": "y2"},
                },
            },
            {
                "mark": "circle",
                "data": {"values": node_rows},
                "encoding": {
                    "x": {"field": "x", "type": "quantitative"},
                    "y": {"field": "y", "type": "quantitative"},
                    "size": {"field": "count", "type": "quantitative"},
                },
            },
        ],
    }


def test_sequence_charts_build_from_fixture_output():
    payload = json.loads(_OUTPUT.read_text(encoding="utf-8"))
    assert set(payload) == {"sow_approvals", "invoice_lifecycle", "agent_run_steps"}
    for name, result in payload.items():
        heat = result["step_matrix"]
        clusters = result["clusters"]
        graph = result["process_map"]
        transitions = result["transitions"]
        transition_nodes = []
        seen = set()
        transition_edges = []
        for row in transitions:
            src, tgt = row.get("from_event"), row.get("to_event")
            for nid in (src, tgt):
                if nid not in seen:
                    seen.add(nid)
                    transition_nodes.append({"id": nid, "count": 1})
            transition_edges.append({"source": src, "target": tgt, "count": row.get("n") or 1})
        specs = [
            _heatmap(heat),
            _bars(clusters),
            _network(graph.get("nodes") or [], graph.get("edges") or []),
            _network(transition_nodes, transition_edges),
        ]
        for spec in specs:
            _parsed, report = validate(spec, max_tier=2)
            assert report.ok, (name, report.errors)
            if "layer" in spec:
                assert spec["layer"][0]["data"]["values"]
                assert spec["layer"][1]["data"]["values"]
            else:
                assert spec["data"]["values"]
