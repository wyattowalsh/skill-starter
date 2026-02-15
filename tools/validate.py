#!/usr/bin/env python3
"""Validate one-skill structure and unresolved placeholders."""

from __future__ import annotations

import argparse
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

MAX_TEXT_BYTES = 1_048_576
IGNORED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".mypy_cache",
    ".pytest_cache",
}
CONFLICTING_SKILL_FILES = {"skill.md", "skills.md"}
PLACEHOLDER_PATTERNS = (
    re.compile(r"\{\{[^{}\n]+\}\}"),
    re.compile(r"\$\{[^{}\n]+\}"),
    re.compile(r"<skill-name>", re.IGNORECASE),
    re.compile(r"\b(TODO|CHANGEME|FIXME|YOUR_NAME|YOUR_DESCRIPTION)\b"),
)


@dataclass(frozen=True)
class PlaceholderHit:
    file: Path
    line: int
    token: str
    content: str


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate single-skill repo invariants and placeholders.",
    )
    parser.add_argument(
        "repo_root",
        nargs="?",
        default=".",
        help="Repository root to validate (default: current directory).",
    )
    parser.add_argument(
        "--root",
        dest="repo_root_override",
        default=None,
        help="Repository root to validate (alias for positional repo_root).",
    )
    return parser.parse_args(argv)


def resolve_repo_root(repo_root: str) -> Path:
    resolved = Path(repo_root).resolve(strict=False)
    if not resolved.exists() or not resolved.is_dir():
        raise ValueError(f"Repository root is not a directory: {repo_root}")
    return resolved


def iter_repo_files(repo_root: Path) -> Iterable[Path]:
    for directory, dirnames, filenames in os.walk(repo_root, topdown=True, followlinks=False):
        dirnames[:] = [name for name in dirnames if name not in IGNORED_DIRS]
        base_path = Path(directory)
        for filename in filenames:
            yield base_path / filename


def validate_one_skill_invariant(repo_root: Path) -> list[str]:
    errors: list[str] = []
    root_skill = repo_root / "SKILL.md"
    if not root_skill.exists():
        errors.append(
            "Missing required root file: SKILL.md. "
            "Action: run `uv run python tools/init_skill.py <skill-name>`."
        )
    elif not root_skill.is_file():
        errors.append("Root SKILL.md exists but is not a regular file.")

    additional_skill_files: list[Path] = []
    conflicting_files: list[Path] = []
    for path in iter_repo_files(repo_root):
        relative = path.relative_to(repo_root)
        lower_name = relative.name.lower()
        if relative == Path("SKILL.md"):
            continue
        if relative.name == "SKILL.md":
            additional_skill_files.append(relative)
        elif lower_name in CONFLICTING_SKILL_FILES:
            conflicting_files.append(relative)

    if additional_skill_files:
        errors.append("Additional SKILL.md files found (single-skill invariant violation):")
        for path in sorted(additional_skill_files):
            errors.append(f"  - {path}")
    if conflicting_files:
        errors.append("Conflicting skill artifacts found (remove/rename):")
        for path in sorted(conflicting_files):
            errors.append(f"  - {path}")
    return errors


def validate_text_file_size(path: Path) -> str | None:
    size = path.stat().st_size
    if size > MAX_TEXT_BYTES:
        return f"{path.name} is too large for validation ({size} bytes)."
    return None


def find_placeholder_hits(repo_root: Path, path: Path) -> list[PlaceholderHit]:
    size_error = validate_text_file_size(path)
    if size_error:
        raise ValueError(size_error)
    try:
        content = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{path.name} must be UTF-8 encoded text.") from exc

    hits: list[PlaceholderHit] = []
    relative = path.relative_to(repo_root)
    for line_number, line in enumerate(content.splitlines(), start=1):
        for pattern in PLACEHOLDER_PATTERNS:
            for match in pattern.finditer(line):
                hits.append(
                    PlaceholderHit(
                        file=relative,
                        line=line_number,
                        token=match.group(0),
                        content=line.strip(),
                    )
                )
    return hits


def run(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    repo_root = resolve_repo_root(args.repo_root_override or args.repo_root)

    errors = validate_one_skill_invariant(repo_root)

    scan_targets = [repo_root / "SKILL.md", repo_root / "README.md"]
    placeholder_hits: list[PlaceholderHit] = []
    for target in scan_targets:
        if not target.exists() or not target.is_file():
            continue
        try:
            placeholder_hits.extend(find_placeholder_hits(repo_root, target))
        except ValueError as exc:
            errors.append(str(exc))

    if errors:
        print("Validation errors:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)

    if placeholder_hits:
        print("Unresolved placeholders:", file=sys.stderr)
        for hit in placeholder_hits:
            print(f"- {hit.file}:{hit.line}: {hit.token}", file=sys.stderr)
            print(f"  {hit.content}", file=sys.stderr)
        print(
            "Action: replace placeholders with real values before shipping.",
            file=sys.stderr,
        )

    if errors or placeholder_hits:
        print(
            "Validation failed. Fix the reported issues and re-run "
            "`uv run python tools/validate.py`.",
            file=sys.stderr,
        )
        return 1

    print("Validation passed: one-skill invariant and placeholder checks are clean.")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    try:
        return run(argv)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        detail = exc.filename or str(exc)
        print(f"Error: {exc.strerror or 'OS error'} ({detail})", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
