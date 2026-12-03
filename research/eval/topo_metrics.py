"""
100% deterministic semantic-graph topology metrics and cross-block repair stability metrics
grounded in OMG Pilot `semantic_model` and `ast_blocks`.
"""
from __future__ import annotations

from collections import Counter
import re
from typing import Any

from sysml_workspace.parser.ast_blocks import locate_diagnostic_scopes, scan_sysml_blocks
from sysml_workspace.parser.contracts import SysMLDiagnostic

_CONNECTIVITY_KEYWORDS = ("Connection", "Interface", "Flow", "Binding", "Connector")
_DANGLING_ENTITY_KINDS = {
    "PartUsage",
    "PortUsage",
    "ActionUsage",
    "StateUsage",
    "RequirementUsage",
}


def _norm_tokens(text: str | None) -> set[str]:
    if not text:
        return set()
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text).replace("_", " ").replace("::", " ")
    return {w.lower() for w in re.findall(r"[A-Za-z0-9]+", spaced) if w}


def _norm_key(text: str | None) -> str:
    if not text:
        return ""
    leaf = text.split("::")[-1].strip().strip("'")
    return re.sub(r"[^a-z0-9]", "", leaf.lower())


def _token_jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    return inter / len(a | b) if inter else 0.0


def _effective_kind(entity: dict[str, Any]) -> str:
    kind = str(entity.get("kind") or "Unknown")
    if kind == "PortUsage":
        for t in entity.get("types") or []:
            if isinstance(t, dict) and t.get("conjugated"):
                return "ConjugatedPortUsage"
    return kind


def _coarse_family(eff_kind: str) -> str:
    if "ConjugatedPort" in eff_kind or "Port" in eff_kind:
        return "port"
    if "Part" in eff_kind or "Item" in eff_kind or "Package" in eff_kind:
        return "structure"
    if "Attribute" in eff_kind or "Enumeration" in eff_kind:
        return "attribute"
    if "Transition" in eff_kind:
        return "transition"
    if "State" in eff_kind:
        return "state"
    if "Action" in eff_kind or "Calculation" in eff_kind:
        return "action"
    if "Flow" in eff_kind:
        return "flow"
    if "Connection" in eff_kind or "Interface" in eff_kind or "Binding" in eff_kind or "Allocation" in eff_kind:
        return "connection"
    if "Requirement" in eff_kind or "Verification" in eff_kind:
        return "requirement"
    if "Constraint" in eff_kind:
        return "constraint"
    return "other"


def _multiset_prf1(pred_counts: Counter[str], ref_counts: Counter[str]) -> tuple[float, float, float]:
    n_pred = sum(pred_counts.values())
    n_ref = sum(ref_counts.values())
    if n_pred == 0 and n_ref == 0:
        return 1.0, 1.0, 1.0
    if n_pred == 0 or n_ref == 0:
        return 0.0, 0.0, 0.0
    tp = sum(min(pred_counts[k], ref_counts[k]) for k in set(pred_counts) | set(ref_counts))
    p = tp / n_pred
    r = tp / n_ref
    f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
    return round(p, 4), round(r, 4), round(f1, 4)


def _authored_entities(model: dict[str, Any]) -> tuple[list[dict[str, Any]], set[str]]:
    entities = model.get("entities") or []
    root_ids: set[str] = set()
    authored: list[dict[str, Any]] = []
    for e in entities:
        if e.get("kind") == "Namespace" and not e.get("name"):
            if e.get("id"):
                root_ids.add(str(e["id"]))
            continue
        authored.append(e)
    return authored, root_ids


def _entity_descriptor(e: dict[str, Any]) -> tuple[str, str, set[str]]:
    ek = _effective_kind(e)
    fam = _coarse_family(ek)
    label = e.get("name") or e.get("qualified_name") or ""
    toks = _norm_tokens(label)
    nk = _norm_key(label)
    if not toks:
        toks = _norm_tokens(ek)
        nk = ek.lower()
    return fam, nk, toks


def _entities_match(a: tuple[str, str, set[str]], b: tuple[str, str, set[str]]) -> bool:
    if a[0] != b[0]:
        return False
    if a[1] and a[1] == b[1]:
        return True
    return _token_jaccard(a[2], b[2]) >= 0.50


def _endpoint_tokens(ref: dict[str, Any] | None, ent_by_id: dict[str, dict[str, Any]]) -> tuple[str, set[str]]:
    if not isinstance(ref, dict):
        return "", set()
    eid = ref.get("id")
    raw_name = ref.get("label") or ref.get("name")
    if not raw_name and eid and str(eid) in ent_by_id:
        ent = ent_by_id[str(eid)]
        raw_name = ent.get("name") or ent.get("qualified_name") or _effective_kind(ent)
    return _norm_key(raw_name), _norm_tokens(raw_name)


def _endpoints_match(a: tuple[str, set[str]], b: tuple[str, set[str]]) -> bool:
    if a[0] and a[0] == b[0]:
        return True
    return _token_jaccard(a[1], b[1]) >= 0.50


def compute_topology_metrics(
    pred_model: dict[str, Any] | None,
    ref_model: dict[str, Any],
) -> dict[str, Any]:
    """Compute deterministic AST kind, soft entity, relation topology F1, and dangling rates."""
    ref_ents, ref_roots = _authored_entities(ref_model)
    ref_ent_by_id = {str(e["id"]): e for e in ref_ents if e.get("id")}
    ref_rels = [
        r
        for r in (ref_model.get("relations") or [])
        if str((r.get("source") or {}).get("id") or "") not in ref_roots
    ]

    if pred_model is None:
        return {
            "ref_entity_count": len(ref_ents),
            "pred_entity_count": 0,
            "ref_relation_count": len(ref_rels),
            "pred_relation_count": 0,
            "kind_precision": 0.0,
            "kind_recall": 0.0,
            "kind_f1": 0.0,
            "entity_precision": 0.0,
            "entity_recall": 0.0,
            "entity_f1": 0.0,
            "relation_kind_f1": 0.0,
            "relation_precision": 0.0,
            "relation_recall": 0.0,
            "relation_f1": 0.0,
            "dangling_rate": None,
            "unconnected_port_rate": None,
        }

    pred_ents, pred_roots = _authored_entities(pred_model)
    pred_ent_by_id = {str(e["id"]): e for e in pred_ents if e.get("id")}
    pred_rels = [
        r
        for r in (pred_model.get("relations") or [])
        if str((r.get("source") or {}).get("id") or "") not in pred_roots
    ]

    # 1. Kind-level multiset P/R/F1
    kp, kr, kf1 = _multiset_prf1(
        Counter(_effective_kind(e) for e in pred_ents),
        Counter(_effective_kind(e) for e in ref_ents),
    )

    # 2. Soft 1-to-1 entity matching within coarse family
    pred_desc = [_entity_descriptor(e) for e in pred_ents]
    ref_desc = [_entity_descriptor(e) for e in ref_ents]
    used_ref: set[int] = set()
    ent_tp = 0
    for pd in pred_desc:
        best_j = None
        best_score = -1.0
        for j, rd in enumerate(ref_desc):
            if j in used_ref:
                continue
            if _entities_match(pd, rd):
                score = 1.0 if pd[1] == rd[1] else _token_jaccard(pd[2], rd[2])
                if score > best_score:
                    best_score = score
                    best_j = j
        if best_j is not None:
            used_ref.add(best_j)
            ent_tp += 1

    if not pred_ents and not ref_ents:
        ep, er, ef1 = 1.0, 1.0, 1.0
    elif not pred_ents or not ref_ents:
        ep, er, ef1 = 0.0, 0.0, 0.0
    else:
        ep = round(ent_tp / len(pred_ents), 4)
        er = round(ent_tp / len(ref_ents), 4)
        ef1 = round((2 * ep * er / (ep + er)) if (ep + er) > 0 else 0.0, 4)

    # 3. Relation-kind and relation-triple matching
    _, _, rkf1 = _multiset_prf1(
        Counter(str(r.get("kind") or "") for r in pred_rels),
        Counter(str(r.get("kind") or "") for r in ref_rels),
    )

    def _rel_sig(r: dict[str, Any], ent_map: dict[str, dict[str, Any]]) -> tuple[str, tuple[str, set[str]], tuple[str, set[str]]]:
        return (
            str(r.get("kind") or ""),
            _endpoint_tokens(r.get("source"), ent_map),
            _endpoint_tokens(r.get("target"), ent_map),
        )

    pred_rsigs = [_rel_sig(r, pred_ent_by_id) for r in pred_rels]
    ref_rsigs = [_rel_sig(r, ref_ent_by_id) for r in ref_rels]
    used_rref: set[int] = set()
    rel_tp = 0
    for pr in pred_rsigs:
        for j, rr in enumerate(ref_rsigs):
            if j in used_rref or pr[0] != rr[0]:
                continue
            if _endpoints_match(pr[1], rr[1]) and _endpoints_match(pr[2], rr[2]):
                used_rref.add(j)
                rel_tp += 1
                break

    if not pred_rels and not ref_rels:
        rp, rr_val, rf1 = 1.0, 1.0, 1.0
    elif not pred_rels or not ref_rels:
        rp, rr_val, rf1 = 0.0, 0.0, 0.0
    else:
        rp = round(rel_tp / len(pred_rels), 4)
        rr_val = round(rel_tp / len(ref_rels), 4)
        rf1 = round((2 * rp * rr_val / (rp + rr_val)) if (rp + rr_val) > 0 else 0.0, 4)

    # 4. Dangling & unconnected port rates on predicted model
    children_owners = {str(e.get("owner_id")) for e in pred_ents if e.get("owner_id")}
    non_own_degree: Counter[str] = Counter()
    conn_port_degree: Counter[str] = Counter()
    for r in pred_rels:
        rkind = str(r.get("kind") or "")
        sid = str((r.get("source") or {}).get("id") or "")
        tid = str((r.get("target") or {}).get("id") or "")
        if rkind != "ownership":
            if sid:
                non_own_degree[sid] += 1
            if tid:
                non_own_degree[tid] += 1
        if any(kw in rkind for kw in _CONNECTIVITY_KEYWORDS):
            if sid:
                conn_port_degree[sid] += 1
            if tid:
                conn_port_degree[tid] += 1

    dangling_candidates = [e for e in pred_ents if e.get("kind") in _DANGLING_ENTITY_KINDS]
    if dangling_candidates:
        dangling_n = sum(
            1
            for e in dangling_candidates
            if non_own_degree[str(e.get("id"))] == 0 and str(e.get("id")) not in children_owners
        )
        dangling_rate: float | None = round(dangling_n / len(dangling_candidates), 4)
    else:
        dangling_rate = 0.0

    port_usages = [e for e in pred_ents if e.get("kind") == "PortUsage"]
    if port_usages:
        unconn_n = sum(1 for e in port_usages if conn_port_degree[str(e.get("id"))] == 0)
        unconnected_port_rate: float | None = round(unconn_n / len(port_usages), 4)
    else:
        unconnected_port_rate = 0.0

    return {
        "ref_entity_count": len(ref_ents),
        "pred_entity_count": len(pred_ents),
        "ref_relation_count": len(ref_rels),
        "pred_relation_count": len(pred_rels),
        "kind_precision": kp,
        "kind_recall": kr,
        "kind_f1": kf1,
        "entity_precision": ep,
        "entity_recall": er,
        "entity_f1": ef1,
        "relation_kind_f1": rkf1,
        "relation_precision": rp,
        "relation_recall": rr_val,
        "relation_f1": rf1,
        "dangling_rate": dangling_rate,
        "unconnected_port_rate": unconnected_port_rate,
    }


def _block_error_status(round_rec: dict[str, Any]) -> dict[str, int]:
    """Return {qualified_name: error_count} for non-root blocks in one round."""
    source = str(round_rec.get("source") or "")
    if not source.strip():
        return {}
    blocks = scan_sysml_blocks(source)
    non_pkg_qnames = {b.qualified_name for b in blocks if b.kind != "Package" and b.depth >= 1}
    counts: dict[str, int] = {qn: 0 for qn in non_pkg_qnames}

    raw_diags = round_rec.get("diagnostics") or []
    diag_objs = [
        SysMLDiagnostic(
            severity=str(d.get("severity") or "error"),
            kind=str(d.get("kind") or "semantic"),
            message=str(d.get("message") or ""),
            line=d.get("line"),
            column=d.get("column"),
            offset=d.get("offset"),
            length=d.get("length"),
            code=d.get("code"),
            source=str(d.get("source") or "omg-pilot"),
        )
        for d in raw_diags
        if str(d.get("severity") or "error") == "error"
    ]
    if diag_objs:
        scoped = locate_diagnostic_scopes(source, diag_objs, partial_model=round_rec.get("partial_model"))
        for _, span in scoped:
            if span is not None and span.qualified_name in counts:
                counts[span.qualified_name] += 1
    return counts


def compute_repair_stability_metrics(rounds: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute cross-block regression and entity loss / Delete-to-Pass metrics across repair rounds."""
    if not rounds:
        return {
            "cross_block_regression": False,
            "regressed_block_events": 0,
            "round1_entity_count": 0,
            "final_entity_count": 0,
            "entity_delta": 0,
            "element_loss": False,
            "delete_to_pass": False,
        }

    regressed_events = 0
    prev_status = _block_error_status(rounds[0])
    for nxt in rounds[1:]:
        nxt_status = _block_error_status(nxt)
        for qn, prev_errs in prev_status.items():
            if prev_errs == 0 and nxt_status.get(qn, 0) > 0:
                regressed_events += 1
        prev_status = nxt_status

    def _round_entity_count(r: dict[str, Any]) -> int:
        model = r.get("semantic_model") or r.get("partial_model")
        if isinstance(model, dict):
            ents, _ = _authored_entities(model)
            return len(ents)
        return len(scan_sysml_blocks(str(r.get("source") or "")))

    r1_count = _round_entity_count(rounds[0])
    final_count = _round_entity_count(rounds[-1])
    r1_valid = bool(rounds[0].get("valid"))
    final_valid = bool(rounds[-1].get("valid"))
    element_loss = len(rounds) > 1 and final_count < r1_count
    delete_to_pass = (not r1_valid) and final_valid and (final_count < r1_count)

    return {
        "cross_block_regression": regressed_events > 0,
        "regressed_block_events": regressed_events,
        "round1_entity_count": r1_count,
        "final_entity_count": final_count,
        "entity_delta": final_count - r1_count,
        "element_loss": element_loss,
        "delete_to_pass": delete_to_pass,
    }
