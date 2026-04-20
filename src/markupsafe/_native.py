"""Pure-Python HTML escape implementation.

Uses :data:`_ESCAPE_MAP` to define character-to-entity replacements.
The mapping is applied sequentially via :func:`str.replace` calls.
"""

# Character-to-entity mapping for HTML escaping.
_ESCAPE_MAP: dict[str, str] = {
    "&": "&amp;",
    ">": "&gt;",
    "<": "&lt;",
    "'": "&#39;",
    '"': "&#34;",
}


def _escape_inner(s: str, /) -> str:
    """Replace HTML-unsafe characters using :data:`_ESCAPE_MAP`.

    Escape ``&`` first so entity prefixes introduced by later replacements
    are not re-escaped, regardless of map ordering.
    """
    if "&" in _ESCAPE_MAP:
        s = s.replace("&", _ESCAPE_MAP["&"])

    for char, entity in _ESCAPE_MAP.items():
        if char == "&":
            continue

        s = s.replace(char, entity)

    return s
