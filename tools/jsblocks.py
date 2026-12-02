"""Locate and replace top-level JS literals inside the single-file HTML bundle.

The bundle is one huge IIFE. Data literals are huge arrays/objects that may contain
brackets inside Chinese strings, so a naive `find('];')` is unsafe. This scanner walks
the source while tracking string state, escapes and nesting depth.
"""

QUOTES = "'\"`"


def find_literal(src, marker, stop_at=0):
    """Return (start, end) offsets of the literal assigned after `marker`.

    `marker` must be like "const HISTORICAL_ROWS_ALL" (no trailing '=').
    The scan starts at the first '[' or '{' after the marker and ends at the matching
    closing bracket. Returns None when the marker is missing.
    """
    i = src.find(marker, stop_at)
    if i < 0:
        return None
    eq = src.find('=', i + len(marker))
    if eq < 0:
        return None
    j = eq + 1
    while j < len(src) and src[j] not in '[{':
        if src[j] not in ' \t\r\n':
            return None
        j += 1
    start = j
    opener = src[j]
    closer = ']' if opener == '[' else '}'
    depth = 0
    quote = None
    k = j
    n = len(src)
    while k < n:
        c = src[k]
        if quote:
            if c == '\\':
                k += 2
                continue
            if c == quote:
                quote = None
            k += 1
            continue
        if c in QUOTES:
            quote = c
            k += 1
            continue
        if c == opener:
            depth += 1
        elif c == closer:
            depth -= 1
            if depth == 0:
                return (start, k + 1)
        k += 1
    return None


def replace_literal(src, marker, new_literal):
    """Replace the literal following `marker` with `new_literal` (a JS source string)."""
    span = find_literal(src, marker)
    if span is None:
        raise KeyError('literal not found: ' + marker)
    a, b = span
    return src[:a] + new_literal + src[b:]


def read_literal(src, marker):
    span = find_literal(src, marker)
    if span is None:
        raise KeyError('literal not found: ' + marker)
    a, b = span
    return src[a:b]
