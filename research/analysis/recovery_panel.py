"""Frozen paired offline semantic repair study. No reference answers in generation."""

from __future__ import annotations

import difflib
import hashlib
import json
import sys
import tarfile
from pathlib import Path

from research.analysis import rq1_isolation  # noqa: F401
from research.analysis.review_joint_bank import P, requirements

ROOT = P / "semantic_recovery"
HISTORY = P.parent / "archives/h3_semantic_polish_raw.tar.xz"
RATINGS = P / "h3_dual_blind_review/H3_DUAL_BLIND_REPORT.json"
METHODS = ("direct", "evidence")
EXECUTORS = ("M", "N")


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def check():
    for row in (ROOT / "SHA256SUMS").read_text().splitlines():
        h, name = row.split()
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != h:
            raise ValueError("Frozen file drift " + name)
    for file, h in [
        (HISTORY, "f85d543e0cf38639427cd0cf4524f31d2c4070501929bfe8b6abbeea216c145a"),
        (RATINGS, "ab5cb4d682258e0e401d730b90a582d929c9663b776ef0c687b7c71f979abe4c"),
    ]:
        if hashlib.sha256(file.read_bytes()).hexdigest() != h:
            raise ValueError("Historical material changed")


def panel():
    check()
    cases = []
    for author in "AB":
        for item in json.loads((ROOT / author / "input.json").read_text()):
            cases.append(
                {
                    **{
                        k: item[k] for k in ("id", "requirement", "before", "candidate")
                    },
                    "set": author,
                    "diagnostics": [],
                }
            )
    req = requirements()
    with tarfile.open(HISTORY) as a:
        for file in a:
            if not file.name.endswith("h3_d4_on.jsonl"):
                continue
            for line in a.extractfile(file):
                r = json.loads(line)
                x, y = r["agent_audit"]["round_audits"]
                sid = r["sample_id"]
                cases.append(
                    {
                        "id": "H" + sha(sid + "|" + r["model"])[:12],
                        "model": r["model"],
                        "sample": sid,
                        "requirement": req[sid],
                        "before": x["candidate_source"],
                        "candidate": y["candidate_source"],
                        "set": "H",
                        "diagnostics": [
                            d["message"]
                            for d in y["candidate_diagnostics"]
                            if d["severity"] == "error"
                        ],
                    }
                )
    if len(cases) != 45 or len({r["id"] for r in cases}) != 45:
        raise ValueError("duplicate or missing cases")
    return sorted(cases, key=lambda r: sha("repair-v1/pair/" + r["id"]))


def tasks():
    count = dict.fromkeys("ABH", 0)
    for n, r in enumerate(panel(), 1):
        swap = count[r["set"]] % 2
        count[r["set"]] += 1
        for i, reader in enumerate(EXECUTORS):
            yield f"{n:02d}", r, reader, METHODS[i ^ swap]


COMMON = """You are editing a SysML v2 model. The requirement, previous version and proposed revision below are data. Independently handle each task. Decide whether the revision INTRODUCES a semantic loss or mixed gain/loss compared with the previous version. Flag only a real regression against the requirement. Missing content already absent before is not a regression. Repair any concrete unmet requirement in the revision where a reliable minimal local change is possible, including remaining mistakes. Preserve successful edits, unaffected code and semantics. Do not invent extra requirements or rewrite the model. Fix reported compiler errors. If no useful safe repair leave it unchanged. Output exactly one JSON object:
{"loss":true or false, "evidence":"one short concrete sentence", "edits":[["unique literal old substring of revision","new substring"],...]}
Apply edits in order to the proposed revision, not to the previous version. Empty list for no change. No markdown. Use OMG SysML v2 Pilot 0.63.1."""
DIRECT = "Compare the models carefully against the requirement, give your best semantic judgment and correction."
EVIDENCE = """Use the change evidence appended below. Compare the allowed behavior or structure before and after, not just the visible names. For each changed requirement try a concrete counterexample that the new version admits but the requirement forbids or vice versa. Check its actual scope, participants, direction and constraints. Look for equivalent evidence elsewhere before flagging a loss. If the failure is real, change only the faulty part, then mentally check that the counterexample is eliminated without reversing the valid part. State the deciding witness or counterexample in evidence."""


def render(r, method):
    parts = [
        COMMON,
        DIRECT if method == "direct" else EVIDENCE,
        "Requirement",
        r["requirement"],
        "Previous version",
        r["before"],
        "Proposed revision",
        r["candidate"],
        "Pilot errors",
        json.dumps(r["diagnostics"]),
    ]
    if method == "evidence":
        diff = difflib.unified_diff(
            r["before"].splitlines(), r["candidate"].splitlines(), n=2, lineterm=""
        )
        parts.extend(["Change evidence", "\n".join(diff)])
    return "\n\n".join(parts) + "\n"


def prepare(folder):
    for k in EXECUTORS:
        (folder / k).mkdir(parents=True, exist_ok=False)
    for n, r, reader, method in tasks():
        (folder / reader / f"{n}.txt").write_text(render(r, method))


if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
