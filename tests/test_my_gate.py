"""Additional student-authored edge-case tests for CP3."""

import copy

from lab.gate import QUALITY_CHECKS, decide


def _metrics():
    return {
        "n": 20,
        "judge_coverage": 1.0,
        "json_valid_rate": 1.0,
        "score": 0.8,
        "tool_error_rate": 0.0,
        "p95_latency_ms": 1000.0,
        "cost_per_item_usd": 0.0001,
    }


def test_missing_evidence_takes_precedence_over_quality_failure(policy):
    baseline = _metrics()
    candidate = _metrics()
    candidate["score"] = 0.0
    candidate["json_valid_rate"] = 0.0
    candidate["p95_latency_ms"] = None

    result = decide(baseline, candidate, policy)

    assert result["decision"] == "INCONCLUSIVE"
    assert result["checks"] == []
    assert any("p95_latency_ms" in reason for reason in result["reasons"])


def test_bad_baseline_denominator_is_inconclusive(policy):
    baseline = _metrics()
    baseline["cost_per_item_usd"] = 0

    result = decide(baseline, _metrics(), policy)

    assert result["decision"] == "INCONCLUSIVE"
    assert result["checks"] == []
    assert any("cost_per_item_usd" in reason for reason in result["reasons"])


def test_all_five_quality_checks_are_evaluated(policy):
    baseline = _metrics()
    candidate = copy.deepcopy(baseline)
    candidate.update(
        json_valid_rate=0.5,
        tool_error_rate=0.5,
        score=0.5,
        p95_latency_ms=2000,
        cost_per_item_usd=0.0003,
    )

    result = decide(baseline, candidate, policy)

    assert result["decision"] == "FAIL"
    assert [entry["name"] for entry in result["checks"]] == list(QUALITY_CHECKS)
    assert all(not entry["ok"] for entry in result["checks"])
    assert len(result["reasons"]) == 5
