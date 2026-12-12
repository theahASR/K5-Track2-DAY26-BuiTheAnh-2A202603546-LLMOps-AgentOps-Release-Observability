"""Additional student-authored release-policy tests for CP4."""

import json

import pytest

from lab.release import decide_and_record


class FakeRegistry:
    def __init__(self):
        self.labels = {"production": 1}
        self.versions = {1: {"version": 1, "digest": "sha256:aaaa"}}

    def register(self, bundle):
        for entry in self.versions.values():
            if entry["digest"] == bundle.digest:
                return entry
        version = max(self.versions) + 1
        self.versions[version] = {"version": version, "digest": bundle.digest}
        return self.versions[version]

    def set_label(self, version, label="production", reason=""):
        self.labels[label] = version
        return self.versions[version]

    def by_label(self, label="production"):
        return self.versions[self.labels[label]]


class FakeBundle:
    digest = "sha256:bbbb"
    data = {}
    path = None


def _run(tmp_path, policy, decision, override=None):
    registry = FakeRegistry()
    audit_path = tmp_path / "audit.jsonl"
    record = decide_and_record(
        release_id="rel-student-test",
        gate_result={"decision": decision},
        candidate=FakeBundle(),
        baseline_entry=registry.by_label(),
        registry=registry,
        audit_path=audit_path,
        policy=policy,
        dataset_version="ds-test",
        evidence={},
        actor="student-test",
        override=override,
    )
    return registry, record, audit_path


def test_inconclusive_pauses_without_moving_production(tmp_path, policy):
    registry, record, audit_path = _run(tmp_path, policy, "INCONCLUSIVE")

    assert record["action"] == "paused"
    assert record["production_version_after"] == 1
    assert registry.labels["production"] == 1
    line = audit_path.read_text(encoding="utf-8").strip()
    assert len(line.splitlines()) == 1
    assert json.loads(line)["release_id"] == "rel-student-test"


def test_invalid_override_does_not_promote_or_write_audit(tmp_path, policy):
    registry = FakeRegistry()
    audit_path = tmp_path / "audit.jsonl"

    with pytest.raises(ValueError):
        decide_and_record(
            release_id="rel-invalid-override",
            gate_result={"decision": "FAIL"},
            candidate=FakeBundle(),
            baseline_entry=registry.by_label(),
            registry=registry,
            audit_path=audit_path,
            policy=policy,
            dataset_version="ds-test",
            evidence={},
            actor="student-test",
            override={"name": "not-allowed", "reason": "emergency", "ticket": "INC-1"},
        )

    assert registry.labels["production"] == 1
    assert not audit_path.exists()
