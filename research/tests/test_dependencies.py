"""Local Pilot tests for scoped predicate witnesses and false matches."""

from collections import Counter

from research.analysis.replay_fidelity import count_limit_coverage
from research.tests.test_fidelity import check_with_pilot
from research.thesis_agent.fidelity import diff, observe


def test_coverage_distinguishes_absent_partial_and_complete():
    counts = Counter()
    known, unknown = {"limit": "5"}, {"unknown": "ambiguous_subject"}
    for limits in (None, [], [known, unknown], [unknown], [known, known]):
        count_limit_coverage(counts, limits)
    assert counts == {
        "limit_graph_unavailable": 1,
        "limit_candidates": 3,
        "limit_candidates_resolved_any": 2,
        "limit_candidates_resolved_all": 1,
        "limit_checks": 5,
        "limit_checks_resolved": 3,
        "limit_unresolved": 2,
    }


def test_scoped_dependencies():
    async def verify(compile_source, pilot):
        for owner, subject, limit in (
            ("Tank", "volume", 42),
            ("Circuit", "watts", 150),
        ):
            req = f"In {owner}, {subject} must not exceed {limit}."

            def model(body, original="", extra="", owner=owner, subject=subject):
                return f"""// 🛰
                package P {{
                private import ScalarValues::*;
                constraint def Upper {{
                    in attribute reading : Integer;
                    in attribute cap : Integer {original};
                    reading <= cap
                }}
                part def {owner} {{
                    attribute {subject} : Integer;
                    {body}
                }}
                {extra}
                }}"""

            direct = f"assert constraint {{ {limit} >= {subject} }}"
            reference = observe(req, await compile_source(model(direct)))
            assert next(iter(reference.clauses.values()))["status"] == "covered"
            via_redefinition = f"""attribute threshold : Integer = {limit};
                assert constraint checkA : Upper {{
                    in attribute :>> reading = {subject};
                    in attribute :>> cap = {owner}::threshold;
                }}"""
            via_bind = f"""attribute threshold : Integer = {limit};
                attribute intermediary : Integer;
                bind threshold = intermediary;
                assert constraint checkA : Upper;
                bind checkA.reading = {subject};
                bind intermediary = checkA.cap;"""
            for body, original in [(via_redefinition, ""), (via_bind, "")]:
                candidate = observe(req, await compile_source(model(body, original)))
                delta = diff(reference, candidate)
                assert delta["limit_changes"]["same_witness"], candidate.limits
                assert delta["projections"]["preserved"], candidate.clauses
                assert not delta["limit_changes"]["newly_observed"]
            wrong = via_bind.replace(str(limit), str(limit + 1))
            for body in (
                wrong,
                direct.replace(">=", ">"),
                direct.replace("assert ", ""),
                direct.replace("assert constraint", "assert not constraint"),
                via_bind.replace("bind intermediary = checkA.cap;", ""),
            ):
                candidate = observe(req, await compile_source(model(body)))
                delta = diff(reference, candidate)
                assert not delta["limit_changes"]["same_witness"]
                assert delta["limit_changes"]["no_longer_observed"]
                assert delta["projections"]["at_risk"]
                assert not delta["projections"]["loss"]
            conflict = observe(
                req, await compile_source(model(via_redefinition, "= 99"), valid=False)
            )
            assert conflict.limits[0]["unknown"] == "conflicting_literals"
            redundant = observe(
                req,
                await compile_source(
                    model(via_redefinition, f"= {limit}"), valid=False
                ),
            )
            assert diff(redundant, reference)["limit_changes"]["same_witness"]
            assert not diff(redundant, reference)["limit_changes"]["both_valid"]
            partial = observe(
                req,
                await compile_source(
                    model(via_bind, extra="part bad : UnknownType;"), valid=False
                ),
            )
            delta = diff(partial, reference)
            assert (
                delta["limit_changes"]["same_witness"]
                and not delta["limit_changes"]["both_valid"]
            )
            assert not delta["projections"]["gain"]

    check_with_pilot(verify)


def test_instance_isolation_and_unknowns():
    async def verify(compile_source, pilot):
        req = "In Hub, speed must not exceed 5."
        src = """package Demo {
          private import ScalarValues::*;
          constraint def Test { in attribute signalValue:Integer; in attribute boundValue:Integer; signalValue <= boundValue }
          part def Hub {
            attribute speed : Integer;
            attribute other : Integer;
            attribute capA : Integer = 6;
            attribute capB : Integer = 5;
            assert constraint one : Test;
            assert constraint two : Test;
            bind one.signalValue = speed;
            bind two.signalValue = other;
            bind one.boundValue = capA;
            bind two.boundValue = capB;
          }
        }"""
        wrong = observe(req, await compile_source(src))
        assert [(e["subject"], e["limit"]) for e in wrong.limits] == [
            ("Demo::Hub::speed", "6"),
            ("Demo::Hub::other", "5"),
        ]
        assert next(iter(wrong.clauses.values()))["status"] == "unverifiable"
        swapped = observe(req, await compile_source(src.replace("= capA;", "= capB;")))
        assert len(diff(wrong, swapped)["limit_changes"]["same_witness"]) == 1
        assert next(iter(swapped.clauses.values()))["status"] == "covered"
        for value in ("default 5", "= capB"):
            body = src.replace("= 6;", value + ";")
            if value == "= capB":
                body = body.replace("= 5;", "= capA;")
            actual = observe(req, await compile_source(body))
            assert "unknown" in actual.limits[0]
        other = src.replace("part def Hub", "part def Remote").replace("= 6;", "= 5;")
        assert (
            next(iter(observe(req, await compile_source(other)).clauses.values()))[
                "status"
            ]
            == "unverifiable"
        )
        masked = """package Demo { private import ScalarValues::*;
          part def Hub { attribute speed : Integer;
            assert constraint { speed <= 5 or true }
          }
        }"""
        assert "unknown" in observe(req, await compile_source(masked)).limits[0]

    check_with_pilot(verify)


def test_units_symbolic_limits_and_scope():
    async def verify(compile_source, pilot):
        src = """package Control {
          private import ISQ::MassValue;
          private import SI::kg;
          part def Hopper {
            attribute payload : MassValue;
            attribute capacity : MassValue;
            assert constraint { capacity >= payload }
          }
        }"""
        symbolic = "In Hopper, payload must not exceed capacity."
        src_state = await compile_source(src)
        before = observe(symbolic, src_state)
        assert next(iter(before.clauses.values()))["status"] == "covered"
        reversed_req = "In Hopper, capacity must be greater than or equal to payload."
        assert (
            next(iter(observe(reversed_req, src_state).clauses.values()))["status"]
            == "covered"
        )
        via = src.replace(
            "assert constraint",
            "attribute relay : MassValue = capacity; assert constraint",
        ).replace("capacity >=", "relay >=")
        assert diff(before, observe(symbolic, await compile_source(via)))[
            "limit_changes"
        ]["same_witness"]
        eq_req = "In Hopper, payload must equal capacity."
        eq_a = observe(eq_req, await compile_source(src.replace(">=", "==")))
        eq_b_state = await compile_source(
            src.replace("capacity >= payload", "payload == capacity")
        )
        eq_b = observe(eq_req, eq_b_state)
        assert next(iter(eq_a.clauses.values()))["status"] == "covered"
        assert next(iter(eq_b.clauses.values()))["status"] == "covered"
        assert (
            next(
                iter(
                    observe(
                        "In Hopper, capacity must equal payload.", eq_b_state
                    ).clauses.values()
                )
            )["status"]
            == "covered"
        )
        assert diff(eq_a, eq_b)["limit_changes"]["same_witness"]
        scoped = "In Hopper, payload must not exceed 500 kg."
        explicit = via.replace(
            "capacity : MassValue;", "capacity : MassValue = 500 [kg];"
        )
        state = await compile_source(explicit)
        actual = observe(scoped, state)
        assert next(iter(actual.clauses.values()))["status"] == "covered"
        assert actual.limits[0]["limit"] == "500[kg]"
        for other in (
            scoped.replace("kg", "g"),
            scoped.replace("Hopper", "Elsewhere"),
            scoped.replace("500", "50"),
        ):
            assert (
                next(iter(observe(other, state).clauses.values()))["status"]
                == "unverifiable"
            )
        changed = await compile_source(explicit.replace("Control", "OtherControl"))
        delta = diff(actual, observe(scoped, changed))
        assert not delta["limit_changes"]["same_witness"]
        assert delta["projections"]["changed_witness"]
        underscore_compound = src.replace(
            "capacity >= payload", "capacity >= payload or _x"
        )
        assert (
            "unknown"
            in observe(
                symbolic, await compile_source(underscore_compound, valid=False)
            ).limits[0]
        )

    check_with_pilot(verify)
