"""
Phase 1 (D4): Prompt Quality, Zero-Syntax-Leakage, and Semantic Coverage Gate.

Validates Split 1 (90-160 words) and Split 2B Revise (40-130 words) English
engineering requirement prompts against strict anti-leakage and coverage rules.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
INTERIM_DIR = REPO_ROOT / "research" / "data" / "interim"
DEFAULT_PROMPTS_PATH = REPO_ROOT / "research" / "data_pipeline" / "d4_split1_prompts.json"
DEFAULT_CANDIDATES_PATH = INTERIM_DIR / "split1_candidates_admitted.jsonl"

FORBIDDEN_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "def_keyword",
        re.compile(
            r"\b(?:part|port|item|action|state|attribute|requirement|constraint|"
            r"connection|interface|allocation|occurrence|calc|calculation|"
            r"enumeration|enum|metadata|view|viewpoint|rendering|concern|"
            r"analysis|verification|use\s+case)\s+def\b",
            re.IGNORECASE,
        ),
    ),
    (
        "usage_keyword",
        re.compile(
            r"\b(?:part|port|item|action|state|attribute|requirement|constraint|"
            r"connection|interface|allocation)\s+usage\b",
            re.IGNORECASE,
        ),
    ),
    ("language_name", re.compile(r"\b(?:sysml|kerml)\b", re.IGNORECASE)),
    ("syntax_operator", re.compile(r":>>|:>|::|~(?=[A-Za-z_])")),
    (
        "package_phrase",
        re.compile(
            r"\bpackage\s+named\b|\bin\s+the\s+package\b|\bpackage\s+[A-Z][A-Za-z0-9_]*\b",
            re.IGNORECASE,
        ),
    ),
    (
        "import_stmt",
        re.compile(r"\b(?:private\s+|public\s+)?import\s+[A-Za-z_]", re.IGNORECASE),
    ),
    (
        "grammar_phrase",
        re.compile(
            r"\b(?:redefines|subsets|specializes|ref\s+part|in\s+item|out\s+item|"
            r"inout\s+item|first\s+[A-Za-z_]\w*\s+then)\b",
            re.IGNORECASE,
        ),
    ),
    ("code_punctuation", re.compile(r"[`{};]")),
]

SYSML_STOPWORDS = {
    "scalar", "values", "real", "integer", "natural", "positive", "string", "boolean",
    "isq", "si", "true", "false", "null", "doc", "comment", "about", "private", "public",
    "import", "package", "part", "def", "port", "item", "in", "out", "inout", "attribute",
    "action", "state", "transition", "first", "then", "accept", "if", "do", "entry", "exit",
    "requirement", "constraint", "require", "assume", "satisfy", "by", "subject", "connect",
    "to", "from", "flow", "of", "interface", "connection", "bind", "allocate", "allocation",
    "calc", "return", "enum", "enumeration", "ref", "abstract", "variation", "variant",
    "individual", "snapshot", "timeslice", "exhibit", "perform", "assert", "verify",
    "verification", "objective", "frame", "concern", "stakeholder", "actor", "metadata",
    "alias", "for", "end", "redefines", "subsets", "default", "derived", "ordered",
    "nonunique", "readonly", "all", "via", "send", "decide", "merge", "fork", "join",
    "done", "terminate", "assign", "while", "loop", "until", "else", "and", "or", "not",
    "xor", "implies", "as", "meta", "hastype", "istype", "locale", "language", "rep",
    "filter", "expose", "render", "view", "viewpoint", "rendering", "use", "case",
    "analysis", "dependency", "succession", "message", "event", "occurrence", "after",
    "at", "when", "new", "self", "that", "this", "standard", "library", "model", "models",
    "example", "examples", "test", "tests", "base", "type", "types", "value", "id",
}

ASPECT_CUES: dict[str, set[str]] = {
    "state_machine": {"state", "states", "mode", "modes", "transition", "transitions", "trigger", "triggers", "phase", "phases", "lifecycle"},
    "conjugated_port": {"port", "ports", "interface", "interfaces", "connector", "connectors", "input", "output", "mating", "direction", "directional", "conjugate", "complementary", "paired"},
    "port": {"port", "ports", "interface", "interfaces", "connector", "connectors", "input", "output", "bidirectional", "endpoint"},
    "requirement": {"requirement", "requirements", "must", "shall", "constraint", "constraints", "satisfy", "satisfied", "verify", "verification", "compliance", "criteria", "criterion"},
    "constraint": {"constraint", "constraints", "limit", "limits", "threshold", "bound", "bounds", "must", "shall", "equation", "formula", "exceed", "minimum", "maximum"},
    "flow": {"flow", "flows", "transfer", "transfers", "transmit", "transmits", "exchange", "route", "routed", "stream", "deliver", "delivered", "pass", "passes", "carry", "carries", "signal", "signals", "data", "power", "fluid", "energy"},
    "action": {"action", "actions", "step", "steps", "sequence", "process", "perform", "performs", "execute", "executes", "operation", "operations", "workflow", "activity", "activities", "behavior", "behaviors", "task", "tasks"},
}


def strip_comments_for_tokens(text: str) -> str:
    t = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    t = re.sub(r"//[^\n]*", " ", t)
    return t


def split_identifier_words(ident: str) -> list[str]:
    parts = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", ident).replace("_", " ").split()
    out: list[str] = []
    for p in parts:
        w = p.lower()
        if len(w) >= 3 and w not in SYSML_STOPWORDS and not w.isdigit():
            out.append(w)
    return out


def extract_domain_words(sysml_source: str) -> set[str]:
    cleaned = strip_comments_for_tokens(sysml_source)
    idents = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", cleaned)
    words: set[str] = set()
    for ident in idents:
        words.update(split_identifier_words(ident))
    return words


def find_forbidden_leaks(prompt: str) -> list[str]:
    hits: list[str] = []
    for label, pattern in FORBIDDEN_PATTERNS:
        m = pattern.search(prompt)
        if m:
            hits.append(f"{label}:{m.group(0)!r}")
    return hits


def check_prompt(
    sample_id: str,
    prompt: str,
    ref_record: dict[str, Any] | None = None,
    min_words: int = 90,
    max_words: int = 160,
    require_aspect_cues: bool = True,
) -> dict[str, Any]:
    text = prompt.strip()
    words = text.split()
    word_count = len(words)
    leaks = find_forbidden_leaks(text)

    errors: list[str] = []
    if word_count < min_words or word_count > max_words:
        errors.append(f"word_count={word_count} outside [{min_words}, {max_words}]")
    if leaks:
        errors.append(f"forbidden_leaks={leaks}")

    prompt_tokens = {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9_-]*", text)}
    prompt_stems = {w[:5] for w in prompt_tokens if len(w) >= 4}

    domain_overlap_ratio = 1.0
    missing_aspects: list[str] = []
    if ref_record is not None:
        src = str((ref_record.get("reference") or {}).get("sysml_source") or "")
        dom_words = extract_domain_words(src)
        if dom_words:
            matched = sum(
                1
                for dw in dom_words
                if dw in prompt_tokens or dw[:5] in prompt_stems or any(dw in pt or pt in dw for pt in prompt_tokens if len(pt) >= 4)
            )
            domain_overlap_ratio = round(matched / len(dom_words), 3)
            if matched == 0 and len(dom_words) >= 3:
                errors.append("zero_domain_term_overlap")

        if require_aspect_cues:
            tags = (ref_record.get("metadata") or {}).get("grammar_tags") or []
            for tag in tags:
                cues = ASPECT_CUES.get(tag)
                if cues and not (prompt_tokens & cues):
                    missing_aspects.append(tag)
            if missing_aspects:
                errors.append(f"missing_aspect_cues={missing_aspects}")

    return {
        "sample_id": sample_id,
        "ok": len(errors) == 0,
        "word_count": word_count,
        "leaks": leaks,
        "domain_overlap_ratio": domain_overlap_ratio,
        "missing_aspects": missing_aspects,
        "errors": errors,
    }


def main() -> int:
    prompts_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PROMPTS_PATH
    candidates_path = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_CANDIDATES_PATH

    if not prompts_path.is_file():
        print(f"ERROR: Prompts file not found: {prompts_path}", file=sys.stderr)
        return 2
    if not candidates_path.is_file():
        print(f"ERROR: Candidates file not found: {candidates_path}", file=sys.stderr)
        return 2

    prompts: dict[str, str] = json.loads(prompts_path.read_text(encoding="utf-8"))
    candidates = [
        json.loads(line)
        for line in candidates_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    cand_map = {r["sample_id"]: r for r in candidates}

    missing_ids = sorted(set(cand_map) - set(prompts))
    extra_ids = sorted(set(prompts) - set(cand_map))
    if missing_ids or extra_ids:
        print(f"ERROR: ID mismatch! missing={missing_ids}, extra={extra_ids}", file=sys.stderr)
        return 1

    results = [check_prompt(sid, prompts[sid], cand_map[sid]) for sid in cand_map]
    failed = [r for r in results if not r["ok"]]
    word_counts = sorted(r["word_count"] for r in results)
    overlaps = [r["domain_overlap_ratio"] for r in results]

    summary = {
        "total": len(results),
        "passed": len(results) - len(failed),
        "failed": len(failed),
        "word_count_min": word_counts[0],
        "word_count_median": word_counts[len(word_counts) // 2],
        "word_count_max": word_counts[-1],
        "domain_overlap_min": min(overlaps),
        "domain_overlap_mean": round(sum(overlaps) / len(overlaps), 3),
    }
    print(json.dumps(summary, indent=2))
    if failed:
        print("\n--- FAILED ITEMS ---")
        for f in failed:
            print(json.dumps(f))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
