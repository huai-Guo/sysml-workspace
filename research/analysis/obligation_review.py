"""Offline evidence accounting for H2b/H3. No generation, grading or runtime veto.

Use one fixed inventory of atomic requirement IDs for a trajectory. Each review
frame has at most one row per ID. A missing row is unknown. A negative judgment
needs an explicit absence argument, not just an empty witness list.
"""
from collections import Counter


def _frame(inventory, rows):
    seen = {}
    for row in rows:
        oid, status = row["obligation_id"], row["status"]
        if oid not in inventory or oid in seen:
            raise ValueError("Unknown or repeated obligation ID")
        if status not in {"covered", "missing", "unverifiable"}:
            raise ValueError("Unknown status")
        if status == "covered" and not row.get("witness"):
            status = "unverifiable"
        if status == "missing" and not row.get("absence_evidence"):
            status = "unverifiable"
        seen[oid] = status
    return {oid: seen.get(oid, "unverifiable") for oid in inventory}


def review_change(inventory, *, anchor, retained, candidate, exempt=()):
    """Compare candidate with the retained frame and a fixed pre-edit anchor.

    Exemptions must be predeclared explicit withdrawals by the revision request.
    They cannot be inferred from differences between the two models.
    """
    ids = list(inventory)
    if not ids or len(ids) != len(set(ids)) or not all(isinstance(i, str) and i.strip() for i in ids):
        raise ValueError("Expected a nonempty, unique inventory")
    inventory = set(ids)
    exempt = set(exempt)
    if not exempt <= inventory:
        raise ValueError("Undeclared exemption")
    after = _frame(inventory, candidate)

    def compare(rows):
        before = _frame(inventory, rows)
        pairs = {i: (before[i], after[i]) for i in inventory - exempt}
        def changed(old, new):
            return sorted(i for i, states in pairs.items() if states == (old, new))
        return {
            "transitions": dict(sorted(Counter(f"{a}->{b}" for a, b in pairs.values()).items())),
            "loss": changed("covered", "missing"),
            "at_risk": changed("covered", "unverifiable"),
            "gain": changed("missing", "covered"),
            "unknown_after": sorted(i for i in pairs if after[i] == "unverifiable"),
        }

    return {"step": compare(retained), "cumulative": compare(anchor), "exempt": sorted(exempt)}
