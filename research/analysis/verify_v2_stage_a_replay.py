"""
Stage A offline verification & reproducible replay report (`THESIS_AGENT_V2_DESIGN.md` Section 5).

Verifies on `split1_dev_diag` (strictly dev-diag only, 0 external API calls):
  1. All 1,024 historical adjacent GCR predecessor states through v2 M3/M4/M5:
       - Path A / B / C distribution
       - M4 `plan_status` breakdown (`scoped_patch_ready`, `scoped_compatible_only`,
         `fallback_ambiguous_scope` [retained], `fallback_unscoped`)
       - Interval partition invariant (`writable` and `protected` strictly disjoint and cover `[0, len(source))`)
       - Parent-child conflict resolution audit
       - Diagnostic clustering compression ratio on Path B and Path C
       - Full sequential layer-by-layer accounting + isolated Layer-3 content-guard check on all 238
         transitions becoming valid
  2. M1 Okapi BM25 (`okapi_bm25_v1`) ranking audit separating:
       - Verbatim diagnostics actually observed in `split1_dev_diag` raw baselines
       - Constructed diagnostic probes (explicitly labeled)
       - Empirical joint `(requirement_prompt + observed_diagnostic)` ranking on actual failed rounds
         where the misaligned verbatim diagnostics occurred
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from itertools import pairwise
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "src"))
sys.path.insert(0, str(ROOT / "research" / "analysis"))
sys.path.insert(0, str(ROOT))

from rq1_common import OUT, load_inputs
from sysml_workspace.parser.contracts import SysMLDiagnostic, SysMLValidationResult

from research.thesis_agent.config import ThesisAgentConfig
from research.thesis_agent.pool0_retriever import (
    INDEX_VERSION,
    load_pool0_cards,
    score_pool0_cards_bm25,
)
from research.thesis_agent.scope_guard import (
    build_candidate_snapshot,
    compute_repair_route_and_scope,
    evaluate_candidate_acceptance,
)

# Real top RQ1 Pilot 0.63.1 diagnostic probes (verified below against actual raw baseline messages)
RQ1_DIAGNOSTIC_PROBES: list[dict[str, Any]] = [
    {
        "label": "attribute_typing",
        "message": "An attribute must be typed by attribute definitions.",
        "expected_any": {"pool0_card_04", "pool0_card_03"},
    },
    {
        "label": "usage_typing_generic",
        "message": "A usage must be typed by definitions.",
        "expected_any": {"pool0_card_01", "pool0_card_02", "pool0_card_03"},
    },
    {
        "label": "occurrence_part_typing",
        "message": "An occurrence, item or part must be typed by occurrence definitions.",
        "expected_any": {"pool0_card_01", "pool0_card_02", "pool0_card_05"},
    },
    {
        "label": "flow_end_dot_notation",
        "message": "Cannot identify flow end (use dot notation)",
        "expected_any": {"pool0_card_08", "pool0_card_09"},
    },
    {
        "label": "flow_usage_typing",
        "message": "A flow usage must be typed by flow definitions.",
        "expected_any": {"pool0_card_08", "pool0_card_09"},
    },
    {
        "label": "connection_two_related_elements",
        "message": "Must have at least two related elements",
        "expected_any": {"pool0_card_06", "pool0_card_07"},
    },
    {
        "label": "invoke_behavior_feature",
        "message": "Must invoke a behavior or a behavioral feature",
        "expected_any": {"pool0_card_09", "pool0_card_11", "pool0_card_12"},
    },
    {
        "label": "binding_feature_override",
        "message": "Cannot override a binding feature value",
        "expected_any": {"pool0_card_07", "pool0_card_11", "pool0_card_03"},
    },
    {
        "label": "redefining_feature_constant",
        "message": "Subsetting/redefining feature must be constant if subsetted/redefined feature is constant",
        "expected_any": {"pool0_card_03"},
    },
    {
        "label": "port_conjugated_interface",
        "message": "Port conjugation mismatch on interface connection end.",
        "expected_any": {"pool0_card_05", "pool0_card_06"},
    },
    {
        "label": "state_transition_trigger",
        "message": "Invalid state transition accept trigger or guard expression.",
        "expected_any": {"pool0_card_12", "pool0_card_13"},
    },
    {
        "label": "constraint_requirement_assertion",
        "message": "Constraint expression inside requirement must evaluate to Boolean.",
        "expected_any": {"pool0_card_14", "pool0_card_16"},
    },
]


def _round_to_val_result(rd: dict[str, Any]) -> SysMLValidationResult | None:
    src = rd.get("source") or ""
    if not src.strip():
        return None
    diags = tuple(
        SysMLDiagnostic(
            severity=str(d.get("severity") or "error"),
            kind=str(d.get("kind") or "semantic"),
            message=str(d.get("message") or ""),
            line=d.get("line"),
            column=d.get("column"),
            offset=d.get("offset"),
            length=d.get("length"),
            code=d.get("code"),
        )
        for d in (rd.get("diagnostics") or [])
    )
    return SysMLValidationResult(
        valid=bool(rd.get("valid")),
        diagnostics=diags,
        semantic_model=rd.get("semantic_model"),
        partial_model=rd.get("partial_model"),
        source_sha256=hashlib.sha256(src.encode("utf-8")).hexdigest(),
    )


def _check_interval_partition(source_len: int, writable: list[tuple[int, int]], protected: list[tuple[int, int]]) -> bool:
    combined = sorted([(a, b, "w") for a, b in writable] + [(a, b, "p") for a, b in protected])
    if source_len == 0:
        return not combined
    cursor = 0
    for a, b, _ in combined:
        if a != cursor or b < a:
            return False
        cursor = b
    return cursor == source_len


def main() -> int:
    rows, refs, input_hashes = load_inputs()
    cfg = ThesisAgentConfig()
    gcr_rows = [r for r in rows if r["baseline"] == "vanilla_gcr"]

    # Collect verbatim raw diagnostic messages observed across all 28 dev_diag baselines
    observed_msg_counts: Counter[str] = Counter()
    failed_rounds_by_msg: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        sid = row["sample_id"]
        for rd in row.get("rounds") or []:
            seen_in_round: set[str] = set()
            for d in rd.get("diagnostics") or []:
                if str(d.get("severity") or "error") != "error":
                    continue
                msg = str(d.get("message") or "").strip()
                observed_msg_counts[msg] += 1
                if not rd.get("valid") and msg not in seen_in_round:
                    seen_in_round.add(msg)
                    failed_rounds_by_msg.setdefault(msg, []).append(
                        {"model": row["model"], "baseline": row["baseline"], "sample_id": sid, "round": rd["round"]}
                    )

    route_counts: Counter[str] = Counter()
    plan_status_counts: Counter[str] = Counter()
    fallback_reasons: Counter[str] = Counter()
    interval_invariant_failures = 0
    contradictory_lock_failures = 0
    child_in_locked_parent_patchable = 0
    parent_with_locked_descendant_compat = 0
    duplicate_block_states = 0
    total_predecessors = 0

    raw_error_sum_b = 0
    cluster_sum_b = 0
    raw_error_sum_c = 0
    cluster_sum_c = 0

    # Layer-by-layer accounting on all 238 transitions becoming valid (full sequential pipeline + isolated Layer 3)
    became_valid_total = 0
    seq_outcomes: Counter[str] = Counter()
    seq_layer1_rejected: list[dict[str, Any]] = []
    seq_layer3_reached = 0
    seq_layer3_rejected: list[dict[str, Any]] = []
    isolated_layer3_hits: list[dict[str, Any]] = []
    isolated_layer3_triggers: Counter[str] = Counter()

    for row in gcr_rows:
        rounds = row.get("rounds") or []
        for before, after in pairwise(rounds):
            total_predecessors += 1
            b_src = before.get("source") or ""
            b_ext = bool(before.get("extraction_success", bool(b_src.strip())))
            b_trunc = bool((before.get("llm") or {}).get("truncated"))
            b_val = _round_to_val_result(before)

            route_info = compute_repair_route_and_scope(
                source=b_src,
                extracted_ok=b_ext,
                truncated=b_trunc,
                val_result=b_val,
                config=cfg,
            )
            rt = route_info["route"]
            route_counts[rt] += 1

            if rt == "path_b_syntax_unblock" and b_val is not None:
                syn_errs = [d for d in b_val.diagnostics if d.severity == "error" and d.kind == "syntax"]
                raw_error_sum_b += len(syn_errs)
                cluster_sum_b += len(route_info["prompt_diagnostics"])
            elif rt == "path_c_scoped_semantic" and b_val is not None:
                all_errs = [d for d in b_val.diagnostics if d.severity == "error"]
                raw_error_sum_c += len(all_errs)
                cluster_sum_c += len(route_info["prompt_diagnostics"])
                plan = route_info["authorization_plan"]
                assert plan is not None
                plan_status_counts[plan["plan_status"]] += 1
                if plan.get("fallback_reason"):
                    fallback_reasons[str(plan["fallback_reason"])] += 1
                if plan.get("duplicate_blocks"):
                    duplicate_block_states += 1
                if plan["scope_enforced"]:
                    if not _check_interval_partition(
                        len(b_src),
                        plan["writable_intervals"],
                        plan["protected_intervals"],
                    ):
                        interval_invariant_failures += 1
                    allowed_set = set(plan["allowed_blocks"])
                    locked_hash_keys = set(plan["locked_hashes"])
                    ancestors_set = set(plan.get("locked_ancestors_of_allowed") or [])
                    if (allowed_set & locked_hash_keys) or (ancestors_set & locked_hash_keys):
                        contradictory_lock_failures += 1
                    if plan["plan_status"] == "scoped_patch_ready" and ancestors_set:
                        child_in_locked_parent_patchable += 1
                    if plan["plan_status"] == "scoped_compatible_only":
                        parent_with_locked_descendant_compat += 1

            if (not before.get("valid")) and after.get("valid"):
                became_valid_total += 1
                a_src = after.get("source") or ""
                a_ext = bool(after.get("extraction_success", bool(a_src.strip())))
                a_trunc = bool((after.get("llm") or {}).get("truncated"))
                snap_b = build_candidate_snapshot(
                    round_idx=int(before["round"]),
                    source=b_src,
                    extracted_ok=b_ext,
                    truncated=b_trunc,
                    val_result=b_val,
                )
                snap_a = build_candidate_snapshot(
                    round_idx=int(after["round"]),
                    source=a_src,
                    extracted_ok=a_ext,
                    truncated=a_trunc,
                    val_result=_round_to_val_result(after),
                )
                # 1. Full sequential pipeline (without Path C scope lock, isolating Layer 1 -> Layer 3 -> Layer 2)
                dec_seq = evaluate_candidate_acceptance(
                    best=snap_b,
                    cand=snap_a,
                    route_info={"route": "path_b_syntax_unblock", "scope_enforced": False},
                    config=cfg,
                )
                seq_outcomes[dec_seq["reason"]] += 1
                if dec_seq["reason"] in {"extraction_failed", "truncated_output"}:
                    seq_layer1_rejected.append(
                        {
                            "model": row["model"],
                            "sample_id": row["sample_id"],
                            "from_round": before["round"],
                            "to_round": after["round"],
                            "reason": dec_seq["reason"],
                            "best_modeling_total": snap_b.modeling_total,
                            "cand_modeling_total": snap_a.modeling_total,
                        }
                    )
                else:
                    seq_layer3_reached += 1
                    if dec_seq["reason"] == "content_deletion_guard":
                        seq_layer3_rejected.append(
                            {
                                "model": row["model"],
                                "sample_id": row["sample_id"],
                                "from_round": before["round"],
                                "to_round": after["round"],
                                "details": dec_seq["details"],
                            }
                        )

                # 2. Isolated Layer 3 content-guard check (bypassing Layer 1 truncation flag to measure Layer 3 directly)
                snap_a_no_trunc = build_candidate_snapshot(
                    round_idx=int(after["round"]),
                    source=a_src,
                    extracted_ok=True,
                    truncated=False,
                    val_result=_round_to_val_result(after),
                )
                dec_iso = evaluate_candidate_acceptance(
                    best=snap_b,
                    cand=snap_a_no_trunc,
                    route_info={"route": "path_b_syntax_unblock", "scope_enforced": False},
                    config=cfg,
                )
                if not dec_iso["accepted"] and dec_iso["reason"] == "content_deletion_guard":
                    trig = str((dec_iso.get("details") or {}).get("trigger") or "unknown")
                    isolated_layer3_triggers[trig] += 1
                    isolated_layer3_hits.append(
                        {
                            "model": row["model"],
                            "sample_id": row["sample_id"],
                            "from_round": before["round"],
                            "to_round": after["round"],
                            "trigger": trig,
                            "caught_earlier_by_layer1": dec_seq["reason"] in {"extraction_failed", "truncated_output"},
                            "layer1_reason": dec_seq["reason"] if not dec_seq["accepted"] else None,
                            "details": dec_iso["details"],
                        }
                    )

    # M1 Okapi BM25 audit: split Verbatim Observed vs Constructed probes + empirical Joint Query test
    cards = load_pool0_cards()
    observed_probes: list[dict[str, Any]] = []
    constructed_probes: list[dict[str, Any]] = []
    for probe in RQ1_DIAGNOSTIC_PROBES:
        occ = int(observed_msg_counts.get(probe["message"], 0))
        scored = score_pool0_cards_bm25(query_text=probe["message"], cards=cards)
        top3 = [{"card_id": cid, "score": sc} for sc, cid in scored[:3]]
        top1_ok = bool(top3 and top3[0]["score"] > 0 and top3[0]["card_id"] in probe["expected_any"])
        top2_ok = any(x["score"] > 0 and x["card_id"] in probe["expected_any"] for x in top3[:2])
        entry = {
            "label": probe["label"],
            "message": probe["message"],
            "verbatim_baseline_occurrences": occ,
            "probe_origin": "verbatim_baseline" if occ > 0 else "constructed",
            "expected_any": sorted(probe["expected_any"]),
            "top3": top3,
            "top1_aligned": top1_ok,
            "top2_aligned": top2_ok,
        }
        if occ > 0:
            observed_probes.append(entry)
        else:
            constructed_probes.append(entry)

    # Empirical test of joint `(requirement_prompt + diagnostic)` on actual failed rounds for the misaligned verbatim probes
    joint_mitigation_audit: list[dict[str, Any]] = []
    for item in observed_probes:
        if item["top2_aligned"]:
            continue
        msg = item["message"]
        expected = set(item["expected_any"])
        matched_rounds = failed_rounds_by_msg.get(msg, [])
        unique_sids = sorted({m["sample_id"] for m in matched_rounds})
        top2_hits = 0
        top3_hits = 0
        for sid in unique_sids:
            req_text = str(refs[sid]["input"]["requirement_prompt"])
            joint_scored = score_pool0_cards_bm25(query_text=f"{req_text}\n{msg}", cards=cards)
            top2_ids = [cid for sc, cid in joint_scored[:2] if sc > 0]
            top3_ids = [cid for sc, cid in joint_scored[:3] if sc > 0]
            if any(cid in expected for cid in top2_ids):
                top2_hits += 1
            if any(cid in expected for cid in top3_ids):
                top3_hits += 1
        joint_mitigation_audit.append(
            {
                "label": item["label"],
                "message": msg,
                "expected_any": sorted(expected),
                "failed_round_occurrences": len(matched_rounds),
                "distinct_requirements": len(unique_sids),
                "joint_top2_hits": top2_hits,
                "joint_top2_rate": round(top2_hits / max(1, len(unique_sids)), 4),
                "joint_top3_hits": top3_hits,
                "joint_top3_rate": round(top3_hits / max(1, len(unique_sids)), 4),
            }
        )

    req_card_dist: Counter[str] = Counter()
    req_zero_score = 0
    for ref in refs.values():
        q = str(ref["input"]["requirement_prompt"])
        scored = score_pool0_cards_bm25(query_text=q, cards=cards)
        if not scored or scored[0][0] <= 0.0:
            req_zero_score += 1
        else:
            for sc, cid in scored[:3]:
                if sc > 0:
                    req_card_dist[cid] += 1

    obs_top1 = sum(1 for x in observed_probes if x["top1_aligned"])
    obs_top2 = sum(1 for x in observed_probes if x["top2_aligned"])
    con_top1 = sum(1 for x in constructed_probes if x["top1_aligned"])
    con_top2 = sum(1 for x in constructed_probes if x["top2_aligned"])

    report = {
        "split": "split1_dev_diag",
        "pool0_index_version": INDEX_VERSION,
        "input_files_hashed": len(input_hashes),
        "historical_gcr_replay": {
            "total_predecessor_states": total_predecessors,
            "route_counts": dict(route_counts),
            "path_c_plan_status_counts": dict(plan_status_counts),
            "path_c_fallback_reasons": dict(fallback_reasons),
            "path_c_duplicate_block_states": duplicate_block_states,
            "path_c_child_in_locked_parent_patchable": child_in_locked_parent_patchable,
            "path_c_parent_with_locked_descendant_compat": parent_with_locked_descendant_compat,
            "source_interval_partition_invariant_failures": interval_invariant_failures,
            "contradictory_lock_failures": contradictory_lock_failures,
            "path_b_raw_syntax_errors": raw_error_sum_b,
            "path_b_clustered_items": cluster_sum_b,
            "path_b_compression_ratio": round(raw_error_sum_b / max(1, cluster_sum_b), 3),
            "path_c_raw_semantic_errors": raw_error_sum_c,
            "path_c_clustered_items": cluster_sum_c,
            "path_c_compression_ratio": round(raw_error_sum_c / max(1, cluster_sum_c), 3),
        },
        "m5_became_valid_layer_accounting": {
            "total_transitions_becoming_valid": became_valid_total,
            "sequential_pipeline": {
                "rejected_layer1_count": len(seq_layer1_rejected),
                "rejected_layer1_cases": seq_layer1_rejected,
                "reached_layer3_content_guard": seq_layer3_reached,
                "rejected_layer3_content_guard_count": len(seq_layer3_rejected),
                "accepted_count": int(seq_outcomes.get("compiled_valid", 0)),
                "all_decision_reasons": dict(seq_outcomes),
            },
            "isolated_layer3_content_guard": {
                "evaluated_count": became_valid_total,
                "guard_rejected_count": len(isolated_layer3_hits),
                "triggers": dict(isolated_layer3_triggers),
                "cases": isolated_layer3_hits,
            },
        },
        "m1_bm25_diagnostic_audit": {
            "verbatim_baseline_probes": {
                "count": len(observed_probes),
                "top1_aligned": obs_top1,
                "top2_aligned": obs_top2,
                "probes": observed_probes,
            },
            "constructed_probes": {
                "count": len(constructed_probes),
                "top1_aligned": con_top1,
                "top2_aligned": con_top2,
                "probes": constructed_probes,
            },
            "joint_requirement_plus_diagnostic_audit_on_misaligned": joint_mitigation_audit,
            "dev_diag_75_req_zero_score": req_zero_score,
            "dev_diag_75_req_top3_card_coverage": len(req_card_dist),
        },
    }

    json_path = OUT / "V2_STAGE_A_REPLAY_REPORT.json"
    md_path = OUT / "V2_STAGE_A_REPLAY_REPORT.md"
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    md_lines = [
        "# ThesisAgent v2 Stage A 离线回放与 BM25 排位验收报告（修订版）",
        "",
        f"- **数据快照**：`split1_dev_diag`（`6ff3d4d`，{len(input_hashes)} 份输入文件已哈希校验，0 外网/API 调用）",
        f"- **BM25 索引版本**：`{INDEX_VERSION}`（`k1=1.5, b=0.75`）",
        "",
        "## 1. 1,024 个历史 GCR 前态回放核验（M3 / M4）",
        "",
        f"- 总回放前态数：**`{total_predecessors}`**",
        f"- 路由分布：`{dict(route_counts)}`",
        f"- Path C 授权计划分布：`{dict(plan_status_counts)}`（注：`fallback_ambiguous_scope = {plan_status_counts['fallback_ambiguous_scope']}` 在启用守卫时严格保留上一状态，不再接受改写健康块的全文候选；仅 `scoped_compatible_only = {plan_status_counts['scoped_compatible_only']}` 在可靠授权前提下走经候选边界与保护字节校验的兼容全文路径）",
        f"- Path C 降级/兼容原因：`{dict(fallback_reasons)}`",
        f"- **原文区间划分不变量失败数**：**`{interval_invariant_failures}`**；**矛盾锁定失败数**：**`{contradictory_lock_failures}`**（注：候选边界与未授权同级声明拦截另由 `test_v2_gate_counterexamples_ambiguous_scope_and_injected_unrequested_sibling` 等离线单测门禁验证）",
        f"- 父子嵌套解耦统计：子块可写+父壳互补锁定（`scoped_patch_ready`）= **`{child_in_locked_parent_patchable}`**；父块可写含锁定后代（`scoped_compatible_only`）= **`{parent_with_locked_descendant_compat}`**",
        f"- 诊断聚类压缩比：Path B 语法错 `{raw_error_sum_b} -> {cluster_sum_b}`（**{report['historical_gcr_replay']['path_b_compression_ratio']}×**）；Path C 语义错 `{raw_error_sum_c} -> {cluster_sum_c}`（**{report['historical_gcr_replay']['path_c_compression_ratio']}×**）",
        "",
        "## 2. 238 个转正轮次的分层到达与拒绝计数（M5）",
        "",
        "| 统计口径 | 总数 | Layer 1（提取/截断）拒绝 | 到达 Layer 3 内容守卫 | Layer 3 内容守卫拒绝 | 最终接受 |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
        f"| **完整序贯验收流水线** | `{became_valid_total}` | `{len(seq_layer1_rejected)}` | `{seq_layer3_reached}` | `{len(seq_layer3_rejected)}` | `{int(seq_outcomes.get('compiled_valid', 0))}` |",
        f"| **单独测 Layer 3（绕过 Layer 1 截断标记）** | `{became_valid_total}` | `—` | `{became_valid_total}` | `{len(isolated_layer3_hits)}` | `{became_valid_total - len(isolated_layer3_hits)}` |",
        "",
        f"- 说明：完整流水线中被拒的 `{len(seq_layer1_rejected)}` 例（如 `stmt: 291 -> 0`）先被 Layer 1 截断检查拒绝而未进入 Layer 3；单独测 Layer 3 时触发分布为 `{dict(isolated_layer3_triggers)}`。",
        "",
        "## 3. M1 Okapi BM25 排位核验（严格区分原始基线实测诊断 vs 构造探针）",
        "",
        f"- **原始基线逐字出现诊断（N={len(observed_probes)}）**：Top-1 对齐 **`{obs_top1}/{len(observed_probes)}`**，Top-2 对齐 **`{obs_top2}/{len(observed_probes)}`**；",
        f"- **构造探针（N={len(constructed_probes)}，基线未逐字出现，单独标出）**：Top-1 对齐 **`{con_top1}/{len(constructed_probes)}`**，Top-2 对齐 **`{con_top2}/{len(constructed_probes)}`**；",
        f"- **75 条开发需求单独查询**：零命中 **`{req_zero_score}/75`**，Top-3 覆盖 **`{len(req_card_dist)}/18`** 张 Pool 0 卡。",
        "",
        "| 来源 | 诊断类别 | 基线出现次数 | 诊断消息 | Top-3 排序结果（BM25） | Top-2 对齐 |",
        "| :--- | :--- | :---: | :--- | :--- | :---: |",
    ]
    for item in [*observed_probes, *constructed_probes]:
        top3_s = ", ".join(f"`{x['card_id']}` ({x['score']:.2f})" for x in item["top3"])
        tag = "基线逐字" if item["probe_origin"] == "verbatim_baseline" else "**构造探针**"
        md_lines.append(
            f"| {tag} | `{item['label']}` | `{item['verbatim_baseline_occurrences']}` | `{item['message']}` | {top3_s} | {'PASS' if item['top2_aligned'] else 'MISS'} |"
        )

    md_lines.extend(
        [
            "",
            "### 3.1 对 3 例未对齐基线诊断的“需求 + 诊断联合查询”实测检验",
            "",
            "| 诊断类别 | 失败轮次出现数 | 涉及独立需求数 | 联合查询 Top-2 命中 | 联合查询 Top-3 命中 |",
            "| :--- | :---: | :---: | :---: | :---: |",
        ]
    )
    for j in joint_mitigation_audit:
        md_lines.append(
            f"| `{j['label']}` | `{j['failed_round_occurrences']}` | `{j['distinct_requirements']}` | `{j['joint_top2_hits']}/{j['distinct_requirements']}` ({j['joint_top2_rate']*100:.1f}%) | `{j['joint_top3_hits']}/{j['distinct_requirements']}` ({j['joint_top3_rate']*100:.1f}%) |"
        )

    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
