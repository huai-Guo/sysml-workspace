"""Development controls for repair accounting and cross-namespace origin checks."""

import asyncio
import functools
import json
import operator
from collections import Counter
from copy import deepcopy

import pytest

from research.analysis.definition_origin import alias_probe, check_origins
from research.analysis.depth_proxy import LIMIT, PRESETS, FileClient, study_schedule
from research.analysis.depth_summary import OUT, paired
from research.tests.test_fidelity import check_with_pilot
from research.thesis_agent.config import ThesisAgentConfig

DEMO = """package Catalog {
    part def Rotor;
}
package Machine {
    private import Catalog::*;
    part fan : Rotor;
    part Catalog { part child; }
}"""


def test_alias_rejects_unrelated_or_ambiguous_edits():
    assert alias_probe(DEMO, {"Rotor"})
    assert alias_probe(DEMO, set()) is None
    assert alias_probe(DEMO, {"Rotor", "Absent"}) is None
    assert alias_probe(DEMO.replace("part Catalog", "part local"), {"Rotor"}) is None
    assert alias_probe(DEMO + "\npackage CatalogNamespace;", {"Rotor"}) is None
    assert (
        alias_probe(DEMO.replace("part def Rotor;", "part def Rotor; part def Rotor;"), {"Rotor"})
        is None
    )
    assert alias_probe(DEMO.replace("private import", "// private import"), {"Rotor"}) is None


def test_synthetic_origin_controls_with_real_pilot():
    async def verify(compile_source, pilot):
        await compile_source(DEMO, valid=False)
        use = {"Machine::fan": "Catalog::Rotor"}
        good = await compile_source(alias_probe(DEMO, {"Rotor"}))
        wrong = await compile_source(DEMO.replace("part fan", "part def Rotor; part fan"))
        assert check_origins(good.semantic_model, use)[0]["status"] == "match"
        assert check_origins(wrong.semantic_model, use)[0]["status"] == "different"
        assert check_origins(None, use)[0]["status"] == "unknown"

    check_with_pilot(verify)


def test_original_budget_and_counterbalanced_extension():
    assert LIMIT == 10 and all(
        ThesisAgentConfig.from_ablation(k).max_llm_calls == 4 for k in PRESETS
    )
    a, b = study_schedule(False), study_schedule(True)
    assert len({r["sample"] for _, r, _ in a + b}) == 16
    assert all(
        u["model"] == v["model"] and u["route"] == v["route"] and i != j
        for (_, u, i), (_, v, j) in zip(a, b, strict=True)
    )


def test_replay_rejects_prompt_drift(tmp_path):
    (tmp_path / "01-01.txt").write_text("different")
    (tmp_path / "01-01.reply").write_text("reply")
    client = FileClient(tmp_path, "01", None, None, "verify")
    with pytest.raises(ValueError, match="Wrong input"):
        asyncio.run(client.chat(messages=[{"role": "user", "content": "fixed"}]))


def test_paired_rejects_missing_and_repeated_repairs():
    runs = functools.reduce(
        operator.iadd,
        [json.loads((OUT / f"trace{batch}.json").read_text(encoding="utf-8")) for batch in (1, 2)],
        [],
    )
    assert len(paired(runs)) == 16
    with pytest.raises(ValueError, match="Duplicate"):
        paired(runs + [runs[0]])
    changed = deepcopy(runs)
    changed[0]["events"][0]["repair"] = 2
    with pytest.raises(ValueError, match="Incomplete"):
        paired(changed)
    assert Counter(r["arm"] for r in runs) == {k: 16 for k in PRESETS}
