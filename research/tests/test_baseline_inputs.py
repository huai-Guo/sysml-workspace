import hashlib
import json
import pytest

from research.analysis.check_baseline_inputs import check, DEV, DIR, METHODS


def test_intake(tmp_path):
    manifest = {}

    def save(name, rows):
        data = "".join(json.dumps(row) + "\n" for row in rows).encode()
        manifest[name.replace("/", "\\")] = hashlib.sha256(data).hexdigest()
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    ids = [str(i) for i in range(75)]
    save(DEV, [dict(sample_id=i) for i in ids])
    for m in range(7):
        for b in METHODS:
            save(f"{DIR}/vendor__m{m}/{b}.jsonl", [
                dict(sample_id=i, model=f"vendor/m{m}", baseline=b) for i in ids])
    meta = tmp_path / "research/results/rq1_open_coding/CAUSAL_TRIAGE_REPORT.json"
    meta.parent.mkdir(parents=True)
    meta.write_text(json.dumps({"input_sha256": manifest}))
    assert check(tmp_path)["ready"]
    key = f"{DIR}/vendor__m0/cot.jsonl"
    file = tmp_path / key
    raw = file.read_bytes()
    file.write_bytes(raw.replace(b"\n", b"\r\n"))
    assert check(tmp_path)["files"][key] == "newline_only"
    for change, expected in [
        (raw + b"\n", "mismatch"),
        (raw + raw, "invalid_rows_or_arm"),
        (raw.replace(b"cot", b"few_shot"), "invalid_rows_or_arm"),
        (raw.replace(b'"74"', b'"other"'), "wrong_cohort"),
    ]:
        file.write_bytes(change)
        result = check(tmp_path)
        assert not result["ready"] and result["files"][key] == expected
    file.unlink()
    assert check(tmp_path)["files"][key] == "missing"
    (tmp_path / DEV).write_bytes(b"")
    with pytest.raises(ValueError, match="Development"):
        check(tmp_path)
