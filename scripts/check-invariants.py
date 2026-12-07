import ast
import io
import re
import subprocess
import sys
import tokenize
from collections.abc import Callable, Sequence
from itertools import pairwise
from pathlib import Path

from catalog import AGENTS, HEADING, updated

MAX_LINES = 400
MAX_COMMENTS = 2
SOURCE = {".py", ".sh", ".toml", ".yml", ".yaml", ".json"}
CONFIG = {".toml", ".yml", ".yaml"}
DIRECTIVE = re.compile(r"#\s*(noqa|type:|pyrefly:|pragma:|fmt:|ruff:|pyright:|shellcheck\s)")
QUOTED = re.compile(r"'[^']*'|\"(?:\\.|[^\"\\])*\"")
DOC_OWNERS = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
DASHES = re.compile("[\u2013\u2014]")
PUBLIC_INITS = {
    "epcube_api/__init__.py",
    "epcube_api/models/__init__.py",
    "epcube_api/endpoints/__init__.py",
    "custom_components/epcube/__init__.py",
}

type Rule = Callable[[Sequence[Path]], list[str]]


def tracked() -> list[Path]:
    listing = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [p for p in map(Path, listing.splitlines()) if p.is_file()]


def text_of(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return None


def dashes(files: Sequence[Path]) -> list[str]:
    found: list[str] = []
    for path in files:
        text = text_of(path) or ""
        found.extend(
            f"{path.as_posix()}:{number}: en or em dash - use a hyphen, colon or parentheses"
            for number, line in enumerate(text.splitlines(), 1)
            if DASHES.search(line)
        )
    return found


def source_size(files: Sequence[Path]) -> list[str]:
    sizes = [(p, len(p.read_text(encoding="utf-8").splitlines())) for p in files]
    return [
        f"{p.as_posix()}: {n} lines - split it by responsibility (limit {MAX_LINES})"
        for p, n in sizes
        if p.suffix in SOURCE and n > MAX_LINES
    ]


def barrels(files: Sequence[Path]) -> list[str]:
    return [
        f"{p.as_posix()}: barrel file - import the concrete module instead"
        for p in files
        if p.name == "__init__.py"
        and p.as_posix() not in PUBLIC_INITS
        and p.read_text(encoding="utf-8").strip()
    ]


def catalog(_files: Sequence[Path]) -> list[str]:
    agents = AGENTS.read_text(encoding="utf-8")
    if f"\n{HEADING}\n" not in agents:
        return [f'{AGENTS}: needs a "{HEADING}" section']
    if updated(agents) != agents:
        return [f"{AGENTS}: the catalog is stale - run `uv run python scripts/catalog.py`"]
    return []


def python_comments(code: str) -> list[tuple[int, str]]:
    tokens = tokenize.generate_tokens(io.StringIO(code).readline)
    return [(t.start[0], t.string) for t in tokens if t.type == tokenize.COMMENT]


def hash_comments(code: str) -> list[tuple[int, str]]:
    found: list[tuple[int, str]] = []
    for number, line in enumerate(code.splitlines(), 1):
        bare = QUOTED.sub("", line)
        match = re.search(r"(^|\s)#", bare)
        if match:
            found.append((number, bare[match.end() - 1 :]))
    return found


def docstrings(code: str) -> list[int]:
    return [
        node.body[0].lineno
        for node in ast.walk(ast.parse(code))
        if isinstance(node, DOC_OWNERS)
        and node.body
        and isinstance(node.body[0], ast.Expr)
        and isinstance(node.body[0].value, ast.Constant)
        and isinstance(node.body[0].value.value, str)
    ]


def file_comments(path: Path) -> list[str]:
    name = path.as_posix()
    code = path.read_text(encoding="utf-8")
    found = python_comments(code) if path.suffix == ".py" else hash_comments(code)
    comments = [
        number
        for number, text in found
        if not DIRECTIVE.match(text) and not (number == 1 and text.startswith("#!"))
    ]
    if path.suffix == ".toml" or name.startswith(".github/") or len(path.parts) == 1:
        return [f"{name}:{n}: comment in config - none allowed" for n in comments]
    problems = [
        f"{name}:{line}: docstring - names and types document the code"
        for line in (docstrings(code) if path.suffix == ".py" else [])
    ]
    adjacent = next((b for a, b in pairwise(comments) if b == a + 1), None)
    if adjacent:
        problems.append(f"{name}:{adjacent}: multi-line comment - one line, if it exists at all")
    if len(comments) > MAX_COMMENTS:
        problems.append(f"{name}: {len(comments)} comments (limit {MAX_COMMENTS})")
    return problems


def comments(files: Sequence[Path]) -> list[str]:
    checked = [p for p in files if p.suffix in {".py", ".sh"} | CONFIG]
    return [problem for path in checked for problem in file_comments(path)]


RULES: dict[str, Rule] = {
    "dashes": dashes,
    "source-size": source_size,
    "comments": comments,
    "barrels": barrels,
    "catalog": catalog,
}


def main(selected: Sequence[str]) -> int:
    unknown = [name for name in selected if name not in RULES]
    if unknown:
        print(f"unknown rule {', '.join(unknown)}; rules: {', '.join(RULES)}", file=sys.stderr)
        return 2
    files = tracked()
    violations = [v for name in selected or RULES for v in RULES[name](files)]
    if violations:
        print("✖ check:invariants - AGENTS.md invariant violations:\n", file=sys.stderr)
        print("\n".join(f"  {v}" for v in violations), file=sys.stderr)
        return 1
    print("✓ check:invariants - no violations")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
