"""
Fair, neutral, appendix-ready prompt builders and strict content-only code extractor
for Phase 2 baseline evaluation (Zero-Shot, Few-Shot via Pool 0, CoT, Vanilla GCR).
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_POOL0_PATH = REPO_ROOT / "research" / "data" / "processed" / "pool0_syntax_cards.jsonl"

# Fixed 3 Pool 0 card IDs (abstract placeholders only -> 0% domain leakage)
FEW_SHOT_CARD_IDS: tuple[str, ...] = (
    "pool0_card_06",  # conjugated ports (~) & interface connection
    "pool0_card_13",  # exhibited state machine & guarded/timed transitions
    "pool0_card_16",  # requirement with subject/constraint & satisfy traceability
)

FEW_SHOT_CARD_SPECS: dict[str, str] = {
    "pool0_card_06": (
        "Model an abstract assembly SystemA containing two subcomponents: SubsystemB with an "
        "outgoing interface port pSend carrying ItemX, and UnitC with a mating complementary "
        "interface port pRecv. Connect b.pSend to c.pRecv using a typed interface LinkI."
    ),
    "pool0_card_13": (
        "Model an abstract component SystemA with an integer threshold attribute initialized to 5, "
        "exhibiting a state machine lifecycleM starting in stateOff, transitioning on SignalS "
        "when threshold > 0 to stateOn, and returning to stateOff after 10 seconds."
    ),
    "pool0_card_16": (
        "Model an abstract component SystemA with actualMass equal to 18.0, a formal requirement "
        "ReqMassR targeting SystemA and requiring actualMass <= 25.0, and a contextNode where "
        "reqR1 of ReqMassR is satisfied by sysA."
    ),
}

BASE_SYSTEM_PROMPT = """You are an expert systems engineer writing OMG SysML v2 textual notation.
Faithfully and completely model every component, hierarchy level, multiplicity, attribute, physical unit, port, direction, interface, connection, item flow, action, state, transition, constraint, and requirement described in the engineering specification.
Do NOT omit or oversimplify required elements.
Output ONLY complete, self-contained OMG SysML v2 source code enclosed in a single ```sysml ... ``` code block (or raw SysML v2 code with no surrounding text).
Do NOT include explanations, commentary, or extra prose outside the code."""

REPAIR_SYSTEM_PROMPT = """You repair OMG SysML v2 source code using compiler diagnostics.
Return ONLY the complete corrected SysML v2 source code enclosed in a single ```sysml ... ``` code block (or raw SysML v2 code).
Do NOT explain the changes or include commentary outside the code.
CRITICAL:
1. Fix all reported syntax and semantic diagnostics while faithfully preserving every engineering element required by the specification.
2. Do NOT delete, strip, or oversimplify required components, ports, connections, flows, actions, states, constraints, or requirements just to silence compiler errors.
3. Always return the complete file starting with the top-level package wrapper and all required definitions."""

_SYSML_DECL_RE = re.compile(
    r"\b(?:package|part\s+def|port\s+def|item\s+def|attribute\s+def|action\s+def|"
    r"state\s+def|requirement\s+def|constraint\s+def|interface\s+def|connection\s+def|"
    r"allocation\s+def|calc\s+def|enum\s+def|enumeration\s+def|verification\s+def|"
    r"analysis\s+def|occurrence\s+def|view\s+def|metadata\s+def|part|port|item|"
    r"action|state|requirement|constraint|interface|connection|allocation|private\s+import|"
    r"public\s+import|import)\b"
)


def _load_pool0_cards(pool0_path: Path | None = None) -> dict[str, dict[str, Any]]:
    path = pool0_path or DEFAULT_POOL0_PATH
    if not path.is_file():
        raise FileNotFoundError(f"Pool 0 syntax cards file not found: {path}")
    cards: dict[str, dict[str, Any]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        obj = json.loads(line)
        cards[obj["card_id"]] = obj
    return cards


def task_prompt(sample: dict[str, Any]) -> str:
    """Use identical task-visible revision context in all generation and repair arms."""
    inp = sample["input"]
    prompt = inp["requirement_prompt"]
    base = inp.get("base_sysml")
    legacy = inp.get("base_model_source")
    if base is not None and legacy is not None and base != legacy:
        raise ValueError("Conflicting base models")
    if base is None:
        base = legacy
    if base is None and sample.get("task_type") != "revise":
        return prompt
    if not isinstance(base, str) or not base.strip():
        raise ValueError("A revision requires nonempty input.base_sysml")
    return f"{prompt}\n\nBase model to revise:\n```sysml\n{base}\n```"


def build_zero_shot_messages(requirement_prompt: str) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": BASE_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                "Engineering specification:\n\n"
                f"{requirement_prompt.strip()}\n\n"
                "Generate the complete OMG SysML v2 source code only."
            ),
        },
    ]


def build_few_shot_messages(
    requirement_prompt: str,
    pool0_path: Path | None = None,
) -> list[dict[str, str]]:
    cards = _load_pool0_cards(pool0_path)
    demo_blocks: list[str] = []
    for idx, cid in enumerate(FEW_SHOT_CARD_IDS, start=1):
        card = cards[cid]
        spec = FEW_SHOT_CARD_SPECS[cid]
        src = card["sysml_source"].strip()
        demo_blocks.append(
            f"### Reference Syntax Example {idx}\n"
            f"Specification: {spec}\n"
            f"SysML v2:\n```sysml\n{src}\n```"
        )
    demos_text = "\n\n".join(demo_blocks)
    return [
        {"role": "system", "content": BASE_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                "Follow the OMG SysML v2 syntax conventions shown in these abstract reference examples:\n\n"
                f"{demos_text}\n\n"
                "Now write the complete OMG SysML v2 model for the following engineering specification:\n\n"
                f"{requirement_prompt.strip()}\n\n"
                "Generate the complete OMG SysML v2 source code only."
            ),
        },
    ]


def build_cot_messages(requirement_prompt: str) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": BASE_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                "Engineering specification:\n\n"
                f"{requirement_prompt.strip()}\n\n"
                "Before writing the final code, think carefully step by step through these 4 systems-engineering checks:\n"
                "1. Structure & Quantities: top-level package, standard library imports (ScalarValues, ISQ, SI, NumericalFunctions, Time if needed), definitions, nested usages, multiplicities, attributes, and units.\n"
                "2. Interfaces & Flows: item definitions, directional ports (in/out), conjugated mating ports (~), structural connections, interface definitions/usages, and item flows.\n"
                "3. Behavior & States: action definitions/usages, control nodes/successions (first ... then ...), state machines, entry/do/exit actions, triggers, guards, and transitions.\n"
                "4. Constraints & Requirements: calculations, constraint definitions/assertions, requirement definitions/usages (subject, assume/require constraint), and satisfy/verify traces.\n\n"
                "After completing your reasoning, output ONLY the complete OMG SysML v2 source code."
            ),
        },
    ]


def _render_diagnostic(index: int, diag: dict[str, Any]) -> str:
    loc = ""
    if diag.get("line") is not None:
        loc = f" line={diag['line']}"
        if diag.get("column") is not None:
            loc += f" column={diag['column']}"
    return (
        f"{index}. [{diag.get('kind', 'unknown')}/{diag.get('severity', 'unknown')}]"
        f"{loc}: {diag.get('message', '')}"
    )


def build_repair_messages(
    *,
    requirement_prompt: str,
    current_source: str,
    diagnostics: list[dict[str, Any]],
) -> list[dict[str, str]]:
    rendered = "\n".join(
        _render_diagnostic(i, d) for i, d in enumerate(diagnostics, start=1)
    )
    return [
        {"role": "system", "content": REPAIR_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                "Original engineering specification:\n"
                f"{requirement_prompt.strip()}\n\n"
                "Current SysML v2 source:\n"
                f"```sysml\n{current_source.strip()}\n```\n\n"
                "OMG Pilot 0.63.1 compiler diagnostics:\n"
                f"{rendered or '(no diagnostics provided)'}\n\n"
                "Repair all compiler errors while preserving all required engineering elements. "
                "Return ONLY the complete corrected OMG SysML v2 source code."
            ),
        },
    ]


def extract_sysml_source(content: str | None) -> tuple[str, bool]:
    """
    Strictly extract SysML v2 code from `message.content` ONLY.
    Strips closed `<think>...</think>` reasoning blocks and parses markdown code fences
    using a strict line-anchored state machine so inline backticks in prose never corrupt
    block matching. Returns `(source_code, extraction_success)`.
    """
    if not isinstance(content, str) or not content.strip():
        return "", False

    stripped = re.sub(r"<think>[\s\S]*?</think>", "", content, flags=re.IGNORECASE).strip()
    if not stripped:
        return "", False

    # 1. Line-anchored markdown code fences (immune to inline backticks or odd fence counts in prose)
    fence_re = re.compile(r"^\s*```([A-Za-z0-9_-]*)\s*$")
    allowed_langs = {"", "sysml", "kerml", "text"}
    closed_blocks: list[tuple[str, str]] = []
    in_fence = False
    cur_lang = ""
    cur_lines: list[str] = []

    for line in stripped.splitlines():
        m_fence = fence_re.match(line)
        if m_fence:
            tag = m_fence.group(1).strip().lower()
            if not in_fence:
                in_fence = True
                cur_lang = tag
                cur_lines = []
            elif tag == "":
                closed_blocks.append((cur_lang, "\n".join(cur_lines).strip()))
                in_fence = False
                cur_lang = ""
                cur_lines = []
            else:
                # A tagged fence line inside an unclosed block starts a new fenced block.
                closed_blocks.append((cur_lang, "\n".join(cur_lines).strip()))
                cur_lang = tag
                cur_lines = []
        elif in_fence:
            cur_lines.append(line)

    if in_fence and cur_lines:
        closed_blocks.append((cur_lang, "\n".join(cur_lines).strip()))

    if closed_blocks:
        sysml_blocks = [
            body
            for lang, body in closed_blocks
            if lang in allowed_langs and body and _SYSML_DECL_RE.search(body)
        ]
        if sysml_blocks:
            return sysml_blocks[-1], True
        any_sysml = [body for _, body in closed_blocks if body and _SYSML_DECL_RE.search(body)]
        if any_sysml:
            return any_sysml[-1], True
        first_nonempty = next((body for _, body in closed_blocks if body), "")
        return (first_nonempty, bool(_SYSML_DECL_RE.search(first_nonempty)))

    # 3. Unfenced raw code (strip leading prose before package/definition)
    m = _SYSML_DECL_RE.search(stripped)
    if not m:
        return "", False

    pkg_idx = stripped.find("package ")
    if pkg_idx > 0:
        candidate = stripped[pkg_idx:].strip()
    elif pkg_idx == 0:
        candidate = stripped
    else:
        candidate = stripped[m.start():].strip()

    # Strip trailing commentary after last closing brace if clearly prose
    last_brace = candidate.rfind("}")
    if last_brace != -1 and last_brace < len(candidate) - 1:
        trailing = candidate[last_brace + 1 :].strip()
        if trailing and not trailing.startswith("//") and not trailing.startswith("/*"):
            candidate = candidate[: last_brace + 1].strip()

    return candidate, bool(_SYSML_DECL_RE.search(candidate))
