#!/usr/bin/env python3
"""Initialize SKILL.md for a single-skill repository."""

from __future__ import annotations

import argparse
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Sequence

SKILL_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
MAX_TEMPLATE_BYTES = 1_048_576
PLACEHOLDER_PATTERNS = (
    re.compile(r"\{\{[^{}\n]+\}\}"),
    re.compile(r"\$\{[^{}\n]+\}"),
    re.compile(r"<skill-name>", re.IGNORECASE),
    re.compile(r"\b(TODO|CHANGEME|FIXME|YOUR_NAME|YOUR_DESCRIPTION)\b"),
)
DEFAULT_TEMPLATE = """---
name: {{SKILL_NAME}}
description: {{SKILL_DESCRIPTION}}
author: {{SKILL_AUTHOR}}
---

# {{SKILL_NAME}}

{{SKILL_DESCRIPTION}}
"""


class InitError(ValueError):
    """Raised when CLI input or template data is invalid."""


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Initialize SKILL.md from a safe template flow.",
        epilog=(
            "Examples:\n"
            "  uv run python tools/init_skill.py my-skill --description 'Example'\n"
            "  uv run python tools/init_skill.py my-skill --template docs/SKILL.template.md --force"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("skill_name", help="Skill name in lowercase kebab-case.")
    parser.add_argument("--description", default="", help="Optional skill description.")
    parser.add_argument("--author", default="", help="Optional skill author.")
    parser.add_argument("--template", type=Path, help="Optional template file path.")
    parser.add_argument("--output", type=Path, default=Path("SKILL.md"), help="Output file path.")
    parser.add_argument(
        "--repo-root",
        "--root",
        type=Path,
        default=Path("."),
        help="Repository root used for path safety checks (default: current directory).",
    )
    parser.add_argument("--force", action="store_true", help="Overwrite existing output file.")
    return parser.parse_args(argv)


def ensure_skill_name(name: str) -> str:
    if not (2 <= len(name) <= 64) or not SKILL_NAME_PATTERN.fullmatch(name):
        raise InitError(
            f"Invalid skill name '{name}'. Use lowercase kebab-case (2-64 chars), "
            "for example: my-skill."
        )
    return name


def resolve_repo_root(repo_root: Path) -> Path:
    resolved = repo_root.resolve(strict=False)
    if not resolved.exists() or not resolved.is_dir():
        raise InitError(f"--repo-root must be an existing directory: {repo_root}")
    return resolved


def resolve_within_repo(
    candidate_path: Path,
    repo_root: Path,
    *,
    must_exist: bool,
    flag_name: str,
) -> Path:
    absolute = candidate_path if candidate_path.is_absolute() else (repo_root / candidate_path)
    try:
        resolved = absolute.resolve(strict=must_exist)
    except FileNotFoundError:
        raise InitError(f"{flag_name} does not exist: {candidate_path}") from None
    if not resolved.is_relative_to(repo_root):
        raise InitError(
            f"{flag_name} must stay inside repository root ({repo_root}): {candidate_path}"
        )
    return resolved


def ensure_safe_output(output_path: Path, repo_root: Path, force: bool) -> Path:
    resolved_output = resolve_within_repo(
        output_path,
        repo_root,
        must_exist=False,
        flag_name="--output",
    )
    if resolved_output.exists():
        if resolved_output.is_symlink():
            raise InitError(f"Refusing to overwrite symlink output: {output_path}")
        if resolved_output.is_dir():
            raise InitError(f"--output must point to a file, not a directory: {output_path}")
        if not force:
            raise InitError(f"Output already exists: {output_path}. Re-run with --force.")
    resolved_output.parent.mkdir(parents=True, exist_ok=True)
    return resolved_output


def load_template(template_path: Path | None, repo_root: Path) -> str:
    if template_path is None:
        return DEFAULT_TEMPLATE
    resolved_template = resolve_within_repo(
        template_path,
        repo_root,
        must_exist=True,
        flag_name="--template",
    )
    if not resolved_template.is_file():
        raise InitError(f"--template must point to a file: {template_path}")
    if resolved_template.stat().st_size > MAX_TEMPLATE_BYTES:
        raise InitError(f"Template is too large (> {MAX_TEMPLATE_BYTES} bytes): {template_path}")
    try:
        return resolved_template.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise InitError(f"Template must be UTF-8 text: {template_path}") from exc


def apply_replacements(template: str, skill_name: str, description: str, author: str) -> str:
    replacement_pairs = {
        "{{SKILL_NAME}}": skill_name,
        "{{skill_name}}": skill_name,
        "${SKILL_NAME}": skill_name,
        "<skill-name>": skill_name,
        "{{SKILL_DESCRIPTION}}": description,
        "{{skill_description}}": description,
        "${SKILL_DESCRIPTION}": description,
        "{{SKILL_AUTHOR}}": author,
        "{{skill_author}}": author,
        "${SKILL_AUTHOR}": author,
        "YOUR_NAME": author,
        "YOUR_DESCRIPTION": description,
    }
    rendered = template
    for token, value in replacement_pairs.items():
        rendered = rendered.replace(token, value)
    return rendered


def find_unresolved_placeholders(content: str) -> list[str]:
    findings: list[str] = []
    for line_number, line in enumerate(content.splitlines(), start=1):
        for pattern in PLACEHOLDER_PATTERNS:
            for match in pattern.finditer(line):
                findings.append(f"line {line_number}: {match.group(0)}")
    return findings


def write_atomic(path: Path, content: str) -> None:
    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            delete=False,
        ) as handle:
            handle.write(content)
            temp_path = Path(handle.name)
        os.replace(temp_path, path)
    finally:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink()


def run(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    repo_root = resolve_repo_root(args.repo_root)
    skill_name = ensure_skill_name(args.skill_name)
    description = args.description.strip() or "No description provided."
    author = args.author.strip() or "Unknown"
    output_path = ensure_safe_output(args.output, repo_root, args.force)
    template = load_template(args.template, repo_root)
    rendered = apply_replacements(template, skill_name, description, author)

    unresolved = find_unresolved_placeholders(rendered)
    if unresolved:
        formatted = "; ".join(unresolved)
        raise InitError(
            "Unresolved placeholders remain after replacement. "
            f"Update the template tokens and retry: {formatted}"
        )

    write_atomic(output_path, rendered)
    try:
        shown_path = output_path.relative_to(repo_root)
    except ValueError:
        shown_path = output_path
    print(f"Created {shown_path} for skill '{skill_name}'.")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    try:
        return run(argv)
    except InitError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        detail = exc.filename or str(exc)
        print(f"Error: {exc.strerror or 'OS error'} ({detail})", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
