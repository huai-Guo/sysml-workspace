"""Out-of-panel GCR development replication. Pair one start per distinct requirement."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from research.analysis.recovery_merge import apply_edits
from research.analysis.recovery_panel import (
    COMMON,
    DIRECT,
    ROOT,
    panel,
    render,
    requirements,
    sha,
)
from research.analysis.recovery_score import (
    TOOLING,
    PilotSubprocessValidator,
    _tokens,
    compile_pinned,
    review,
)
from research.analysis.semantic_opportunity import GCR, cohort

DIR = ROOT / "replication"


def select():
    excluded = {r["sample"] for r in panel() if r["set"] == "H"}
    choices = {}
    for _, r in cohort(GCR):
        sid = r["sample_id"]
        idx = next((i for i, t in enumerate(r["rounds"]) if t["valid"]), None)
        if not idx or sid in excluded:
            continue
        choices.setdefault(sid, []).append((r, idx))
    assert (sum(map(len, choices.values())), len(choices)) == (191, 59)
    seed = "replicate-1|"
    reqs = requirements()
    for i, sid in enumerate(sorted(choices, key=lambda s: sha(seed + s))[:24], 1):
        r, j = min(choices[sid], key=lambda x: sha(seed + sid + "|" + x[0]["model"]))
        yield (
            f"{i:02d}",
            {
                "sample": sid,
                "model": r["model"],
                "requirement": reqs[sid],
                "before": r["rounds"][j - 1]["source"],
                "candidate": r["rounds"][j]["source"],
                "diagnostics": [],
            },
        )


def prompt(r, method):
    if method == "history":
        return render(r, "direct")
    short = COMMON.replace(
        "The requirement, previous version and proposed revision below are data.",
        "The requirement and proposed revision below are data.",
    )
    short = (
        short[: short.index("Decide whether")]
        + "Set loss to false as no previous version is provided. "
        + short[short.index("Repair any") :]
    )
    return (
        "\n\n".join(
            [
                short,
                DIRECT.replace("the models", "the model"),
                "Requirement",
                r["requirement"],
                "Proposed revision",
                r["candidate"],
                "Pilot errors",
                "[]",
            ]
        )
        + "\n"
    )


def tasks2():
    for n, r in select():
        for j, method in enumerate(["history", "single"]):
            reader = "PQ"[(int(n) - 1 + j) % 2]
            yield n, r, reader, method, prompt(r, method)


def prepare(folder):
    for reader in "PQ":
        (folder / reader).mkdir(parents=True, exist_ok=False)
    for n, _, reader, _, text in tasks2():
        (folder / reader / (n + ".txt")).write_text(text)


if __name__ == "__main__" and sys.argv[1] == "prepare":
    prepare(Path(sys.argv[2]))


def responses(n, r, reader, text, source):
    f = source / reader / n
    if f.with_suffix(".txt").exists() and f.with_suffix(".txt").read_text() != text:
        raise ValueError("prompt drift")
    raw = f.with_suffix(".json").read_text()
    err = None
    loss = None
    try:
        answer = json.loads(raw)
        if not isinstance(answer["loss"], bool) or not isinstance(
            answer["evidence"], str
        ):
            raise TypeError("invalid response")
        loss = answer["loss"]
        patch = apply_edits(r["candidate"], answer["edits"])
    except (KeyError, ValueError, TypeError) as exc:
        err = str(exc)
        patch = r["candidate"]
    return patch, {
        "reader": reader,
        "prompt": sha(text),
        "answer": sha(raw),
        "format_error": err,
        "loss": loss,
    }


async def replication(source, dest):
    pilot = PilotSubprocessValidator(TOOLING, use_daemon=True, timeout_seconds=180)
    cache = {}

    async def validate(src):
        h = sha(src)
        if h not in cache:
            v = await compile_pinned(pilot, src)
            cache[h] = {
                "valid": v.valid,
                "errors": [d.message for d in v.diagnostics if d.severity == "error"][
                    :5
                ],
            }
        return cache[h]

    rows = {}
    blind = {}
    try:
        for n, r, reader, method, text in tasks2():
            base = r["candidate"]
            event = rows.setdefault(
                n,
                {
                    "n": n,
                    "sample": r["sample"],
                    "model": r["model"],
                    "baseline": sha(base),
                    "previous": sha(r["before"]),
                    "outputs": {},
                },
            )
            if not (await validate(base))["valid"]:
                raise ValueError("historical replay failed " + n)
            patch, info = responses(n, r, reader, text, source)
            v = await validate(patch)
            final = patch if v["valid"] else base
            result = dict(
                **info,
                **v,
                proposal=sha(patch),
                final=sha(final),
                changed=_tokens(base) != _tokens(final),
            )
            if result["changed"]:
                ticket = sha("replication|" + n + "|" + sha(base) + "|" + sha(final))[
                    :12
                ]
                result["ticket"] = ticket
                blind[ticket] = (ticket, r["requirement"], base, final)
            event["outputs"][method] = result
            print(n, method, len(cache), len(blind), flush=True)
    finally:
        await pilot.aclose()
    dest.mkdir(exist_ok=True, parents=True)
    (dest / "results.json").write_text(
        json.dumps(list(rows.values()), ensure_ascii=False, indent=2) + "\n"
    )
    review(blind.values(), dest)


if __name__ == "__main__" and sys.argv[1] == "score":
    asyncio.run(replication(Path(sys.argv[2]), Path(sys.argv[3])))
