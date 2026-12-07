"""Local-only RQ1 I/O. Inputs are an explicit Split 1 allowlist, never a dataset glob."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import rq1_isolation  # noqa: F401 -- install offline/held-out audit hook

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "research/results/rq1_open_coding"
INTERIM = ROOT / "research/data/interim/rq1_coding_batches"
MODELS = (
    "dashscope__deepseek-v4.1-flash",
    "qwen4-max",
    "zhipu__glm-5.4",
    "moonshot__kimi-k3.1-pro",
    "doubao-seed-2.1-pro",
    "MiniMax-M3.1-Flash",
    "hy4",
)
SINGLE = ("zero_shot", "few_shot", "cot")
BASELINES = (*SINGLE, "vanilla_gcr")


def load_jsonl(path):
    path = Path(path)
    if path.name in ("batch_2.jsonl", "batch_3.jsonl"):
        from code_rq1_batch import verify_seal

        verify_seal(int(path.stem[-1]) - 1)
    if path.name in (
        "all_samples.jsonl",
        "all_gcr_degradation.jsonl",
        "silent_omission_batch.jsonl",
    ):
        from code_rq1_batch import verify_seal

        verify_seal(3)
    if "split2" in str(path).lower() or "split1_dev_val" in str(path).lower():
        raise ValueError("RQ1 forbids held-out input")
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def dump_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    temporary.replace(path)


def dump_jsonl(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
        encoding="utf-8",
    )


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def file_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def key(row):
    return (row["sample_id"], row["model"], row["baseline"])


def round_key(row, rd):
    return "|".join((*key(row), str(rd["round"])))


def subset(row):
    if "subset" in row:
        return row["subset"]
    return (
        "grammar_stress_test"
        if row.get("relative_path", "").startswith("Simple Tests/")
        else "engineering_system"
    )


def stratum(row):
    difficulty = (
        row["difficulty"] if "difficulty" in row else row["metadata"]["difficulty"]
    )
    return (row["model"], row["baseline"], subset(row), difficulty)


def load_inputs():
    dev_path = ROOT / "research/data/processed/split1_dev_diag.jsonl"
    dev = load_jsonl(dev_path)
    assert len(dev) == 75 and all(d["split"] == "split1_dev_diag" for d in dev)
    refs = {d["sample_id"]: d for d in dev}
    rows = []
    hashes = {
        str(dev_path.relative_to(ROOT)): hashlib.sha256(
            dev_path.read_bytes()
        ).hexdigest()
    }
    for model in MODELS:
        for baseline in BASELINES:
            path = (
                ROOT / f"research/results/phase2_split1_diag/{model}/{baseline}.jsonl"
            )
            batch = load_jsonl(path)
            assert len(batch) == 75
            for row in batch:
                assert row["sample_id"] in refs
                assert row["baseline"] == baseline
                assert row["model"].replace("/", "__") == model
                assert row.get("api_error") is None
                expected = {
                    "dashscope__deepseek-v4.1-flash": "deepseek-v4.1-flash-1017",
                    "qwen4-max": "qwen4-max",
                    "zhipu__glm-5.4": "glm-5.4",
                    "moonshot__kimi-k3.1-pro": "kimi-k3.1-pro",
                    "doubao-seed-2.1-pro": "doubao-seed-2-1-pro-260915",
                    "MiniMax-M3.1-Flash": "MiniMax-M3.1-Flash",
                    "hy4": "hy4",
                }[model]
                assert all(
                    (rd.get("llm") or {}).get("response_model") == expected
                    for rd in row["rounds"]
                )
            hashes[str(path.relative_to(ROOT))] = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
            rows.extend(batch)
    assert len({key(r) for r in rows}) == len(MODELS) * len(BASELINES) * 75
    return rows, refs, hashes


def errors(diagnostics):
    return [d for d in diagnostics if d.get("severity") == "error"]


def low_recall(row):
    topo = row.get("topology") or {}
    return bool(row["valid"]) and (
        topo["entity_recall"] < 0.60 or topo["relation_f1"] < 0.40
    )
