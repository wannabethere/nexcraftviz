"""Several measures over time are several lines, never the shade of one."""
from __future__ import annotations

from nexcraftviz.data.profile import profile_rows
from nexcraftviz.evaluate.gates import run_gates
from nexcraftviz.recommend.build import build_chart
from nexcraftviz.spec.model import Spec
from nexcraftviz.spec.validate import validate

ROWS = [
    {"month": f"2026-{m:02d}-01", "planned": 100.0 + m, "actual": 90.0 + 2 * m, "currency": "USD"}
    for m in range(1, 7)
]


def _gate(encoding: dict, mark: str = "line"):
    spec = Spec({"mark": mark, "encoding": encoding, "data": {"values": ROWS}})
    results = run_gates(spec, rows=ROWS, skip=("renders",))
    return next(g for g in results if g.gate == "data_honesty")


def _encoding(color: dict) -> dict:
    return {
        "x": {"field": "month", "type": "temporal"},
        "y": {"field": "planned", "type": "quantitative"},
        "color": color,
    }


def test_a_measure_as_the_shade_of_a_line_is_sent_back_with_what_to_do() -> None:
    result = _gate(_encoding({"field": "actual", "type": "quantitative"}))
    assert not result.passed
    assert "actual" in result.detail and "fold" in result.detail


def test_a_category_as_the_colour_of_a_line_is_fine() -> None:
    assert _gate(_encoding({"field": "currency", "type": "nominal"})).passed


def test_a_measure_may_still_shade_marks_that_stand_alone() -> None:
    assert _gate(_encoding({"field": "actual", "type": "quantitative"}), mark="point").passed


def test_two_measures_over_time_build_one_line_each() -> None:
    spec = build_chart(ROWS, chart_type="multi_line")
    raw = spec.raw
    assert set(raw["transform"][0]["fold"]) == {"planned", "actual"}
    assert raw["encoding"]["color"]["type"] == "nominal"
    _, report = validate(spec, data=ROWS)
    assert report.ok, report.summary()
    assert profile_rows(ROWS).time_axis is not None
