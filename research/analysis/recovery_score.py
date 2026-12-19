"""Replay all paired edits and prepare blinded evaluation of compiled output changes."""

from __future__ import annotations

import argparse
import asyncio
import json
from collections import Counter
from pathlib import Path

from sysml_workspace.parser import PilotSubprocessValidator

from research.analysis.recovery_merge import apply_edits, merge
from research.analysis.recovery_panel import RATINGS, ROOT, render, sha, tasks
from research.thesis_agent.fidelity_graph import _tokens
from research.thesis_agent.pilot_runtime import TOOLING, compile_pinned


def history():
    ratings = json.loads(RATINGS.read_text())["pair_level"]
    labels = {}
    for row in ratings:

        def judge(x):
            if x["n_ob_loss"] or x["dim_outcome"] in ("regressed", "mixed"):
                return "loss"
            if x["n_ob_gain"] or x["dim_outcome"] == "improved":
                return "gain"
            return "other"

        a, b = judge(row["chatgpt"]), judge(row["gemini"])
        label = (a if a == b else "other") if row["candidate_valid"] else "invalid"
        labels[row["sample_id"], row["model"]] = (row["id"], label)
    assert Counter(v[1] for v in labels.values()) == {
        "loss": 3,
        "gain": 13,
        "invalid": 3,
        "other": 2,
    }
    return labels


def key():
    return {
        r["id"]: r
        for author in "AB"
        for r in json.loads((ROOT / author / "key.json").read_text())
    }


def proposals(root):
    groups = {}
    for n, r, reader, method in tasks():
        f = root / reader / n
        prompt = render(r, method)
        if (
            f.with_suffix(".txt").exists()
            and f.with_suffix(".txt").read_text() != prompt
        ):
            raise ValueError("input drift")
        raw = f.with_suffix(".json").read_text()
        z = None
        try:
            z = json.loads(raw)
            if not isinstance(z["loss"], bool) or not isinstance(z["evidence"], str):
                raise TypeError("invalid response")
            loss = z["loss"]
            proposal = apply_edits(r["candidate"], z["edits"])
            error = None
        except (ValueError, TypeError, KeyError) as exc:
            proposal = r["candidate"]
            error = str(exc)
            loss = z.get("loss") if isinstance(z, dict) else None
        record = groups.setdefault(n, (r, {}, {}))
        record[1][method] = proposal
        record[2][method] = {
            "reader": reader,
            "prompt": sha(prompt),
            "answer": sha(raw),
            "loss": loss,
            "format_error": error,
        }
    for n, (r, variants, meta) in groups.items():
        variants["intersection"], variants["unanimous"] = merge(
            r["candidate"], variants["direct"], variants["evidence"]
        )
        yield n, r, variants, meta


async def replay(root, folder):
    pairs = list(proposals(root))
    answers = key()
    hist = history()
    pilot = PilotSubprocessValidator(TOOLING, use_daemon=True, timeout_seconds=120)
    cache = {}

    async def validate(code):
        h = sha(code)
        if h not in cache:
            v = await compile_pinned(pilot, code)
            cache[h] = {
                "valid": v.valid,
                "errors": [d.message for d in v.diagnostics if d.severity == "error"][
                    :5
                ],
            }
        return cache[h]

    data = []
    blind = []
    try:
        for n, r, variants, meta in pairs:
            case = {
                "n": n,
                "id": r["id"],
                "set": r["set"],
                "replies": meta,
                "outputs": {},
            }
            first = r["before"]
            cand = r["candidate"]
            valid = (await validate(cand))["valid"]
            if not (await validate(first))["valid"]:
                raise ValueError("invalid first version " + n)
            policy = cand if valid else first
            if r["set"] == "H":
                pair, label = hist.pop((r["sample"], r["model"]))
                assert valid == (label != "invalid")
                case.update(
                    pair=pair, label=label, sample=r["sample"], model=r["model"]
                )
            else:
                ref = answers.pop(r["id"])
                assert valid and (await validate(ref["gold"]))["valid"]
                case.update(label="repair" if ref["needs_repair"] else "control")
            baseline = sha(policy)
            unique = {}
            for method, proposed in {
                "previous": first,
                "keep": policy,
                **variants,
            }.items():
                diagnosis = await validate(proposed)
                final = proposed if diagnosis["valid"] else policy
                result = dict(
                    proposal=sha(proposed),
                    **diagnosis,
                    final=sha(final),
                    changed=_tokens(final) != _tokens(policy),
                )
                if r["set"] != "H":
                    result["correct"] = _tokens(final) == _tokens(ref["gold"])
                elif method not in ("keep", "previous") and result["changed"]:
                    ticket = sha("review05|" + n + "|" + baseline + "|" + sha(final))[
                        :12
                    ]
                    result["ticket"] = ticket
                    unique[ticket] = (r["requirement"], policy, final)
                case["outputs"][method] = result
            for ticket, (req, base, new) in unique.items():
                blind.append((ticket, req, base, new))
            data.append(case)
            print(n, len(cache), len(blind), flush=True)
    finally:
        await pilot.aclose()
    assert not answers and not hist
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "results.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    )
    (folder / "compiler.json").write_text(
        json.dumps(cache, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    )
    return blind


def review(blind, folder):
    for judge in "UV":
        dest = folder / judge
        dest.mkdir(parents=True, exist_ok=True)
        mapping = {}
        for i, (ticket, req, base, new) in enumerate(
            sorted(blind, key=lambda b: sha(judge + b[0])), 1
        ):
            name = f"{i:02d}"
            forward = int(sha("orientation-" + judge + ticket)[-1], 16) % 2 == 0
            a, b = (base, new) if forward else (new, base)
            text = f"Requirement\n{req}\n\nModel A\n{a}\n\nModel B\n{b}\n"
            (dest / (name + ".txt")).write_text(text)
            mapping[name] = {
                "ticket": ticket,
                "new": "B" if forward else "A",
                "prompt": sha(text),
            }
        (folder / (judge + ".map")).write_text(json.dumps(mapping, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("answers", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    review(asyncio.run(replay(args.answers, args.out)), args.out)
