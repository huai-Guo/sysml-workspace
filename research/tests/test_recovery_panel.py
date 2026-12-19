"""Replay checks for precommitted paired repair experiments. No language model requests."""

import asyncio
import json
from collections import Counter

import pytest

from research.analysis.recovery_merge import apply_edits, merge
from research.analysis.recovery_panel import ROOT, render, sha, tasks
from research.analysis.recovery_replication import DIR, replication, responses, tasks2
from research.analysis.recovery_score import proposals, replay, review
from research.analysis.recovery_summary import read, replication_summary, summary
from research.analysis.recovery_witness import main as witness


def test_frozen_inputs_and_methods():
    assignments = list(tasks())
    assert len(assignments) == 90
    assert Counter(a[1]["set"] for a in assignments) == {"A": 24, "B": 24, "H": 42}
    assert len({(n, m) for n, _, _, m in assignments}) == 90
    rows = {r["n"]: r for r in read("results.json")}
    for n, r, reader, method in assignments:
        answer = rows[n]["replies"][method]
        assert (reader, sha(render(r, method))) == (answer["reader"], answer["prompt"])
        assert (
            sha((ROOT / "replies" / reader / (n + ".json")).read_text())
            == answer["answer"]
        )
    assert len(list(proposals(ROOT / "replies"))) == 45


def test_replication_separation():
    rows = {r["n"]: r for r in read("replication/results.json")}
    assert len(rows) == 24
    assert {r["sample"] for r in rows.values()}.isdisjoint(
        r.get("sample") for r in read("results.json")
    )
    assert len({r["sample"] for r in rows.values()}) == 24
    for n, r, reader, method, text in tasks2():
        assert rows[n]["sample"] == r["sample"] and rows[n]["model"] == r["model"]
        assert ("\n\nPrevious version\n\n" in text) == (method == "history")
        src, meta = responses(n, r, reader, text, DIR / "replies")
        out = rows[n]["outputs"][method]
        assert all(out[k] == v for k, v in meta.items())
        assert sha(src) == out["proposal"] and out["final"] == (
            sha(src) if out["valid"] else sha(r["candidate"])
        )


def test_edits_and_merging():
    with pytest.raises(ValueError):
        apply_edits("x x", [["x", "y"]])
    with pytest.raises(ValueError):
        apply_edits("x", [["y", "z"]])
    a = "package P { part x; part y; }"
    b = "package P { part z; part y; }"
    c = "package P { part z; part t; }"
    assert merge(a, b, c) == (b, a)
    assert merge(a, b, b) == (b, b)
    assert merge(a, b, a) == (a, a)


def test_scores_and_review_assignments():
    assert summary() == read("summary.json")
    assert replication_summary() == read("replication/summary.json")
    for folder in [ROOT, DIR]:
        for judge in "UV":
            mapping = json.loads((folder / (judge + ".map")).read_text())
            assert len({m["ticket"] for m in mapping.values()}) == len(mapping)
            assert {m["new"] for m in mapping.values()} == {"A", "B"}


def test_full_pilot_replay(tmp_path):
    first = tmp_path / "one"
    second = tmp_path / "two"
    review(asyncio.run(replay(ROOT / "replies", first)), first)
    asyncio.run(replication(DIR / "replies", second))
    for dest, origin in [(first, ROOT), (second, DIR)]:
        for name in ["results.json", "U.map", "V.map"]:
            assert (dest / name).read_bytes() == (origin / name).read_bytes()
    assert (first / "compiler.json").read_bytes() == (
        ROOT / "compiler.json"
    ).read_bytes()
    assert asyncio.run(witness()) == read("witness.json")
