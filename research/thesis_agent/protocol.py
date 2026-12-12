"""Explicit run identity. Never serialize credentials, endpoint URLs or prompt bodies."""
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def runtime_signature():
    tool = ROOT / "backend/tooling/sysml-validator"
    bundle = ROOT / "backend/.tools/sysml-pilot-0.63.1/sysml"
    jar = list(bundle.glob("jupyter-sysml-kernel-*-all.jar"))
    if len(jar) != 1:
        raise ValueError("Expected one bootstrapped Pilot runtime JAR")
    files = [jar[0], tool/"upstream.lock.json", tool/"validate.sh", tool/"validate.ps1",
             ROOT/"research/data/processed/pool0_syntax_cards.jsonl"]
    for path, pattern in ((bundle/"sysml.library", "*"), (tool/"build/classes", "*.class"),
                          (tool/"src", "*.java"), (ROOT/"backend/src/sysml_workspace/parser", "*.py"),
                          (ROOT/"research/eval", "*.py"), (ROOT/"research/thesis_agent", "*.py"),
                          (ROOT/"research/analysis", "*.py")):
        group = sorted(p for p in path.rglob(pattern) if p.is_file())
        if not group:
            raise ValueError(f"Runtime component missing: {path}")
        files.extend(group)
    hashes = {}
    for file in files:
        with file.open("rb") as f:
            hashes[str(file.relative_to(ROOT))] = hashlib.file_digest(f, "sha256").hexdigest()
    java = subprocess.run(["java", "-version"], capture_output=True, check=True, text=True)
    return dict(files=hashes, python=platform.python_version(), java=(java.stderr or java.stdout).splitlines()[0])


def assert_protocol(folder, *, models, data, settings):
    """Permit a new run; require a matching environment and explicit snapshots to reuse logs."""
    snapshots = json.loads(os.getenv("SYSML_MODEL_SNAPSHOTS", "{}"))
    if not isinstance(snapshots, dict) or not all(isinstance(v, str) and v.strip() for v in snapshots.values()):
        raise ValueError("SYSML_MODEL_SNAPSHOTS must map model IDs to nonempty release identifiers")
    spec = dict(runtime=runtime_signature(), data_sha256=digest(data), settings=settings,
                models=list(models), snapshots={k: snapshots.get(k) for k in models})
    path = folder / "CONTROL_PROTOCOL.json"
    populated = any(folder.rglob("*.jsonl"))
    if path.exists():
        if json.loads(path.read_text(encoding="utf-8")) != spec:
            raise ValueError("Run identity changed. Use a fresh output directory.")
        if populated and not all(spec["snapshots"].values()):
            raise ValueError("Cannot verify model snapshot continuity. Use a fresh output directory.")
    elif populated:
        raise ValueError("Unversioned checkpoints. Use a fresh output directory.")
    else:
        with path.open("x", encoding="utf-8") as f:
            json.dump(spec, f, indent=2, sort_keys=True)
    return spec


def first_valid_usage(rec):
    """First compiled source and actual HTTP attempts. Never impute missing retry records."""
    rounds = rec.get("rounds") or []
    used = 0
    for i, r in enumerate(rounds, 1):
        if r.get("round") != i:
            raise ValueError("Nonconsecutive rounds")
        count = (r.get("llm") or {}).get("http_attempts")
        if type(count) is not int or count < 1:
            used = None
        if used is not None:
            used += count
        if r.get("valid"):
            src = r.get("source")
            if not isinstance(src, str) or not src.strip():
                raise ValueError("No source for valid round")
            if i == len(rounds):
                total = rec.get("llm_http_attempts_total")
                if type(total) is int and total >= i:
                    if used is not None and used != total:
                        raise ValueError("Conflicting request totals")
                    used = total
            return src, i, used
    raise ValueError("No valid start")
