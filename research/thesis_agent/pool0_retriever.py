"""
M1: Fixed Okapi BM25 dynamic Pool 0 retriever (`k1=1.5, b=0.75`) and verified Pilot 0.63.1 library guide.

Strictly uses ONLY the input `requirement_prompt` text and live Pilot `diagnostics`
messages. Never reads reference model metadata (`grammar_tags`, `entity_count`, etc.).
All aliases come strictly from generic SysML v2 language constructs.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from hashlib import sha256
from pathlib import Path
from typing import Any

from research.eval.prompts import DEFAULT_POOL0_PATH, FEW_SHOT_CARD_IDS

INDEX_VERSION = "okapi_bm25_v1"
BM25_K1 = 1.5
BM25_B = 0.75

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

# Generic SysML v2 concrete-syntax keywords extracted from Pool 0 card source code
_SYSML_KEYWORDS: frozenset[str] = frozenset(
    {
        "package",
        "import",
        "private",
        "public",
        "part",
        "item",
        "attribute",
        "port",
        "connection",
        "connect",
        "interface",
        "flow",
        "stream",
        "action",
        "perform",
        "state",
        "exhibit",
        "entry",
        "do",
        "exit",
        "transition",
        "accept",
        "after",
        "first",
        "then",
        "fork",
        "join",
        "decide",
        "merge",
        "if",
        "else",
        "constraint",
        "assert",
        "require",
        "assume",
        "requirement",
        "subject",
        "satisfy",
        "calc",
        "return",
        "allocation",
        "allocate",
        "verification",
        "analysis",
        "objective",
        "verify",
        "enum",
        "def",
        "bind",
        "in",
        "out",
        "inout",
        "end",
        "default",
        "abstract",
        "variation",
        "variant",
        "ref",
        "isq",
        "si",
        "scalarvalues",
        "time",
    }
)

_STOPWORDS: frozenset[str] = frozenset(
    {
        "a",
        "an",
        "the",
        "and",
        "or",
        "of",
        "to",
        "for",
        "with",
        "from",
        "by",
        "on",
        "at",
        "as",
        "be",
        "is",
        "are",
        "must",
        "should",
        "can",
        "not",
        "it",
        "its",
        "that",
        "this",
        "using",
        "into",
        "within",
        "between",
        "error",
        "line",
        "column",
        "resolve",
        "reference",
        "couldn",
        "could",
        "no",
        "viable",
        "alternative",
        "input",
        "mismatched",
        "expecting",
        "missing",
        "extraneous",
        "eof",
    }
)

# Generic SysML v2 construct normalization aliases only (no task/domain terms).
_CONSTRUCT_ALIASES: dict[str, tuple[str, ...]] = {
    "def": ("definition",),
    "defs": ("definition",),
    "definitions": ("definition",),
    "usages": ("usage",),
    "attributes": ("attribute",),
    "parts": ("part",),
    "items": ("item",),
    "ports": ("port",),
    "flows": ("flow",),
    "connections": ("connection",),
    "interfaces": ("interface",),
    "actions": ("action",),
    "states": ("state",),
    "transitions": ("transition",),
    "constraints": ("constraint",),
    "requirements": ("requirement",),
    "allocations": ("allocation",),
    "enumerations": ("enumeration", "enum"),
    "enum": ("enumeration",),
    "calculations": ("calculation", "calc"),
    "calc": ("calculation",),
    "verifications": ("verification",),
    "analyses": ("analysis",),
    "specializations": ("specialization",),
    "redefinitions": ("redefinition",),
    "multiplicities": ("multiplicity",),
    "quantities": ("quantity",),
    "units": ("unit",),
    "occurrence": ("part", "item"),
    "typed": ("type", "definition"),
    "conjugate": ("conjugated",),
    "conjugates": ("conjugated",),
    "branching": ("branch", "decide"),
    "branches": ("branch", "decide"),
    "guarded": ("guard",),
    "guards": ("guard",),
    "parameters": ("parameter",),
    "bindings": ("binding", "bind"),
    "bind": ("binding",),
    "connect": ("connection",),
    "allocate": ("allocation",),
    "verify": ("verification",),
    "satisfy": ("requirement", "traceability"),
}

_CAMEL_SPLIT_RE = re.compile(r"([a-z0-9])([A-Z])")
_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9]*")
_COMMENT_RE = re.compile(r"//[^\r\n]*|/\*[\s\S]*?\*/")
_STRING_RE = re.compile(r'"(?:\\.|[^"\\])*"')


def _tokenize_text(text: str) -> list[str]:
    """Deterministic lowercase tokenizer with snake_case/camelCase splitting and SysML construct aliases."""
    if not text:
        return []
    # Map explicit SysML concrete operators to canonical construct tokens before stripping punctuation
    expanded = (
        text.replace(":>>", " redefinition ")
        .replace(":>", " specialization ")
        .replace("~", " conjugated ")
        .replace("::", " ")
        .replace("_", " ")
    )
    expanded = _CAMEL_SPLIT_RE.sub(r"\1 \2", expanded).lower()
    tokens: list[str] = []
    for raw in _TOKEN_RE.findall(expanded):
        if raw in _STOPWORDS or len(raw) < 2:
            continue
        aliases = _CONSTRUCT_ALIASES.get(raw)
        if aliases:
            tokens.extend(aliases)
        else:
            tokens.append(raw)
    return tokens


def _extract_sysml_source_keywords(sysml_source: str) -> list[str]:
    """Extract only generic SysML v2 keywords and operators from card source (ignoring dummy identifiers)."""
    cleaned = _STRING_RE.sub(" ", _COMMENT_RE.sub(" ", sysml_source or ""))
    out: list[str] = []
    if ":>>" in cleaned:
        out.append("redefinition")
    if ":>" in cleaned:
        out.append("specialization")
    if "~" in cleaned:
        out.append("conjugated")
    for raw in _TOKEN_RE.findall(cleaned.lower()):
        if raw in _SYSML_KEYWORDS:
            aliases = _CONSTRUCT_ALIASES.get(raw)
            if aliases:
                out.extend(aliases)
            else:
                out.append(raw)
    return out


def _build_card_document(card: dict[str, Any]) -> list[str]:
    """Build deterministic BM25 token list for one Pool 0 card from its own metadata + source keywords."""
    tokens: list[str] = []
    tokens.extend(_tokenize_text(str(card.get("topic") or "")))
    for tag in card.get("grammar_tags") or []:
        tokens.extend(_tokenize_text(str(tag)))
    tokens.extend(_tokenize_text(str(card.get("summary") or "")))
    # Include distinct SysML source keywords once per keyword to avoid long-card length distortion
    src_kws = sorted(set(_extract_sysml_source_keywords(str(card.get("sysml_source") or ""))))
    tokens.extend(src_kws)
    return tokens


def pinned_library_guidance_text() -> str:
    """Return a concise, verified OMG Pilot 0.63.1 standard-library reference."""
    return (
        "OMG SysML v2 Pilot 0.63.1 standard library reference:\n"
        "- Qualify package imports with visibility (`private import ScalarValues::*;`).\n"
        "- Available: `ScalarValues` (Real, Integer, Natural, Positive, String, Boolean), "
        "`ISQ` (MassValue, LengthValue, TimeValue, DurationValue, TemperatureValue, ForceValue, PowerValue, PressureValue, SpeedValue, AccelerationValue, EnergyValue, VolumeValue), "
        "`SI` (m, mm, cm, km, kg, g, s, h, min, rad, N, W, kW, V, A, J, Pa, Hz, L), "
        "`Time` (TimeInstantValue, Iso8601DateTime), `NumericalFunctions` (sum, min, max, abs), `TradeStudies`.\n"
        "- Unavailable in 0.63.1 (do NOT reference): `SI::ms`, `SI::deg`, `NumericalFunctions::prod`, `NumericalFunctions::sqrt`."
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


def _pool0_sha256(pool0_path: Path | None = None) -> str:
    path = pool0_path or DEFAULT_POOL0_PATH
    return sha256(path.read_bytes()).hexdigest() if path.is_file() else ""


def score_pool0_cards_bm25(
    *,
    query_text: str,
    cards: list[dict[str, Any]],
    k1: float = BM25_K1,
    b: float = BM25_B,
) -> list[tuple[float, str]]:
    """Compute Okapi BM25 scores for all cards; deterministic tie-break on `card_id` ascending."""
    q_tokens = _tokenize_text(query_text)
    if not q_tokens or not cards:
        return [(0.0, str(c["card_id"])) for c in sorted(cards, key=lambda x: str(x["card_id"]))]

    docs: dict[str, list[str]] = {str(c["card_id"]): _build_card_document(c) for c in cards}
    n_docs = len(docs)
    avgdl = sum(len(toks) for toks in docs.values()) / max(1, n_docs)

    df: Counter[str] = Counter()
    tf_by_doc: dict[str, Counter[str]] = {}
    for cid, toks in docs.items():
        tf = Counter(toks)
        tf_by_doc[cid] = tf
        for term in tf:
            df[term] += 1

    # Query term frequencies (deduplicated with mild cap so repeated diagnostics do not overwhelm)
    q_counts = Counter(q_tokens)
    scored: list[tuple[float, str]] = []
    for cid in sorted(docs):
        dl = len(docs[cid])
        tf = tf_by_doc[cid]
        score = 0.0
        for term, q_freq in q_counts.items():
            f = tf.get(term, 0)
            if f <= 0:
                continue
            n_q = df[term]
            idf = math.log(1.0 + (n_docs - n_q + 0.5) / (n_q + 0.5))
            denom = f + k1 * (1.0 - b + b * (dl / max(avgdl, 1e-9)))
            score += min(q_freq, 3) * idf * (f * (k1 + 1.0)) / max(denom, 1e-9)
        scored.append((round(score, 6), cid))

    scored.sort(key=lambda item: (-item[0], item[1]))
    return scored


def select_pool0_cards_with_provenance(
    *,
    requirement_prompt: str,
    diagnostics: list[dict[str, Any]] | None = None,
    max_cards: int = 3,
    dynamic: bool = True,
    pool0_path: Path | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """
    Select up to `max_cards` abstract syntax cards from Pool 0 using Okapi BM25
    and return `(cards, provenance)` recording each card's exact selection source & score.
    """
    cards = load_pool0_cards(pool0_path)
    by_id = {str(c["card_id"]): c for c in cards}
    pool_hash = _pool0_sha256(pool0_path)

    if not dynamic:
        chosen = [by_id[cid] for cid in FEW_SHOT_CARD_IDS if cid in by_id][:max_cards]
        return chosen, {
            "index_version": INDEX_VERSION,
            "pool0_sha256": pool_hash,
            "mode": "static_fixed",
            "max_cards": max_cards,
            "selections": [
                {"card_id": str(c["card_id"]), "source": "static_fixed", "bm25_score": None}
                for c in chosen
            ],
        }

    diag_text = " ".join(str(d.get("message") or "") for d in (diagnostics or []))
    query = f"{requirement_prompt}\n{diag_text}" if diag_text.strip() else requirement_prompt
    scored = score_pool0_cards_bm25(query_text=query, cards=cards)

    chosen_ids: list[str] = []
    selections: list[dict[str, Any]] = []
    for score, cid in scored:
        if score <= 0.0:
            continue
        if cid in by_id and cid not in chosen_ids:
            chosen_ids.append(cid)
            selections.append({"card_id": cid, "source": "bm25_dynamic", "bm25_score": score})
        if len(chosen_ids) >= max_cards:
            break

    for fallback_cid in FEW_SHOT_CARD_IDS:
        if len(chosen_ids) >= max_cards:
            break
        if fallback_cid in by_id and fallback_cid not in chosen_ids:
            chosen_ids.append(fallback_cid)
            selections.append({"card_id": fallback_cid, "source": "static_fallback_pad", "bm25_score": 0.0})

    return [by_id[cid] for cid in chosen_ids[:max_cards]], {
        "index_version": INDEX_VERSION,
        "pool0_sha256": pool_hash,
        "mode": "bm25_dynamic",
        "max_cards": max_cards,
        "selections": selections,
    }


def select_pool0_cards(
    *,
    requirement_prompt: str,
    diagnostics: list[dict[str, Any]] | None = None,
    max_cards: int = 3,
    dynamic: bool = True,
    pool0_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Backward-compatible wrapper returning selected Pool 0 cards."""
    cards, _ = select_pool0_cards_with_provenance(
        requirement_prompt=requirement_prompt,
        diagnostics=diagnostics,
        max_cards=max_cards,
        dynamic=dynamic,
        pool0_path=pool0_path,
    )
    return cards
