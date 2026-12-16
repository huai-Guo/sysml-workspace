"""Prepare local independent review materials. No API, no scores, no reference answers."""

from __future__ import annotations

import argparse
import json
import random
import tarfile
from collections import defaultdict
from pathlib import Path

from research.analysis.review_joint_bank import OUT, read, requirements, write
from research.analysis.review_joint_candidates import ARCHIVE, load, sha


def group_pairs():
    pairs = defaultdict(list)
    for file, left, right, label in [
        ("a1_binding_review", "before", "after", "group"),
        ("a2_rule_replay", "before", "candidate", "pair"),
        ("c1_focus", "before", "retained", "start"),
    ]:
        for x in read(OUT / (file + ".csv")):
            if x[left] != x[right]:
                pairs[x["requirement"], x[left], x[right]].append(
                    x[label] + x.get("arm", "")
                )
    return pairs


def make_packet(destination, docs, req, pairs, seed=20261216):
    # Never regenerate over submitted forms or a previously assigned mapping.
    destination.mkdir(exist_ok=False, parents=True)
    rng = random.Random(seed)
    keys = []
    for reviewer in ("R1", "R2"):
        folder = destination / reviewer
        folder.mkdir()
        entries = list(pairs)
        rng.shuffle(entries)
        blanks = []
        for i, (k, left, right) in enumerate(entries, 1):
            packet = f"{reviewer}_{i:03d}"
            reverse = rng.randrange(2)
            sides = (right, left) if reverse else (left, right)
            body = [f"# {packet}", "", "## 书面需求", "", req[k]]
            for side, h in zip("XY", sides):
                code = docs[h]
                assert sha(code) == h
                body += [
                    "",
                    f"## {side}",
                    "",
                    "~~~~sysml",
                    *(
                        f"{n:04d}  {line}"
                        for n, line in enumerate(code.splitlines(), 1)
                    ),
                    "~~~~",
                ]
            (folder / (packet + ".md")).write_text(
                "\n".join(body) + "\n", encoding="utf-8"
            )
            blanks.append(
                {
                    "packet": packet,
                    "clause": "",
                    "quote": "",
                    "X_status": "",
                    "X_lines": "",
                    "Y_status": "",
                    "Y_lines": "",
                    "reason": "",
                    "uncertainty": "",
                }
            )
            keys.append(
                {
                    "packet": packet,
                    "requirement": k,
                    "sources": "|".join(pairs[k, left, right]),
                    "before_side": "XY"[reverse],
                    "before": left,
                    "after": right,
                }
            )
        write(folder / "ratings_blank.csv", blanks)
        (folder / "README.md").write_text(
            "# 独立核查\n\n本包用于开发校准。请先取得独立核定的书面清单。未核定的题目只记录疑点。"
            "X、Y 的先后已打乱。依据原句分别核查两份源码，每条义务复制一行，填编号、原句、两侧行号和理由。"
            "状态只填 supported、missing_or_violated 或 unknown。证据不足时说明原因。"
            "缺失须注明检查范围和是否排查等价写法。源码中的注释不能单独证明行为生效。"
            "请保留空表，另存评分，独立提交后再核对分歧。\n",
            encoding="utf-8",
        )
    write(destination / "coordinator_only" / "key.csv", keys)
    print(f"{len(pairs)} pairs per reviewer; key stored separately")


def pilot_plan(traces, req):
    """Proposed diagnostic smoke inputs only. Never reuse a historic first draft."""
    model = "dashscope/deepseek-v4.1-flash"
    direct_set: set[str] = set()
    with tarfile.open(ARCHIVE, "r|xz") as tar:
        for m in tar:
            if m.name.endswith("/c0_r1_states/dashscope__deepseek-v4.1-flash/r1_states.jsonl"):
                for line in tar.extractfile(m):
                    rec = json.loads(line)
                    if rec.get("valid") or rec.get("final_retained_valid") or rec.get("first_valid_round") == 1:
                        direct_set.add(rec["sample_id"])
                break
    direct = sorted(direct_set)
    assert direct
    # The historical H3 signal is only a selection reason, not the new model's label.
    tasks = [
        ("dev_src04_001", "H1P_001 syntax blockage"),
        ("dev_src04_058", "H2A_31 static binding"),
        (
            next(
                k
                for k in direct
                if k not in {"dev_src04_001", "dev_src04_058", "dev_src04_083"}
            ),
            "archived first pass",
        ),
        ("dev_src04_083", "H3V2_019 mixed gain/loss"),
    ]
    plan = []
    for i, (k, reason) in enumerate(tasks):
        for method in ("vanilla_gcr", "controlled_v2_unclustered")[
            :: (-1 if i % 2 else 1)
        ]:
            plan.append(
                {
                    "order": len(plan) + 1,
                    "model": model,
                    "requirement": k,
                    "prompt_lf_sha256": sha(req[k].replace("\r\n", "\n")),
                    "selection": reason,
                    "method": method,
                    "max_http": 4,
                    "temperature": 0,
                    "seed": 42,
                    "max_tokens": 65536,
                    "stream": True,
                    "reuse": False,
                    "status": "proposed_not_run",
                }
            )
    return plan


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--packet",
        type=Path,
        help="Optional new directory for two local blank review packets",
    )
    args = parser.parse_args()
    docs, traces = load()
    req = requirements()
    write(OUT / "c2_smoke_proposal.csv", pilot_plan(traces, req))
    if args.packet:
        make_packet(args.packet, docs, req, group_pairs())
