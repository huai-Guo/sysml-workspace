import pytest

from research.analysis.obligation_review import review_change


def present(oid, witness="direct relation"):
    return dict(obligation_id=oid, status="covered", witness=witness)


def absent(oid):
    return dict(obligation_id=oid, status="missing", absence_evidence="complete scope checked")


@pytest.mark.parametrize("prefix", ["power", "water", "signal"])
def test_swapping_one_role_for_another_is_not_preservation(prefix):
    a, b = prefix + ".inlet", prefix + ".outlet"
    original = [present(a), absent(b)]
    result = review_change([a, b], anchor=original, retained=original, candidate=[present(b), absent(a)])
    assert result["step"]["gain"] == [b]
    assert result["step"]["loss"] == [a]


def test_equivalent_rewrite_and_explicit_withdrawal():
    before = [present("a"), present("b")]
    result = review_change(["a", "b"], anchor=before, retained=before, exempt=["b"],
                           candidate=[present("a", "verified inherited binding")])
    assert result["step"]["transitions"] == {"covered->covered": 1}
    assert result["exempt"] == ["b"]


@pytest.mark.parametrize("rows", [[], [present("a", None)], [dict(obligation_id="a", status="missing")]])
def test_insufficient_evidence(rows):
    result = review_change(["a"], anchor=[present("a")], retained=[absent("a")], candidate=rows)
    assert result["cumulative"]["at_risk"] == ["a"]
    assert not result["step"]["gain"] and not result["cumulative"]["loss"]


def test_cumulative_loss_with_no_immediate_regression():
    result = review_change(["a"], anchor=[present("a")], retained=[], candidate=[absent("a")])
    assert result["cumulative"]["loss"] == ["a"] and result["step"]["loss"] == []


@pytest.mark.parametrize("rows", [[present("x")], [present("a"), absent("a")]])
def test_inventory_drift(rows):
    with pytest.raises(ValueError):
        review_change(["a"], anchor=[], retained=[], candidate=rows)
