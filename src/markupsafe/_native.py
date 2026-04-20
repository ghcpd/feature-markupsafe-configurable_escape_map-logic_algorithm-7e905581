"""Pure-Python HTML escape implementation.

Uses :data:`_ESCAPE_MAP` to define character-to-entity replacements.
The mapping is applied sequentially via :func:`str.replace` calls.
"""

# Character-to-entity mapping for HTML escaping.  Applied in insertion
# order — the ampersand replacement intentionally comes first so that
# entity ampersands introduced by later replacements are not
# double-escaped.
_ESCAPE_MAP: dict[str, str] = {
    ">": "&gt;",
    "<": "&lt;",
    "'": "&#39;",
    '"': "&#34;",
    "&": "&amp;",
}


def _escape_inner(s: str, /) -> str:
    """Replace HTML-unsafe characters using :data:`_ESCAPE_MAP`."""
    for char, entity in _ESCAPE_MAP.items():
        s = s.replace(char, entity)
    return s
