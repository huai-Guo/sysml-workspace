"""Fixed-candidate screen, inspired by Olivert-Iserte et al., doi:10.5281/zenodo.24080491.

Reimplements only the 0.70 character-length and package-word predicate in
core/agents/agent2/logic.py. No framework, retry, quality or ranking claim.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import tarfile

from research.analysis import rq1_isolation  # noqa: F401


def normalize(value):
    text = re.sub(r"^[ \t]*```[^\n]*(?:\n|$)", "", value, flags=re.MULTILINE)
    if "\n" in text.strip() or r"\n" not in text:
        return text
    try:
        return text.encode("latin-1", errors="backslashreplace").decode("unicode_escape")
    except UnicodeDecodeError:
        return text


def screen(before, after):
    a, b = map(normalize, (before, after))
    return (len(b.strip()) < .7*len(a.strip()) or
            len(re.findall(r"\bpackage\b", b)) < len(re.findall(r"\bpackage\b", a)))


def compare():
    root = Path(__file__).resolve().parents[1] / "results"
    archive = root/"archives/stage_c_controls_raw.tar.xz"
    audit = json.loads((root/"phase3_thesis_agent/STAGE_C_PROTOCOL_AUDIT.json").read_text())
    if hashlib.sha256(archive.read_bytes()).hexdigest() != audit["sha256"]:
        raise ValueError("Unverified archive")
    flags = {(x["arm"], x["model"], x["sample"], x["round"])
             for x in audit["h2b"]["rejections_for_review"]}
    counts, ids = Counter(), set()
    with tarfile.open(archive, "r|xz") as tar:
        for entry in tar:
            path = Path(entry.name)
            if path.name != "thesis_agent.jsonl":
                continue
            for raw in tar.extractfile(entry):
                rec = json.loads(raw)
                turns = rec["rounds"]
                for i, step in enumerate(rec["agent_audit"]["round_audits"][1:], 1):
                    if i >= len(turns) or not step["candidate_extracted_ok"] or turns[i]["llm"]["truncated"]:
                        continue
                    key = (path.parent.parent.name, rec["model"], rec["sample_id"], i+1)
                    old = key in flags
                    if old != (step["decision_reason"] == "content_deletion_guard"):
                        raise ValueError("Historical guard drift")
                    external = screen(turns[i-1]["source"], step["candidate_source"])
                    counts[{(True, True): "both", (True, False): "length_package_only",
                            (False, True): "historical_only", (False, False): "neither"}[external, old]] += 1
                    if external != old:
                        ids.add(rec["sample_id"])
    if sum(counts.values()) != audit["h2b"]["total_stage_c_candidate_pairs"]:
        raise ValueError("Incomplete archive")
    return dict(counts=counts, requirements_with_disagreement=len(ids))


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
