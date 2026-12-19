"""Post-hoc Pilot checks of local mechanisms, never used for scoring or generation."""

import asyncio
import json
from itertools import product

from research.analysis.recovery_score import (
    ROOT,
    TOOLING,
    PilotSubprocessValidator,
    compile_pinned,
    proposals,
    sha,
)
from research.thesis_agent.fidelity_graph import project


def describe(graph, code):
    byid = {e["id"]: e for e in graph["entities"]}
    facts = project(graph, code)

    def name(e):
        return e.get("qualified_name") or byid.get(e.get("owner_id"), {}).get(
            "qualified_name"
        )

    return {
        "sha256": sha(code),
        "terminations": [
            {"owner": byid[e["owner_id"]].get("qualified_name"), "name": e.get("name")}
            for e in byid.values()
            if e["kind"] == "TerminateActionUsage"
        ],
        "action_types": {
            name(e): [t.get("name") for t in e.get("types", []) if not t.get("implied")]
            for e in byid.values()
            if e["kind"] == "ActionUsage" and e.get("qualified_name")
        },
        "bindings": [
            [list(path) for path in pair]
            for (kind, _, _), rows in facts.rows.items()
            if kind == "BindingConnectorAsUsage"
            for pair, _ in rows
        ],
        "assertions": [
            name(e) for e in byid.values() if e["kind"] == "AssertConstraintUsage"
        ],
        "succession_count": sum(
            e["kind"] == "SuccessionAsUsage" for e in byid.values()
        ),
    }


def processors(bindings):
    # A finite illustration of explicit equality only, not a SysML simulation.
    parent = "LifecycleTermination::terminateProcessing"
    target = parent + "::targetProcessor"
    calls = ["forceTerminateWorkflowProcess", "terminateProcessorComponent"]
    paths = [
        [
            parent + "::" + c,
            "LifecycleTermination::" + c[0].upper() + c[1:] + "::targetProcessor",
        ]
        for c in calls
    ]

    def linked(path):
        return any(b == [path, [target]] or b == [[target], path] for b in bindings)

    return [
        list(values)
        for values in product("AB", repeat=2)
        if all(not linked(p) or v == "A" for p, v in zip(paths, values, strict=True))
    ]


async def main():
    docs = {}
    pilot = PilotSubprocessValidator(TOOLING, use_daemon=True, timeout_seconds=120)
    results = {r["n"]: r for r in json.loads((ROOT / "results.json").read_text())}
    try:
        for n, r, v, _ in proposals(ROOT / "replies"):
            if n not in ("19", "31", "41", "44"):
                continue
            row = {}
            for label, code in [("keep", r["candidate"]), ("evidence", v["evidence"])]:
                assert sha(code) == results[n]["outputs"][label]["final"]
                outcome = await compile_pinned(pilot, code)
                assert outcome.valid
                row[label] = describe(outcome.semantic_model, code)
                if n == "19":
                    row[label]["two_processor_illustration"] = processors(
                        row[label]["bindings"]
                    )
            docs[n] = row
    finally:
        await pilot.aclose()
    assert len(docs["19"]["keep"]["two_processor_illustration"]) == 4
    assert docs["19"]["evidence"]["two_processor_illustration"] == [["A", "A"]]
    for n in ("31", "44"):
        row = docs[n]
        assert row["keep"]["succession_count"] == row["evidence"]["succession_count"]
        assert sorted(
            t["owner"].split("::")[-1] for t in row["evidence"]["terminations"]
        ) == ["InternalTerminationStep", "MonitoredActivity"]
    assert [len(docs["41"][k]["assertions"]) for k in ("keep", "evidence")] == [2, 10]
    return docs


if __name__ == "__main__":
    print(json.dumps(asyncio.run(main()), indent=2, sort_keys=True))
