import csv
import json
from types import SimpleNamespace

import pytest

from research.analysis import run_h3_semantic_polish_control as h3
from research.analysis.paired_review import paired, holm, agreement, read_ratings, DIMS
from research.thesis_agent import protocol
from research.thesis_agent.retention import anchor_change, evidence_tier, compare_evidence


def trajectory():
    return dict(model="m", sample_id="s", valid=True, rounds=[
        dict(round=1, valid=False, llm={"http_attempts": 2}),
        dict(round=2, valid=True, source="model", llm={"http_attempts": 1})])


def test_first_valid_accounting():
    r = trajectory()
    assert protocol.first_valid_usage(r) == ("model", 2, 3)
    r["llm_http_attempts_total"] = 4
    with pytest.raises(ValueError):
        protocol.first_valid_usage(r)
    del r["rounds"][0]["llm"]
    assert protocol.first_valid_usage(r)[2] == 4
    del r["llm_http_attempts_total"]
    assert protocol.first_valid_usage(r)[2] is None
    r["rounds"].append(dict(round=3, valid=True, source="other"))
    r["llm_http_attempts_total"] = 4
    assert protocol.first_valid_usage(r) == ("model", 2, None)


def test_h3_intake(monkeypatch, tmp_path):
    monkeypatch.setattr("research.analysis.check_baseline_inputs.check", lambda: {"ready": True})
    monkeypatch.setattr(h3, "DEV_DIAG_PATH", tmp_path / "dev")
    monkeypatch.setattr(h3, "M6_AUDIT_PATH", tmp_path / "audit")
    monkeypatch.setattr(h3, "BASELINE_DIR", tmp_path)
    (tmp_path / "dev").write_text('{"sample_id":"s"}')
    (tmp_path / "audit").write_text(json.dumps(dict(per_output=[
        dict(model="m", sample_id="s", valid_round=2, triggered=True)])))
    (tmp_path / "m").mkdir()
    for attempts, reason in [(2, None), (3, "budget_exhausted"), (None, "unknown_http_attempts")]:
        rec = trajectory()
        rec["rounds"][0]["llm"]["http_attempts"] = attempts
        (tmp_path / "m/vanilla_gcr.jsonl").write_text(json.dumps(rec))
        exclusions = []
        rows = h3._load_h3_cohort(exclusions)
        if reason:
            assert rows == [] and exclusions[0]["reason"] == reason
        else:
            assert rows[0]["remaining_budget"] == 1 and rows[0]["requests_used"] == 3


def test_fingerprint(monkeypatch, tmp_path):
    monkeypatch.setattr(protocol, "runtime_signature", lambda: {"pilot": "x"})
    monkeypatch.setenv("SYSML_MODEL_SNAPSHOTS", '{"m":"v1"}')
    def check(data="prompt", temp=0):
        protocol.assert_protocol(tmp_path, data=data, models=["m"], settings={"temperature": temp})
    check()
    (tmp_path/"rows.jsonl").write_text("{}")
    check()
    for kw in (dict(data="edit"), dict(temp=1)):
        with pytest.raises(ValueError):
            check(**kw)
    monkeypatch.setenv("SYSML_MODEL_SNAPSHOTS", '{"m":"v2"}')
    with pytest.raises(ValueError):
        check()
    (tmp_path/"CONTROL_PROTOCOL.json").unlink()
    with pytest.raises(ValueError):
        check()


def test_no_unknown_snapshot_resume(tmp_path, monkeypatch):
    monkeypatch.delenv("SYSML_MODEL_SNAPSHOTS", raising=False)
    monkeypatch.setattr(protocol, "runtime_signature", lambda: {})
    kwargs = dict(models=["a"], data=[], settings={})
    protocol.assert_protocol(tmp_path, **kwargs)
    (tmp_path / "log.jsonl").touch()
    with pytest.raises(ValueError, match="snapshot"):
        protocol.assert_protocol(tmp_path, **kwargs)


def test_statistics():
    rows = [(i, "m", False, True) for i in range(6)]
    assert paired(rows, 100)["p_exact"] == 1/32
    combined = paired(rows + [(0, "n", True, False)], 100)
    assert combined["delta"] == 5/6 and "p_exact" not in combined
    assert holm({"a": .01, "b": .04, "c": .041}) == {"a": .03, "b": .08, "c": .08}
    with pytest.raises(ValueError):
        paired(rows*2)


def test_reviewer_validation(tmp_path):
    path = tmp_path/"r.csv"
    with path.open("w") as f:
        writer = csv.writer(f)
        writer.writerow(["id", *DIMS, "evidence", "uncertainty"])
        for i in ("A", "B"):
            writer.writerow([i, i, "equal", "NA", "unknown", "requirement | line", "ambiguous"])
    a, b = read_ratings(path), read_ratings(path)
    b["A"]["elements"] = "B"
    report = agreement(a, b, ["A", "B"])
    assert report["elements"]["kappa"] == 0 and report["relations"]["kappa"] is None
    assert report["elements"]["disagreements"] == ["A"]
    with pytest.raises(ValueError):
        agreement(a, b, ["A"])
    path.write_text(path.read_text().replace("ambiguous", ""))
    with pytest.raises(ValueError):
        read_ratings(path)


def test_names_only_are_not_evidence_of_requirement_loss():
    def graph(owner):
        return SimpleNamespace(source="", valid=True, semantic_model={"entities": [
            dict(name="relay", kind="PartUsage", qualified_name=owner+"::relay", location={"line": 1})]})
    a, b = graph("A"), graph("B")
    text = "Provide a relay."
    assert "relay" in anchor_change(text, a, b)["changed"]
    assert not compare_evidence(text, a, b)["loss"]
    assert evidence_tier(text, {}) == "rule_only"
    assert evidence_tier(text, {"requirement_sentence": "other"}) == "unmatched_span"
    assert evidence_tier(text, {"requirement_sentence": text}) == "verbatim_span"
