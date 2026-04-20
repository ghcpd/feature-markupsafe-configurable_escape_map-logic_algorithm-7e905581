"""Benchmark suite for MarkupSafe escape and Markup operations.

Supports configurable benchmark categories, implementation selection,
pre-run validation, and JSON result output for CI/CD integration.
"""

from __future__ import annotations

import argparse
import subprocess
import sys

import markupsafe
from markupsafe import Markup
from markupsafe import escape
from markupsafe._native import _ESCAPE_MAP

# Escape operation benchmarks: name -> Python expression producing test string
ESCAPE_BENCHMARKS: dict[str, str] = {
    "short escape": '"<strong>Hello, World!</strong>"',
    "long escape": '"Hello, World!" * 1000',
    "short plain": '"Hello, World!"',
    "long plain": '"Hello, World!" * 1000',
    "long suffix": '"<strong>Hello, World!</strong>" + "x" * 100_000',
}

# Per-character benchmarks generated from the escape mapping
for _char, _entity in _ESCAPE_MAP.items():
    _label = f"single {_entity}"
    ESCAPE_BENCHMARKS[_label] = repr(_char * 500)

# Markup class operation benchmarks: name -> (statement, setup)
MARKUP_BENCHMARKS: dict[str, tuple[str, str]] = {
    "format simple": (
        'Markup("<em>{}</em>").format("hello & world")',
        "from markupsafe import Markup",
    ),
    "join short": (
        'Markup(", ").join(["<a>", "<b>", "<c>"])',
        "from markupsafe import Markup",
    ),
    "mod format": (
        'Markup("<em>%s</em>") % ("foo & bar",)',
        "from markupsafe import Markup",
    ),
    "striptags": (
        'Markup("Main &raquo;\\t<em>About</em>").striptags()',
        "from markupsafe import Markup",
    ),
}

# Validation cases: (input, expected_escaped_output)
VALIDATION_CASES: list[tuple[str, str]] = [
    ("", ""),
    ("Hello", "Hello"),
    ("<script>", "&lt;script&gt;"),
    ("a & b", "a &amp; b"),
    ('"quoted"', "&#34;quoted&#34;"),
    ("it's", "it&#39;s"),
    ('<a href="x">&', "&lt;a href=&#34;x&#34;&gt;&amp;"),
]


def validate_escape() -> bool:
    """Validate escape correctness before running benchmarks.

    Runs a set of known input/output pairs through :func:`escape` and
    checks that results match expectations.  Returns ``True`` when all
    checks pass.
    """
    ok = True

    for text, expected in VALIDATION_CASES:
        result = str(escape(text))
        if result != expected:
            print(
                f"VALIDATION FAILED: escape({text!r})\n"
                f"  expected: {expected!r}\n"
                f"  got:      {result!r}",
                file=sys.stderr,
            )
            ok = False

    # Also verify that Markup round-trips correctly
    sample = Markup("<em>%s</em>") % ("test & value",)
    if "test &amp; value" not in str(sample):
        print(
            "VALIDATION FAILED: Markup format round-trip",
            file=sys.stderr,
        )
        ok = False

    return ok


def run_escape_benchmarks(
    implementations: list[str] | None = None,
    json_output: bool = False,
) -> list[dict[str, object]]:
    """Run escape operation benchmarks across implementations.

    :param implementations: List of implementations to benchmark.
        Defaults to ``["native", "speedups"]``.
    :param json_output: If ``True``, capture output instead of printing.
    :return: List of result dicts when *json_output* is ``True``.
    """
    if implementations is None:
        implementations = ["native", "speedups"]

    results: list[dict[str, object]] = []

    for name, s in ESCAPE_BENCHMARKS.items():
        for mod in implementations:
            cmd = [
                sys.executable,
                "-m",
                "pyperf",
                "timeit",
                "--name",
                f"{name} {mod}",
                "-s",
                (
                    "import markupsafe\n"
                    f"from markupsafe._{mod} import _escape_inner\n"
                    "markupsafe._escape_inner = _escape_inner\n"
                    "from markupsafe import escape\n"
                    f"s = {s}"
                ),
                "escape(s)",
            ]

            result = subprocess.run(cmd, capture_output=json_output)
            if json_output:
                results.append(
                    {"name": f"{name} {mod}", "returncode": result.returncode}
                )

    return results


def run_markup_benchmarks(
    json_output: bool = False,
) -> list[dict[str, object]]:
    """Run Markup class operation benchmarks.

    :param json_output: If ``True``, capture output instead of printing.
    :return: List of result dicts when *json_output* is ``True``.
    """
    results: list[dict[str, object]] = []

    for name, (stmt, setup) in MARKUP_BENCHMARKS.items():
        cmd = [
            sys.executable,
            "-m",
            "pyperf",
            "timeit",
            "--name",
            name,
            "-s",
            setup,
            stmt,
        ]

        result = subprocess.run(cmd, capture_output=json_output)
        if json_output:
            results.append({"name": name, "returncode": result.returncode})

    return results


def show_info() -> None:
    """Print implementation and version information."""
    print(f"MarkupSafe implementation: {markupsafe.get_implementation()}")
    print(f"Python: {sys.version}")
    print(f"Escape characters: {', '.join(repr(c) for c in _ESCAPE_MAP)}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="MarkupSafe benchmark suite")
    parser.add_argument(
        "--category",
        choices=["escape", "markup", "all"],
        default="all",
        help="Benchmark category to run (default: all)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Capture results instead of printing live output",
    )
    parser.add_argument(
        "--impl",
        choices=["native", "speedups", "both"],
        default="both",
        help="Implementation to benchmark for escape tests (default: both)",
    )
    parser.add_argument(
        "--info",
        action="store_true",
        help="Display implementation information and exit",
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Validate escape correctness before benchmarking",
    )
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Only run validation, skip benchmarks",
    )
    args = parser.parse_args(argv)

    if args.info:
        show_info()
        return

    if args.validate or args.validate_only:
        if validate_escape():
            print("Validation passed.")
        else:
            print("Validation FAILED.", file=sys.stderr)
            sys.exit(1)
        if args.validate_only:
            return

    implementations = (
        ["native", "speedups"] if args.impl == "both" else [args.impl]
    )

    if args.category in ("escape", "all"):
        run_escape_benchmarks(
            implementations=implementations, json_output=args.json
        )

    if args.category in ("markup", "all"):
        run_markup_benchmarks(json_output=args.json)


if __name__ == "__main__":
    main()
