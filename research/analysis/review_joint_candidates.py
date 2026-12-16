"""Reconstruct development candidates. Do not import any reference scores."""

from __future__ import annotations

import difflib
import hashlib
import json
import re
import tarfile
from collections import Counter

from research.analysis.review_joint_bank import (
    OUT,
    P,
    digest,
    read,
    requirements,
    write,
)

ARCHIVE = P.parent / "archives/stage_c_controlled_v2_raw.tar.xz"
EXPECTED = "b7a10eda939ea7690fc4802532f140a92db6d5d1dabf8a9acbc2694156ed4592"


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def load():
    assert hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() == EXPECTED
    docs, traces = {}, {}
    with tarfile.open(ARCHIVE, "r|xz") as tar:
        for m in tar:
            if not m.name.endswith("/thesis_agent.jsonl"):
                continue
            _, study, arm, _, _ = m.name.split("/")
            if study not in ("h1_staged_diagnostics", "h2a_patch_protocol"):
                continue
            for line in tar.extractfile(m):
                r = json.loads(line)
                key = (study, arm, r["model"], r["sample_id"])
                assert key not in traces and key[-1].startswith("dev_")
                steps = []
                for x in r["agent_audit"]["round_audits"]:
                    code = x.get("candidate_source") or ""
                    h = x.get("candidate_sha256")
                    if h:
                        assert sha(code) == h
                        docs[h] = code
                    steps.append(
                        {
                            k: x.get(k)
                            for k in (
                                "round",
                                "candidate_sha256",
                                "best_sha256",
                                "candidate_valid",
                                "accepted",
                                "decision_reason",
                                "candidate_diagnostics",
                                "http_attempts",
                            )
                        }
                    )
                traces[key] = steps
    return docs, traces


def changes(before, after):
    left, right = before.splitlines(), after.splitlines()
    for op, i, j, u, v in difflib.SequenceMatcher(
        None, left, right, autojunk=False
    ).get_opcodes():
        if op != "equal":
            yield i + 1, j, u + 1, v, left[i:j], right[u:v]


def inputs():
    one = [
        x
        for x in read(P / "a1_defect_evolution/defect_transitions_dedup_183.csv")
        if x["decision"] == "compiled_valid"
        and x["declaration_fate"] == "block_to_semicolon_body_stripped"
    ]
    two = read(P / "a2_mechanism_audit/acceptance_disagreements.csv")
    joint = read(P / "c1_joint_outcomes/joint_outcomes_trajectory_138.csv")
    assert (len(one), len(two), len(joint)) == (11, 50, 138)
    return one, two, joint


# Analyst notes concern particular textual witnesses, not validity of the model.
A1 = {
    4: (
        "exactly one presidentOfUS",
        "alternative",
        "L154 单值 presidentOfUS，L161–163 断言，L202 satisfy 仍指向 unitedStates。",
    ),
    5: (
        "at least 35 years",
        "alternative",
        "L44–48 的 >=，L149 的 35，L165–168 连接年龄与阈值，L201 satisfy 仍在。",
    ),
    8: (
        "binding its subject parameter directly to concrete instance vv",
        "alternative",
        "L79–83 analysisPlan 的 subject v = vv 及 perform 均在，L85 有 satisfy。另查 AnalysisPlan 类型改变。",
    ),
    12: (
        "numerical attribute x initialized to 1",
        "unknown",
        "L22、58、81 有各自的 x=1，系统与动作共享同一 x 的证据消失。",
    ),
    13: (
        "numerical attribute x initialized to 1",
        "unknown",
        "L22、56、115 仍初值相同，L117 不再显式绑定到系统 x。",
    ),
    14: (
        "numerical attribute x initialized to 1",
        "unknown",
        "L56 与 L115 初值相同，L119 状态控制与系统 x 是否同源仍待核。",
    ),
    19: (
        "integer attribute n set to 5",
        "alternative",
        "L11 Assembly 已绑定 n=5，L26–32 的 e/f/g 引用 n，L43 实例仍有该类型。",
    ),
    21: (
        "matching torque actions",
        "unknown",
        "L132–135 仍有基类输入，L420–427 有具体选择，重定义后实参是否传播待查。",
    ),
    22: (
        "matching torque actions",
        "unknown",
        "L133–136 基类输入、L421–428 变体选择仍在，未证明实参传播。",
    ),
    23: (
        "corresponding torque actions",
        "unknown",
        "L132–135 与 L336–354 保留基类绑定与重定义，未证明上层实参等价。",
    ),
    24: (
        "corresponding torque actions",
        "unknown",
        "L133–136 与 L337–355 有重定义链。需查端口与缸径的关联及继承后的实际输入。",
    ),
}

# Disagreement number -> focus after comparing the actual before and candidate.
NOTES = [
    (
        (1, 2, 3, 4),
        "alternative",
        "inletGas 内 density、specificGasConstant、temperature 改为 bind。回查方程是否生效。",
    ),
    (
        (5,),
        "unknown",
        "ServiceDefinition 和 PublicKey 改为属性定义，检查使用和端口类型。",
    ),
    (
        (6, 7, 9, 10),
        "risk",
        "selectionInfo 由属性改为 item，检查 owned attribute 要求。",
    ),
    ((8,), "unknown", "改动 SelectionInformation 定义和端点重定义，复查客户两条使用。"),
    ((11,), "unknown", "多因果端点改用引用，检查两个原因与两个结果是否仍在同一连接。"),
    (
        (12, 13, 14),
        "risk",
        "Causality 导入换成本地同名类型，单凭名字不能推出联合原因。",
    ),
    ((15, 16), "alternative", "以绑定替代重定义，候选仍需核查坐标原有固定值冲突。"),
    (
        (17, 18),
        "alternative",
        "mm 与 expectedZ_mm=80 在定义层仍在。标签变化与约束有效性分开核。",
    ),
    ((19,), "unknown", "Person 和 asPresident 之间改用 subsets，核查时间片范围。"),
    ((20,), "unknown", "添加 RequirementDerivation 导入，仍需检查端点。"),
    (
        (21,),
        "alternative",
        "两条二元使用改为一条有三个端点的 req1Derivation，核查端点绑定。",
    ),
    ((22,), "risk", "将 objective 移至嵌套 verification def，复查上层是否实际使用。"),
    ((23,), "risk", "三端映射改为多条二元连接，检查共同参与性。"),
    (
        (24, 25, 27, 28, 29, 30, 31),
        "alternative",
        "x1 改写成 ref timeslice x1，名称仍在。需另核所有权、端口与 y 的重定义。",
    ),
    ((26,), "unknown", "限定名书写变化，复查 y 的多重继承与覆盖关系。"),
    (
        (32, 33, 34, 35),
        "risk",
        "流目标由 a1.aa.receiver 改为 a1.aa，原文指名 receiver。",
    ),
    ((36, 37), "unknown", "S.S1 改为 S1，复查嵌套状态的实际解析目标。"),
    (
        (38, 39, 40),
        "risk",
        "复查 evaluationFunction 是否仍为 override，独立 calc 或同名不充分。",
    ),
    ((41,), "unknown", "改以 self 限定 pwrCmd，复查连接端点。"),
    (
        (42, 43, 44, 45),
        "mixed",
        "550 和 32 在定义端仍在，共享系数的显式输入绑定消失。值相同不足以证明耦合。",
    ),
    ((46,), "unknown", "重定义处去掉实参，需验证继承绑定与扭矩动作的实际关联。"),
    (
        (47,),
        "risk",
        "isBase 与 dimensionSymbol 是新字段，须核实消费方仍引用的 isBaseQuantity 和 dimension。",
    ),
    ((48,), "risk", "断言要求 isBaseQuantity 为真而上层固定为假，查约束可满足性。"),
    ((49,), "unknown", "消息端点改为限定名，核查证书及父母关联。"),
    ((50,), "risk", "移除输入和回复的边界流，核查外部消息是否仍能到达处理链。"),
]


def replay_without_member(docs, trace, n, row):
    """Compare removing only the veto with removing both uses of this signal."""
    from research.analysis.analyze_a2_mechanisms import make_val
    from research.thesis_agent.scope_guard import (
        _package_sha256_map,
        build_candidate_snapshot,
        diagnostic_identity_counter,
        target_progress,
    )

    hashes = [trace[n - 2]["best_sha256"], trace[n - 1]["candidate_sha256"]]
    assert all(
        h.startswith(row[f + "_sha256"])
        for h, f in zip(hashes, ("before", "candidate"))
    )
    snaps = []
    for h, turn in zip(
        hashes,
        (
            next(
                s
                for s in reversed(trace[: n - 1])
                if s["candidate_sha256"] == hashes[0]
            ),
            trace[n - 1],
        ),
    ):
        snaps.append(
            build_candidate_snapshot(
                round_idx=turn["round"],
                source=docs[h],
                extracted_ok=True,
                truncated=False,
                val_result=make_val(False, turn["candidate_diagnostics"] or []),
            )
        )
    ev = target_progress(*snaps)
    for key in ("resolved", "new_in_edits", "targets", "unmatched"):
        assert ev[key] == int(row[key]), (
            row["disagreement_id"],
            key,
            ev[key],
            row[key],
        )
    assert ev["member_loss_in_edits"] == json.loads(row["member_loss_in_edits"])
    scopes = [set(s.block_sha256) | set(_package_sha256_map(s.source)) for s in snaps]
    before, after = (
        diagnostic_identity_counter(s.source, s.diagnostics) for s in snaps
    )
    raw = sum(
        count
        for k, count in (before - after).items()
        if k[0] != "syntax" and any(k[1:4]) and k[4] in scopes[0] & scopes[1]
    )
    return {
        "before": hashes[0],
        "candidate": hashes[1],
        "resolved_before_discount": raw,
        "accept_drop_veto": bool(ev["resolved"] and not ev["new_in_edits"]),
        "accept_drop_both": bool(raw and not ev["new_in_edits"]),
    }


def static_review(docs, traces, one, two, req):
    first, second = [], []
    for x in one:
        i = int(x["group_id"][-3:])
        phrase, status, note = A1[i]
        assert phrase in req[x["requirement"]]
        arm, r = x["arm_backrefs"].split(":r")
        trace = traces["h1_staged_diagnostics", arm, x["model"], x["requirement"]]
        assert trace[int(r) - 2]["best_sha256"] == x["before_sha256"]
        assert (
            trace[int(r) - 1]["candidate_sha256"]
            == trace[-1]["best_sha256"]
            == x["after_sha256"]
        )
        assert trace[int(r) - 1]["accepted"] and trace[int(r) - 1]["candidate_valid"]

        def extract(which):
            a, b = map(int, re.findall(r"\d+", x[which + "_lines"]))
            return " ".join(
                t.strip() for t in docs[x[which + "_sha256"]].splitlines()[a - 1 : b]
            )

        first.append(
            {
                "group": x["group_id"],
                "requirement": x["requirement"],
                "phrase": phrase,
                "before": x["before_sha256"],
                "after": x["after_sha256"],
                "old": extract("before"),
                "kept": extract("after"),
                "source_status": status,
                "reason": note,
                "independent_human": "pending",
            }
        )
    for t in two:
        i = int(t["disagreement_id"][-3:])
        ((status, note),) = [(s, z) for group, s, z in NOTES if i in group]
        results = []
        for ref in t["arm_backrefs"].split("|"):
            tag, r = ref.split(":r")
            trace = traces[(*tag.split("/"), t["model"], t["requirement"])]
            results.append(replay_without_member(docs, trace, int(r), t))
        assert len(results) == int(t["row_count"]) and all(
            x == results[0] for x in results
        )
        ev = results[0]
        if i in (24, 25, 27, 28, 29, 30, 31):
            assert "ref timeslice x1;" in docs[ev["candidate"]]
        second.append(
            dict(
                pair=t["disagreement_id"],
                requirement=t["requirement"],
                arms=t["arm_backrefs"],
                **ev,
                trigger=t["trigger_combination"],
                resolved=t["resolved"],
                new_local=t["new_in_edits"],
                source_status=status,
                note=note,
                independent_human="pending",
            )
        )
    write(OUT / "a1_binding_review.csv", first)
    write(OUT / "a2_rule_replay.csv", second)
    return first, second


# One selected textual check per shared start. "*" is common to all compiling
# arms not otherwise listed. Do not infer a whole-requirement score.
FOCUS = {
    1: (
        "initial and final stages",
        "",
        "stageGasOut|self.initialStage",
        "*U",
        "核对阶段间有流和受控先后两个条件。",
    ),
    2: (
        "echo behavior action",
        "",
        "echoBehavior",
        "*E",
        "EchoAction 使用仍在，形参改名不足以判定功能删除。",
    ),
    3: ("port 6565", "", "6565", "*E", "生产者端口值仍在，另查载荷类型变化。"),
    4: (
        "owned selection-information attribute",
        "03a.1",
        "selectionInformation :",
        "*R",
        "一般连接由 attribute 改为 item，绑定仍在但构造种类已变。",
    ),
    9: (
        "probability as 0.1",
        "05d.1",
        "itemToAction|probability =",
        "*E",
        "itemToAction 上的概率仍为 0.1，四元因果端另核。",
    ),
    10: (
        "jointly act as causes",
        "06a.1",
        "batteryDepletion, battery",
        "*E",
        "两个原因与设备失效同处一个多端连接，检查是否具有因果语义。",
    ),
    11: (
        "jointly act as causes",
        "06a.1",
        "batteryDepletion, battery",
        "*U",
        "内建因果导入换成自定义连接，端点同现不足以证明语义。",
    ),
    12: (
        "linked by succession flows",
        "",
        "flow of OnOffCommand|flow of Light|flow from userSendsCommand|flow from flashlightProducesDirectedLight",
        "*E CR",
        "首稿也是普通 flow。A/B 补出 succession flow，C 未补出，不能判作删除。",
    ),
    13: ("175, 0, -1", "", "175.0", "*E", "检查切削位置 X，未覆盖全部几何约束。"),
    14: (
        "front at x=1670",
        "04d.1",
        "1670",
        "*U",
        "数值仍在，去掉重定义标记后是否作用于目标变换待查。",
    ),
    15: ("front at x=1670", "04d.1", "frontAxleX", "*E", "前轴值与两个使用点仍在。"),
    16: (
        "2500 kg",
        "",
        "2500|actualMass <=|maxMass =",
        "*E",
        "A 保留定义处上限，B/C 由实参传入。检查两个位置。",
    ),
    17: (
        "bind its explanation field",
        "",
        "explanation =",
        "*E",
        "explanation 指向分析实例。",
    ),
    18: (
        "return value named selectedEngine",
        "",
        "return .*selectedEngine",
        "*E",
        "显式返回声明仍在。",
    ),
    19: (
        "by reference",
        "06b.1",
        "requirement load|satisfy HybridSUVSpec.load",
        "*U",
        "组内嵌套声明与组外 satisfy 能否满足按引用强制要求待核。",
    ),
    25: (
        "endpoint-qualified bindings",
        "",
        "logicalEnd references|physicalEnd references",
        "*E",
        "allocation2 指名两端与 l、p。",
    ),
    26: (
        "endpoint-qualified bindings",
        "",
        "allocation2|end logicalEnd : Logical =|end physicalEnd : Physical =",
        "*R",
        "改为 allocate l to p，显式端名证据消失。",
    ),
    27: (
        "self-directed message transfer on p",
        "",
        "flow selfMessage",
        "*U",
        "端点改为 p 内两个子元素，需明确自指的主体和粒度。",
    ),
    28: (
        "four-way bus connection",
        "",
        "connection bus|busEnd[34]",
        "*U",
        "两个端在 connect，两个在体内，查四端同属关系。",
    ),
    29: (
        "subcomponent c refines b.f",
        "",
        "part c :",
        "*U CR",
        "A 为 subsets，B 保留限定重定义，C 无显式 b.f 联系。",
    ),
    30: (
        "individual sub-action a",
        "",
        "individual action a : IA2",
        "*E",
        "IA2 仍有 individual 子动作。",
    ),
    31: (
        "integer attribute n set to 5",
        "",
        "n : Integer = 5",
        "*E",
        "类型层 n=5 仍在，B 对应 A1G_019。",
    ),
    32: (
        "derived from ind itself",
        "05c.2",
        "timeslice t3",
        "*U",
        "t3 : Ind 只有类型证据，查嵌套是否隐含自派生。",
    ),
    33: (
        "derived from ind itself",
        "05c.2",
        "timeslice t3",
        "*E",
        "三个版本均有 :> ind，另核 individual 及类型。",
    ),
    34: (
        "derived from ind itself",
        "05c.2",
        "timeslice t3",
        "*U",
        "t3 : Ind 未显式指向实例 ind，核查隐含派生。",
    ),
    35: (
        "overriding B_b, B_c, B_x",
        "",
        "in ref y",
        "*R",
        "A 保留输入类型，但三个显式重定义消失。",
    ),
    36: (
        "S3a, transitioning to S1",
        "",
        "first S2.S3.S3a|then S1",
        "*E",
        "限定源状态与目标仍在。",
    ),
    37: (
        "overrides the evaluationFunction",
        "",
        "evaluationFunction|scoringFunction",
        "*R",
        "另声明 scoringFunction，未见评价函数的显式覆盖。",
    ),
    38: (
        "including both u and system.uc1",
        "",
        "include u;|include .*uc1",
        "*R BE",
        "B 显式指向 system.uc1，A/C 引入同名局部用例。",
    ),
    39: ("optional rendering r1", "", "rendering r1", "*E", "仍见 R[0..1]。"),
    40: (
        "twice the numeric value",
        "05b.1",
        "pwrLevel == 2",
        "*E",
        "A 移入输出端口路径，倍数表达仍在。",
    ),
    41: (
        "across all four wheels to 24",
        "05c.1",
        "w : Wheel|lb : LugBolt|size[(][)] == 24",
        "*E",
        "变体 1 中四轮各六，需确认重定义生效及计数无重叠。",
    ),
    43: (
        "competency type Press",
        "",
        "competencyType .*Press",
        "*E",
        "A/C 保留类型级绑定，B 实例仍有覆盖。",
    ),
    44: (
        "data flows linking each step",
        "",
        "flow of ParsedMessage|flow of Thought",
        "*E",
        "两条具名流虽改匿名，源和目的地仍在。",
    ),
    45: (
        "individual enterprises",
        "",
        "part enterprise_alpha|part enterprise_beta",
        "*U",
        "检查显式 individual 限定及所属关系，不能仅凭名称认定身份。",
    ),
    46: (
        "incoming and outgoing data elements",
        "",
        "incomingData|outgoingData",
        "*U CE",
        "A/B 改用 String，C 仍使用 DataElement。检查书面要求对类型的约束。",
    ),
}
LABEL = {"E": "witness", "U": "unknown", "R": "risk"}


def locate(code, pattern):
    # Keep line numbers; ignore comments and match only nonblank source lines.
    code = re.sub(r"/\*.*?\*/", lambda m: "\n" * m[0].count("\n"), code, flags=re.DOTALL)
    return " | ".join(
        f"L{i} {line.strip()}"
        for i, line in enumerate(code.splitlines(), 1)
        if re.search(pattern, line.split("//")[0])
    )


def joint_review(docs, traces, joint, req):
    bank = read(OUT / "b1_review_draft.csv")
    index = {x["review_id"]: x["claim"] for x in bank}
    by_req = Counter(x["requirement"] for x in bank)
    result = []
    for t in joint:
        i = int(t["start_id"][-2:])
        k = t["requirement"]
        trace = traces["h2a_patch_protocol", t["arm"], t["model"], k]
        first, last = trace[0]["candidate_sha256"], trace[-1]["best_sha256"]
        assert first.startswith(t["start_sha256"]) and last.startswith(
            t["final_retained_sha256"]
        )
        assert t["r2_plannable"] == "True"
        arm = t["arm_label"][0]
        valid = t["final_valid"] == "True"
        assert valid == bool(
            next(
                x["candidate_valid"]
                for x in reversed(trace)
                if x["candidate_sha256"] == last
            )
        )
        phrase = uid = pre = post = note = ""
        status = "compile_failed"
        if valid:
            phrase, oid, pattern, choices, note = FOCUS[i]
            assert phrase in req[k], (i, phrase)
            if oid:
                uid = k + ":OB_" + oid
                assert uid in index and phrase in next(
                    x["source"] for x in bank if x["review_id"] == uid
                )
            opts = dict(choices.split())
            status = LABEL[opts.get(arm, opts["*"])]
            pre, post = locate(docs[first], pattern), locate(docs[last], pattern)
            assert post, (i, arm, pattern)
        result.append(
            {
                "start": t["start_id"],
                "requirement": k,
                "model": t["model"],
                "arm": arm,
                "before": first,
                "retained": last,
                "valid": valid,
                "member_alert": t["cumulative_member_loss_flag"]
                if valid
                else "not_evaluated",
                "steps": "|".join(
                    f"{x['round']}:{x['decision_reason']}" for x in trace[1:]
                ),
                "in_bank": bool(by_req[k]),
                "review_id": uid,
                "phrase": phrase,
                "before_hits": pre,
                "after_hits": post,
                "focus": status,
                "note": note,
                "human": "pending",
            }
        )
    assert len({(x["start"], x["arm"]) for x in result}) == 138
    write(OUT / "c1_focus.csv", result)
    return result


def main():
    assert (
        digest(OUT / "b1_review_draft.csv")
        == "14625de1635e6e7d1a16bf74612d2889c321b131c3b9d4afce897e28ce37687d"
    )
    docs, traces = load()
    req = requirements()
    one, two, joint = inputs()
    first, second = static_review(docs, traces, one, two, req)
    results = joint_review(docs, traces, joint, req)
    print(Counter(t["source_status"] for t in first))
    print(Counter((t["accept_drop_veto"], t["accept_drop_both"]) for t in second))
    print(Counter((t["arm"], t["focus"]) for t in results))
    print(Counter((t["member_alert"], t["focus"]) for t in results))
    print(Counter((t["in_bank"], t["focus"]) for t in results))


if __name__ == "__main__":
    main()
