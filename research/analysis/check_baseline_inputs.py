"""Read-only intake check for 7 x 4 development logs. No candidate text is printed."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEV = "research/data/processed/split1_dev_diag.jsonl"
DIR = "research/results/phase2_split1_diag"
METHODS = {"zero_shot", "few_shot", "cot", "vanilla_gcr"}


def match_bytes(raw, expected):
    def matches(data):
        return hashlib.sha256(data).hexdigest() == expected

    if matches(raw):
        return "exact"
    lf = raw.replace(b"\r\n", b"\n")
    if matches(lf) or matches(lf.replace(b"\n", b"\r\n")):
        return "newline_only"
    return "mismatch"


def read_ids(raw, model_dir=None, method=None):
    ids = set()
    for line in raw.decode("utf-8-sig").split("\n"):
        if not line.strip():
            continue
        obj = json.loads(line)
        if not isinstance(obj, dict):
            raise ValueError("invalid_row")
        sid = obj.get("sample_id")
        if not isinstance(sid, str) or not sid or sid in ids:
            raise ValueError("missing_or_duplicate_id")
        if method and (obj.get("baseline") != method or
                       str(obj.get("model")).replace("/", "__").replace(":", "_") != model_dir):
            raise ValueError("wrong_arm")
        ids.add(sid)
    return ids


def check(root=ROOT):
    meta = root / "research/results/rq1_open_coding/CAUSAL_TRIAGE_REPORT.json"
    manifest = json.loads(meta.read_text(encoding="utf-8"))["input_sha256"]
    expected = {k.replace("\\", "/"): v for k, v in manifest.items()}
    dev_raw = (root / DEV).read_bytes()
    dev_match = match_bytes(dev_raw, expected.pop(DEV))
    ids = read_ids(dev_raw)
    if dev_match == "mismatch" or len(ids) != 75:
        raise ValueError("Development input mismatch")
    models = {Path(k).parent.name for k in expected}
    if len(models) != 7 or set(expected) != {f"{DIR}/{m}/{b}.jsonl" for m in models for b in METHODS}:
        raise ValueError("Invalid baseline manifest")
    report = {}
    for name, sha in sorted(expected.items()):
        path = root / name
        if not path.is_file():
            report[name] = "missing"
            continue
        raw = path.read_bytes()
        try:
            found = read_ids(raw, path.parent.name, path.stem)
        except (ValueError, UnicodeError):
            report[name] = "invalid_rows_or_arm"
            continue
        report[name] = match_bytes(raw, sha) if found == ids else "wrong_cohort"
    return dict(dev=dev_match, files=report, ready=all(
        value in {"exact", "newline_only"} for value in report.values()))


if __name__ == "__main__":
    result = check()
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["ready"] else 1)
