"""Offline supplement for 70a3f0b. Inputs restricted to the archived development run and H3 ratings."""

import argparse
import csv
import hashlib
import json
import random
import tarfile
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean

HERE = Path(__file__).resolve().parent
results = HERE.parents[1]


def main(out):
    if not __debug__:
        raise RuntimeError("Validation requires Python without -O")
    if out.exists():
        raise FileExistsError(f"Choose a new output directory: {out}")
    archive = results / "archives/stage_c_controlled_v2_raw.tar.xz"
    h = results / "phase3_thesis_agent/h3_dual_blind_review"

    def sha(f):
        data = f.read_bytes()
        if f.suffix == ".json":
            data = data.replace(b"\r\n", b"\n")
        return hashlib.sha256(data).hexdigest()

    assert (
        sha(archive)
        == "b7a10eda939ea7690fc4802532f140a92db6d5d1dabf8a9acbc2694156ed4592"
    )
    signals = []
    report = {"stage_c_archive": sha(archive), "inputs": {}}
    arms = defaultdict(dict)
    events = defaultdict(list)
    path_c = defaultdict(set)
    with tarfile.open(archive, "r|xz") as tar:
        for m in tar:
            if m.name.endswith("/CONTROL_PROTOCOL.json"):
                spec = json.load(tar.extractfile(m))
                assert any(
                    k.replace(chr(92), "/").endswith("thesis_agent/prompts.py")
                    and v.startswith("b837f439a804")
                    for k, v in spec["runtime"]["files"].items()
                )
            if not m.name.endswith("/thesis_agent.jsonl") or "/h2b_" in m.name:
                continue
            _, study, arm, model, _ = m.name.split("/")
            for line in tar.extractfile(m):
                rec = json.loads(line)
                key = (model, rec["sample_id"])
                audit = rec["agent_audit"]
                assert key not in arms[arm] and audit["llm_http_attempts_total"] <= 4
                if study.startswith("h1"):
                    seen = set()
                    for i, turn in enumerate(audit["round_audits"][1:], 2):
                        route = turn.get("route", {})
                        if route.get("route") == "path_c_scoped_semantic":
                            path_c[arm].add(key)
                        if not turn.get("accepted"):
                            continue
                        block = turn.get("block_audit") or {}
                        for field in [
                            "changed_text_newly_reporting",
                            "unchanged_text_newly_reporting",
                            "unmatched_blocks",
                        ]:
                            if block.get(field):
                                seen.add(field)
                                for scope in sorted(set(block[field])):
                                    signals.append(
                                        {
                                            "model": rec["model"],
                                            "requirement": key[1],
                                            "arm": arm,
                                            "round": turn["round"],
                                            "scope": scope,
                                            "signal": field,
                                            "before": audit["round_audits"][i - 2][
                                                "best_sha256"
                                            ],
                                            "after": turn["best_sha256"],
                                            "decision": turn["decision_reason"],
                                        }
                                    )
                    events[arm].append(seen)
                first, step = audit["round_audits"][:2]
                clear = bool(
                    step["accepted"]
                    and step.get("candidate_extracted_ok")
                    and step.get("candidate_syntax_errors") == 0
                )
                passed = bool(step["accepted"] and step.get("candidate_valid"))
                assert not passed or clear
                arms[arm][key] = {
                    "syntax": first["candidate_syntax_errors"] > 0,
                    "start": first["candidate_sha256"],
                    "route": step["route"],
                    "clear": clear,
                    "passed": passed,
                    "final": bool(rec["valid"]),
                    "tokens": rec["total_output_tokens"],
                    "reason": step["decision_reason"],
                    "stop": audit["stop_reason"],
                    "state": "pass" if passed else "static" if clear else "blocked",
                    "block": step.get("block_audit") or {},
                }
    flat, staged = arms["raw_flat"], arms["staged_unclustered"]
    assert flat.keys() == staged.keys() and len(flat) == 183
    assert all(flat[k]["start"] == staged[k]["start"] for k in flat)
    syn = sorted(k for k in flat if flat[k]["syntax"])
    different, same = [], []
    for k in syn:
        a, b = flat[k]["route"], staged[k]["route"]
        changes = {name for name in a.keys() | b.keys() if a.get(name) != b.get(name)}
        assert a["route"] == b["route"] == "path_b_syntax_unblock"
        if changes == {"diagnostic_mode"}:
            same.append(k)
        else:
            assert changes == {
                "diagnostic_mode",
                "prompt_diagnostics",
                "suppressed_downstream_errors",
            }
            assert b["suppressed_downstream_errors"] > 0
            different.append(k)

    def effects(keys, metric):
        # Average paired contrasts across available models within each requirement, then across requirements.
        g = defaultdict(list)
        for k in keys:
            g[k[1]].append(staged[k][metric] - flat[k][metric])
        values = [fmean(g[s]) for s in sorted(g)]
        rng = random.Random(42)
        draws = sorted(fmean(rng.choices(values, k=len(values))) for _ in range(10000))
        return {
            "flat": sum(flat[k][metric] for k in keys),
            "staged": sum(staged[k][metric] for k in keys),
            "paired_counts": dict(
                Counter(
                    f"{int(flat[k][metric])}->{int(staged[k][metric])}" for k in keys
                )
            ),
            "equal_requirement_pp": [
                round(100 * v, 2) for v in [fmean(values), draws[249], draws[9749]]
            ],
        }

    def flow(data, keys):
        return {
            s: {
                "n": len(rows),
                "final": sum(z["final"] for z in rows),
                "failed_stop": Counter(z["stop"] for z in rows if not z["final"]),
            }
            for s in ("pass", "static", "blocked")
            for rows in [[data[k] for k in keys if data[k]["state"] == s]]
        }

    report["h1"] = {}
    for label, keys in [
        ("syntax", syn),
        ("diagnostics_changed", different),
        ("mode_only", same),
    ]:
        report["h1"][label] = dict(
            n=len(keys),
            requirements=len({k[1] for k in keys}),
            flat_flow=flow(flat, keys),
            staged_flow=flow(staged, keys),
            **{q: effects(keys, q) for q in ["clear", "passed", "final"]},
        )
    report["h1_pairs"] = [
        {
            "model": k[0].replace("__", "/"),
            "requirement": k[1],
            "changed": k in different,
            "flat": flat[k]["state"],
            "staged": staged[k]["state"],
            "flat_final": flat[k]["final"],
            "staged_final": staged[k]["final"],
        }
        for k in syn
    ]
    report["diagnostic_signals_on_failed_starts"] = {
        arm: {
            "n": len(rows),
            "path_c": len(path_c[arm]),
            "accepted_trajectory_flags": Counter(flag for row in rows for flag in row),
        }
        for arm, rows in events.items()
    }

    report["h2a"] = {}
    for arm in ["whole_file_basic", "whole_file", "block_patch"]:
        rows = arms[arm]
        assert rows.keys() == arms["block_patch"].keys() and all(
            rows[k]["start"] == arms["block_patch"][k]["start"] for k in rows
        )
        report["h2a"][arm] = {
            "n": len(rows),
            "final": sum(z["final"] for z in rows.values()),
            "mean_visible_tokens": round(fmean(z["tokens"] for z in rows.values()), 1),
            "next_reasons": Counter(z["reason"] for z in rows.values()),
        }

    def read(name):
        path = h / (name + ".json")
        report["inputs"][name] = sha(path)
        return json.loads(path.read_text(encoding="utf-8-sig"))

    bank = read("ATOMIC_OBLIGATION_BANK_12REQS")
    unblind = read("unblinding_map_completed_h3")
    ratings = [
        {v["id"]: v for v in read("ratings_" + judge)}
        for judge in ("chatgpt", "gemini")
    ]
    assert all(r.keys() == unblind.keys() for r in ratings)
    pairs = []
    for pid, v in unblind.items():
        after = v["candidate_letter"].lower()
        before = "b" if after == "a" else "a"
        ids = [ob["obligation_id"] for ob in bank[v["sample_id"]]]
        gains, losses, good, bad = [], [], [], []
        for r in ratings:
            t = r[pid]
            assert t["prompt_sha256"] == v["prompt_sha256"]
            assert ids == [o["obligation_id"] for o in t["obligations"]]

            def change(x, y, t=t, before=before, after=after):
                return {
                    o["obligation_id"]
                    for o in t["obligations"]
                    if (o[before + "_status"], o[after + "_status"]) == (x, y)
                }

            gains.append(change("missing", "covered"))
            losses.append(change("covered", "missing"))
            dims = {t[d] for d in ("elements", "relations", "constraints", "behavior")}
            bad.append(bool(dims & {before.upper(), "mixed"}))
            good.append(bool(gains[-1] or after.upper() in dims))
        accept = v["accepted"]
        pairs.append(
            {
                "pair": pid,
                "req": v["sample_id"],
                "accepted": accept,
                "n": len(ids),
                "common_gains": sorted(gains[0] & gains[1]),
                "common_losses": sorted(losses[0] & losses[1]),
                "composite": bool(accept and all(good) and not any(losses + bad)),
                "mixed_or_worse": bool(accept and all(bad)),
                "strict": bool(
                    accept and gains[0] & gains[1] and not any(losses + bad)
                ),
            }
        )

    def sensitivity(field):
        totals = [int(z[field]) for z in pairs]
        means = [fmean(z[field] for z in pairs if z["req"] == s) for s in bank]
        loro = [fmean(z[field] for z in pairs if z["req"] != s) for s in bank]
        return {
            "count": sum(totals),
            "req_equal_pct": round(100 * fmean(means), 2),
            "omit_one_req_pair_pct": [
                round(100 * v, 2) for v in (min(loro), max(loro))
            ],
        }

    report["h3"] = dict(
        bank=sum(map(len, bank.values())),
        observations=sum(z["n"] for z in pairs),
        accepted_observations=sum(z["n"] for z in pairs if z["accepted"]),
        accepted_common_gains=sum(
            len(z["common_gains"]) for z in pairs if z["accepted"]
        ),
        accepted_common_losses=sum(
            len(z["common_losses"]) for z in pairs if z["accepted"]
        ),
        **{
            field: sensitivity(field)
            for field in ("composite", "mixed_or_worse", "strict")
        },
    )
    report["h3_pairs"] = pairs
    assert (
        len(bank) == 12 and len(pairs) == 21 and sum(p["accepted"] for p in pairs) == 18
    )
    assert len(syn) == 123 and len(different) == 94
    assert len(arms["block_patch"]) == 46
    out.mkdir(parents=True, exist_ok=False)

    def write_csv(name, rows):
        with (out / name).open("x", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)

    write_csv("block_signals.csv", signals)
    write_csv("syntax_pairs.csv", report.pop("h1_pairs"))
    write_csv(
        "h3_pairs.csv",
        [
            {k: "|".join(v) if isinstance(v, list) else v for k, v in row.items()}
            for row in report.pop("h3_pairs")
        ],
    )
    write_csv(
        "requirement_items.csv",
        [
            {
                "requirement": s,
                "original_id": o["obligation_id"],
                "sentence": o["requirement_sentence"],
            }
            for s, obs in sorted(bank.items())
            for o in obs
        ],
    )
    report["n_block_signals"] = len(signals)
    (out / "checks.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        type=Path,
        required=True,
        help="New directory for the five derived review files",
    )
    main(parser.parse_args().out)
