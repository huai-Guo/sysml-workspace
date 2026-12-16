"""Development-only content review. Never load candidates in this step."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "research/results/phase3_thesis_agent"
OUT = P / "joint_review_v1"
DEV = ROOT / "research/data/processed/split1_dev_diag.jsonl"


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def requirements():
    result = {}
    for line in DEV.read_text(encoding="utf-8-sig").splitlines():
        rec = json.loads(line)
        assert rec["sample_id"].startswith("dev_")
        result[rec["sample_id"]] = rec["input"]["requirement_prompt"]
    assert len(result) == 75
    return result


# Keys are one-based data row numbers of the pinned 152-row draft.
# A typed relation, a directed edge and a conditional update each need all
# their arguments to be testable. Split independently falsifiable properties.
REPLACE = {
    6: "General connection owns a product end of multiplicity 0..*|That end permits repeated products (nonunique)",
    7: "Named-end selection owns the selection-information attribute|Its cart end has an explicit role|Its product end has a distinct explicit role",
    8: "Named cart end has multiplicity 0..1|Named product end has multiplicity 0..*|Named product end permits duplicates",
    9: "One derived single-product relationship specializes a selection relationship|Its selected-product end has multiplicity 0..1",
    10: "A distinct second derived single-product relationship specializes a selection relationship|Its selected-product end has multiplicity 0..1",
    17: "One usage is uncounted (interpretation to be adjudicated)",
    22: "Define first causal component type|Define second distinct causal component type|Define first affected component type|Define second distinct affected component type",
    24: "Instantiate first causal type as a part|Instantiate second causal type as a part|Instantiate first affected type as a part|Instantiate second affected type as a part",
    27: "Declare the occurrence|Declare the item|Declare the part|Declare the operational action",
    28: "Inline multi-causation relates occurrence and item as causes to part and action as effects",
    42: "Chassis shape is a box|Chassis length is 4800 mm|Chassis width is 1840 mm|Chassis height is 1350 mm",
    43: "Lug bolt is cylindrical|Lug bolt radius is 14 mm|Lug bolt height is 40 mm",
    44: "Wheel is cylindrical|Wheel width is 220 mm",
    47: "Bolt positions use 72-degree increments|The pattern covers a full 360-degree cycle (check how variable count is handled)",
    48: "Bolts lie on the specified 60 mm placement circle (radius or diameter unresolved)",
    50: "Instantiate vehicle|Vehicle datum uses mm|Datum origin is chassis bottom center|Datum +X points forward|Datum +Z points upward",
    51: "Chassis X translation is negative half-length|Chassis Y translation is negative half-width",
    58: "Name the requirements hierarchy HSUVRequirements",
    60: "Load has identifier UR1.1|Load is functional",
    61: "Load owns composite Passengers|Load owns composite FuelCapacity|Load owns composite Cargo",
    62: "EcoFriendliness has identifier UR1.2|EcoFriendliness is a performance requirement",
    63: "EcoFriendliness contains Emissions|Emissions uses identifier URI1.2.1",
    64: "Emissions states that the car must meet the 2010 Kyoto Accord emissions standards|Emissions is a regulatory limit",
    65: "Performance has identifier UR1.3|Performance is a performance requirement",
    66: "Performance contains Acceleration|Performance contains Braking|Performance contains Range|Performance contains Power|Performance contains FuelEconomy|FuelEconomy uses identifier UR1.3.1",
    67: "User fuel economy must strictly exceed the stated 95% threshold for cars built in 2004",
    70: "HybridSUVSpec requires Load by reference|HybridSUVSpec requires EcoFriendliness by reference|HybridSUVSpec requires Performance by reference|HybridSUVSpec requires Ergonomics by reference",
    71: "Define general occurrence type Occ|Occ contains attribute a",
    74: "Occ contains item x|Occ contains part y",
    77: "Instantiate occ of type Occ|occ owns o1 typed Occ|occ references o2 typed Occ|occ includes item z",
    78: "Define individual occurrence type Ind|Ind includes snapshot s2",
    80: "Declare individual instance ind|ind conforms to Ind|ind conforms to Occ",
    82: "ind has individual timeslice t3|t3 derives from ind itself",
    84: "Declare separate untyped occurrence o1|That o1 nests child occurrence o2",
    86: "The action uses Integer i|i starts at 0",
    87: "The action uses Boolean b",
    92: "aLoop follows the second conditional|aLoop tests i > 0 for continuation|aLoop decrements i by 1 per iteration|aLoop exits when b becomes true",
    93: "A while-loop follows aLoop|The while-loop repeats while i > 0|Its body decrements i by 1",
    94: "An unconditional loop follows the while-loop|Its body decrements i by 1|That loop exits when b holds",
    95: "A final for-loop follows the unconditional loop|Loop variable n is Integer|n iterates in order over 1, 2, 3|Each iteration assigns i := i * n",
    97: "Define item type PwrCmd|PwrCmd contains integer pwrLevel",
    98: "Transport2 tracks startTime|Transport2 has duration elapseTime|Transport2 outputs pwrCmd typed PwrCmd",
    100: "Transport2 defines overall portionOfLife timeslice|At its start elapseTime = 0 s|At its start pwrCmd.pwrLevel = 0",
    101: "At portionOfLife done elapseTime = 2 s|At portionOfLife done pwrCmd.pwrLevel = 1",
    102: "Define intermediate transportPeriod timeslice|At transportPeriod start elapseTime = 1 s|At transportPeriod done elapseTime = 1.5 s",
    104: "|".join(
        "Define component type " + s
        for s in (
            "Vehicle",
            "Chassis Assembly",
            "Wheel",
            "LugBolt",
            "RollBar",
            "Engine",
            "Cylinder",
        )
    ),
    105: "HeavyRollBar specializes RollBar|LightRollBar specializes RollBar",
    114: "Variant 1 chs.rb is LightRollBar|Variant 1 chs.rb multiplicity is 0..1",
    120: "Reusable monitoring operation|Reusable critical activity operation|Reusable timeout wait operation",
    122: "First branch performs monitoring|First branch performs the critical activity",
    125: "Completion branch leads directly to shared stop|Timeout branch leads directly to the same stop",
    127: "Normal completion first stops remaining concurrent work|Timeout first stops remaining concurrent work",
    129: "Define processor component|Processor owns internal process action",
    131: "Define terminateProcessing|terminateProcessing accepts a target processor as input",
    132: "terminateProcessing terminates the target processor's referenced workflow",
    133: "terminateProcessing terminates the target processor itself|Processor termination halts its internal processing",
    135: "Mower contains engine|Engine mass is 190",
    136: "Mower contains blade|Blade diameter is 24|Blade mass is 5",
    137: "Mower contains deck|Deck is blue|Deck mass is 50",
    140: "Each wheel contains rim|Rim diameter is 5|Rim width is 2|Rim mass is 4",
    141: "Each wheel contains tire|Tire tread is standard|Tire mass is 5",
    145: "Each wheel has a pin mounting to deck|Mounts use four pins (count scope requires review)",
    146: "cutgrass starts engine|cutgrass pushes mower|cutgrass shuts off mower|The three steps occur in that order",
    147: "Engine material is iron|Engine minimum operating temperature is 0",
    148: "Engine contains piston|Piston diameter is 1|Piston mass is 3|Engine contains connecting rod|Engine contains crankshaft|Crankshaft mass is 5|Engine contains crankshaft bearing|Bearing mass is 2|Engine contains engine block|Engine block mass is 6",
    149: "|".join(
        "Directional connector from "
        + x
        + " output force port to "
        + y
        + " input force port"
        for x, y in zip(
            ["piston", "connecting rod", "crankshaft", "bearing", "engine block"],
            ["connecting rod", "crankshaft", "bearing", "engine block", "piston"],
        )
    ),
    150: "Connecting rod offers two bolt variants|Steel variant length is 2|Aluminum variant length is 2",
    151: "One bolt variant is steel|Steel variant mass is 2.5",
    152: "A distinct bolt variant is aluminum|Aluminum variant mass is 2.0",
}

NOTES = {
    5: "总述明确 owned ends，连同 OB_01 回查端点归属。",
    6: "总述中的 owned ends 不可漏。允许重复与数量下界独立。",
    9: "未指定两种派生与两种基类的一一对应，不按书写顺序绑定。",
    10: "核对两个派生确实不同。未明示必须继承具名端版本。",
    14: "按是否有显式端计数区分两条使用，不按输出顺序。",
    17: "uncounted 与默认重数并非同义，先裁决可接受表示。",
    25: "必须证明多因果角色，四个实体同时出现不充分。",
    26: "普通四元连接不能单独证明因果，核查角色或元数据。",
    40: "两个原因共同作用是一个关系，不能拆成两条独立充分原因。",
    47: "1 至 5 与等间隔铺满一周有张力。保留总述对参数化约束的要求。",
    48: "原句没有 radius 一词，不能预先排除直径解释。",
    50: "回查总述嵌套坐标变换。只有注释时不能证明变换已生效。",
    57: "不能默认正负旋转等价，须查坐标系及其作用于非对称部件的结果。",
    58: "要求命名层次，未指定必须使用 package。",
    63: "不得静默把 URI1.2.1 改成 UR1.2.1。",
    67: "保留 user、95%、2004 和严格大于，明确写成大于等于须判违背。",
    82: "仅同类型不足以证明从 ind 自身派生。",
    86: "operating on 并不强制所有权。",
    87: "operating on 并不强制所有权。",
    116: "每轮恰六只在四轮、每轮至少六、无重复计数的前提下可推出总量。",
    127: "派生行为另作交叉检查，避免与停止目标及边重复计分。",
    133: "停止内部处理属于后果，独立核验、避免重复计分。",
    145: "需先确定四销总数还是逐轮计数，不能按四条普通边直接通过。",
    149: "每条边须同时具有方向、端点和力端口匹配。全环闭合为派生检查。",
}
HOLD = {(17, 1), (47, 2), (48, 1), (145, 2)}
CHECK = {(127, 1), (127, 2), (133, 2)}
EXTRA = {
    ("dev_src04_018", "OB_01"): [
        "Use nested coordinate-frame transformations",
        "Use parametric bolt-pattern constraints",
    ],
    ("dev_src04_007", "OB_01"): [
        "Verify ownership of ends in both selection definitions"
    ],
}


def main():
    req = requirements()
    base = P / "b1_obligations_v2"
    draft = base / "obligations_v2.csv"
    assert (
        digest(draft)
        == "8ddfa2e1728c447b339d1fd19748aa30d7603021c254db36cbf3d372f66960cc"
    )
    rows = read(draft)
    mapping = read(base / "obligations_v2_id_mapping.csv")
    old = read(P / "two_track_review/evidence/requirement_items.csv")
    keys = {t["requirement"] for t in old}
    assert len(keys) == 12 and len(rows) == 152 and len(old) == len(mapping) == 69
    for k in sorted(keys):
        joined = " ".join(x["sentence"] for x in old if x["requirement"] == k)
        assert joined.split() == req[k].split()
    ids = {x["new_id"] for x in rows}
    assert len(ids) == len(rows)
    revised, decisions, overview = [], [], []
    for i, x in enumerate(rows, 1):
        k, uid = x["requirement"], x["new_id"]
        assert x["source_sentence"] in req[k]
        assert all(
            dep in ids and dep.startswith(k + ":")
            for dep in x["depends_on"].split("|")
            if dep
        )
        claims = REPLACE.get(i, x["atomic_claim"]).split("|")
        action = (
            "split"
            if len(claims) > 1
            else "revise"
            if i in REPLACE
            else "qualify"
            if i in NOTES
            else "retain"
        )
        decisions.append(
            {
                "row": i,
                "parent": uid,
                "original_claim": x["atomic_claim"],
                "action": action,
                "n": len(claims),
                "note": NOTES.get(i, ""),
            }
        )
        for j, claim in enumerate(claims, 1):
            status = (
                "hold"
                if (i, j) in HOLD
                else "cross_check"
                if (i, j) in CHECK
                else "proposed"
            )
            revised.append(
                {
                    "requirement": k,
                    "parent": uid,
                    "review_id": f"{uid}.{j}",
                    "source": x["source_sentence"],
                    "claim": claim,
                    "status": status,
                    "note": NOTES.get(i, ""),
                }
            )
    for t, x in zip(old, mapping):
        k, oid = t["requirement"], t["original_id"]
        assert (k, oid, t["sentence"]) == (
            x["requirement"],
            x["original_id"],
            x["source_sentence"],
        )
        children = [
            u for u in rows if u["requirement"] == k and u["original_id"] == oid
        ]
        assert len(children) == int(x["n_atomic_obligations"])
        if not children:
            checks = EXTRA.get((k, oid), [])
            overview.append(
                {
                    "requirement": k,
                    "original_id": oid,
                    "sentence": t["sentence"],
                    "covers": x["covered_by_note"],
                    "extra_checks": " | ".join(checks),
                }
            )
    assert len(overview) == 11
    write(OUT / "b1_decisions.csv", decisions)
    write(OUT / "b1_review_draft.csv", revised)
    write(OUT / "b1_overview.csv", overview)
    print(len(revised), digest(OUT / "b1_review_draft.csv"))


if __name__ == "__main__":
    main()
