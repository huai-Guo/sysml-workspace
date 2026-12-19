"""Conservative proposal intersection, before compilation. No answer-key access."""

from difflib import SequenceMatcher

from research.thesis_agent.fidelity_graph import _TOKEN


def apply_edits(source, edits):
    if not isinstance(edits, list):
        raise TypeError("list required")
    for pair in edits:
        if (
            not isinstance(pair, list)
            or len(pair) != 2
            or not all(isinstance(t, str) for t in pair)
        ):
            raise ValueError("bad edit")
        old, new = pair
        if not old or source.count(old) != 1:
            raise ValueError("nonunique edit")
        source = source.replace(old, new)
    return source


def deltas(base, proposal):
    # Include comments in alignment to preserve unaffected source bytes.
    orig = [t.group() for t in _TOKEN.finditer(base)]
    spans = list(_TOKEN.finditer(proposal))
    new = [t.group() for t in spans]
    edits = {}
    for tag, i, j, a, b in SequenceMatcher(
        None, orig, new, autojunk=False
    ).get_opcodes():
        if tag == "equal":
            continue
        value = proposal[spans[a].start() : spans[b - 1].end()] if b > a else ""
        edits[(i, j, tuple(new[a:b]))] = value
    return edits


def merge(base, first, second):
    # Agree on the entire revision, ignoring whitespace but preserving comments.
    def sequence(source):
        return [t.group() for t in _TOKEN.finditer(source)]

    if sequence(first) == sequence(second):
        return first, first
    if first == base or second == base:
        return base, base
    left, right = deltas(base, first), deltas(base, second)
    spans = list(_TOKEN.finditer(base))
    result = base
    for key in sorted(left.keys() & right.keys(), reverse=True):
        i, j, _ = key
        a = spans[i].start() if i < len(spans) else len(base)
        b = spans[j - 1].end() if j > i else a
        value = left[key]
        # Prevent accidental token fusion; keep qualified/numeric tokens intact.
        if value and a and result[a - 1].isalnum() and value[0].isalnum():
            value = " " + value
        if value and b < len(result) and result[b].isalnum() and value[-1].isalnum():
            value += " "
        result = result[:a] + value + result[b:]
    return result, base
