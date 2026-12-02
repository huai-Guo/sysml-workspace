"""
Task-instance-agnostic dynamic Pool 0 retriever and verified Pilot 0.63.1 library guide.

Strictly uses ONLY the input `requirement_prompt` text and live Pilot `diagnostics`
messages. Never reads reference model metadata (`grammar_tags`, `entity_count`, etc.).
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from research.eval.prompts import DEFAULT_POOL0_PATH, FEW_SHOT_CARD_IDS

# Verified symbols present in OMG SysML v2 Pilot 0.63.1 standard libraries
# (`research/analysis/causal_triage.py`, audited against `sysml-pilot-0.63.1`).
PINNED_0631_LIBRARIES: dict[str, tuple[str, ...]] = {
    "ScalarValues": (
        "Real",
        "Integer",
        "Natural",
        "Positive",
        "String",
        "Boolean",
        "ScalarValue",
    ),
    "ISQ": (
        "MassValue",
        "LengthValue",
        "TimeValue",
        "DurationValue",
        "TemperatureValue",
        "ForceValue",
        "PowerValue",
        "PressureValue",
        "SpeedValue",
        "AccelerationValue",
        "EnergyValue",
        "VolumeValue",
        "mass",
        "length",
        "force",
        "pressure",
        "power",
        "time",
        "duration",
    ),
    "SI": (
        "m",
        "mm",
        "cm",
        "km",
        "kg",
        "g",
        "s",
        "h",
        "min",
        "rad",
        "N",
        "W",
        "kW",
        "V",
        "A",
        "J",
        "Pa",
        "Hz",
        "L",
    ),
    "Time": ("TimeInstantValue", "Iso8601DateTime"),
    "NumericalFunctions": ("sum", "min", "max", "abs"),
    "TradeStudies": ("TradeStudy", "MaximizeObjective", "MinimizeObjective"),
}

# Empirically verified unavailable in pinned 0.63.1 Pilot standard libraries:
UNAVAILABLE_0631_SYMBOLS: frozenset[tuple[str, str]] = frozenset(
    {
        ("SI", "ms"),
        ("SI", "deg"),
        ("NumericalFunctions", "prod"),
        ("NumericalFunctions", "sqrt"),
    }
)

_CARD_PATTERNS: dict[str, tuple[tuple[re.Pattern[str], float], ...]] = {
    "pool0_card_02": (
        (re.compile(r"\b(?:multiplicit|hierarchy|nested|compris\w+|consist\w+|subcomponent)\b", re.IGNORECASE), 1.5),
    ),
    "pool0_card_03": (
        (re.compile(r"\b(?:specializ\w+|inherit\w+|redefin\w+|variant\w*|variation|subtype|default)\b", re.IGNORECASE), 2.5),
    ),
    "pool0_card_04": (
        (re.compile(r"\b(?:enum\w*|unit|si::|isq::|mass|temperature|length|diameter|width|kg|mm|cm)\b", re.IGNORECASE), 2.2),
    ),
    "pool0_card_05": (
        (re.compile(r"\b(?:directional port|input|output|in/out|port|signal)\b", re.IGNORECASE), 2.0),
    ),
    "pool0_card_06": (
        (re.compile(r"\b(?:conjugat\w*|mating|interface|port|connect\w*|~)\b", re.IGNORECASE), 2.5),
    ),
    "pool0_card_07": (
        (re.compile(r"\b(?:connection| structural|mount\w*|bind\w*|couple\w*|joint)\b", re.IGNORECASE), 2.5),
    ),
    "pool0_card_08": (
        (re.compile(r"\b(?:flow|transfer\w*|stream|carry|carrying|cannot identify flow end)\b", re.IGNORECASE), 3.0),
    ),
    "pool0_card_09": (
        (re.compile(r"\b(?:action|perform\w*|step|sequence|workflow|succession|then|flow)\b", re.IGNORECASE), 3.0),
    ),
    "pool0_card_10": (
        (re.compile(r"\b(?:fork|join|decide|merge|parallel|branch\w*|either|condition\w*)\b", re.IGNORECASE), 3.0),
    ),
    "pool0_card_11": (
        (re.compile(r"\b(?:perform action|bind\w*|parameter|in/out)\b", re.IGNORECASE), 2.0),
    ),
    "pool0_card_12": (
        (re.compile(r"\b(?:state machine|state|mode|entry|do|exit|transition|trigger)\b", re.IGNORECASE), 2.8),
    ),
    "pool0_card_13": (
        (re.compile(r"\b(?:state machine|exhibit state|guard\w*|timeout|after\s+\d+|paused|running|stopped)\b", re.IGNORECASE), 2.8),
    ),
    "pool0_card_14": (
        (re.compile(r"\b(?:constraint|assert|exceed|greater than|less than|limit|bound|invariant|must)\b", re.IGNORECASE), 2.8),
    ),
    "pool0_card_15": (
        (re.compile(r"\b(?:calc\w*|compute|formula|equation|return value)\b", re.IGNORECASE), 3.0),
    ),
    "pool0_card_16": (
        (re.compile(r"\b(?:requirement|satisfy|subject|require constraint|traceab\w*)\b", re.IGNORECASE), 2.6),
    ),
    "pool0_card_17": (
        (re.compile(r"\b(?:allocat\w*|logical|physical|deploy\w*|map\w*)\b", re.IGNORECASE), 3.0),
    ),
    "pool0_card_18": (
        (re.compile(r"\b(?:verif\w*|analysis|objective|test case|trade study)\b", re.IGNORECASE), 3.0),
    ),
}


def pinned_library_guidance_text() -> str:
    """Return a concise, verified OMG Pilot 0.63.1 standard-library reference."""
    return (
        "Verified SysML v2 standard library imports (OMG Pilot 0.63.1):\n"
        "- Always qualify visibility on imports inside a package: `private import ScalarValues::*;` (never bare `import ...;`).\n"
        "- `ScalarValues`: `Real`, `Integer`, `Natural`, `Positive`, `String`, `Boolean`, `ScalarValue`.\n"
        "- `ISQ`: `MassValue`, `LengthValue`, `TimeValue`, `DurationValue`, `TemperatureValue`, `ForceValue`, `PowerValue`, `PressureValue`, `SpeedValue`, `AccelerationValue`, `EnergyValue`, `VolumeValue`.\n"
        "- `SI`: `m`, `mm`, `cm`, `km`, `kg`, `g`, `s`, `h`, `min`, `rad`, `N`, `W`, `kW`, `V`, `A`, `J`, `Pa`, `Hz`, `L`.\n"
        "- `Time`: `TimeInstantValue`, `Iso8601DateTime`.\n"
        "- `NumericalFunctions`: `sum`, `min`, `max`, `abs`; `TradeStudies`: `TradeStudy`, `MaximizeObjective`, `MinimizeObjective`.\n"
        "- Do NOT reference `SI::ms`, `SI::deg`, `NumericalFunctions::prod`, or `NumericalFunctions::sqrt` (unavailable in Pilot 0.63.1); define custom units/constraints locally when needed."
    )


def load_pool0_cards(pool0_path: Path | None = None) -> list[dict[str, Any]]:
    """Load the 18 abstract Pool 0 syntax cards."""
    path = pool0_path or DEFAULT_POOL0_PATH
    if not path.is_file():
        raise FileNotFoundError(f"Pool 0 syntax cards file not found: {path}")
    cards: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            cards.append(json.loads(line))
    return cards


def select_pool0_cards(
    *,
    requirement_prompt: str,
    diagnostics: list[dict[str, Any]] | None = None,
    max_cards: int = 3,
    dynamic: bool = True,
    pool0_path: Path | None = None,
) -> list[dict[str, Any]]:
    """
    Select up to `max_cards` abstract syntax cards from Pool 0.

    When `dynamic=False`, returns the fixed baseline 3 cards (`pool0_card_06`, `13`, `16`).
    When `dynamic=True`, scores cards strictly from `requirement_prompt` + `diagnostics`.
    """
    cards = load_pool0_cards(pool0_path)
    by_id = {c["card_id"]: c for c in cards}

    if not dynamic:
        return [by_id[cid] for cid in FEW_SHOT_CARD_IDS if cid in by_id][:max_cards]

    diag_text = " ".join(str(d.get("message") or "") for d in (diagnostics or []))
    query = f"{requirement_prompt}\n{diag_text}"

    scored: list[tuple[float, str]] = []
    for cid, rules in _CARD_PATTERNS.items():
        if cid not in by_id:
            continue
        score = 0.0
        for pat, weight in rules:
            hits = len(pat.findall(query))
            if hits:
                score += weight * min(hits, 3)
        if score > 0.0:
            scored.append((score, cid))

    # Deterministic descending score, tie-breaking on card_id ascending.
    scored.sort(key=lambda item: (-item[0], item[1]))
    chosen_ids: list[str] = []
    for _, cid in scored:
        if cid not in chosen_ids:
            chosen_ids.append(cid)
        if len(chosen_ids) >= max_cards:
            break

    # Pad up to `max_cards` from the static neutral set if fewer cues matched.
    for fallback_cid in FEW_SHOT_CARD_IDS:
        if len(chosen_ids) >= max_cards:
            break
        if fallback_cid in by_id and fallback_cid not in chosen_ids:
            chosen_ids.append(fallback_cid)

    return [by_id[cid] for cid in chosen_ids[:max_cards]]
