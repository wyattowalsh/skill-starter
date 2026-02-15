from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = REPO_ROOT / "tools" / "validate.py"


def run_validate(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT_PATH), *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=False,
    )


def write_clean_skill(path: Path, body: str = "This skill is ready.") -> None:
    path.write_text(
        "---\n"
        "name: demo-skill\n"
        "description: Demo skill\n"
        "author: Alice\n"
        "---\n\n"
        "# demo-skill\n\n"
        f"{body}\n",
        encoding="utf-8",
    )


class ValidateTests(unittest.TestCase):
    def test_happy_path_passes(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            write_clean_skill(root / "SKILL.md")
            result = run_validate(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Validation passed", result.stdout)

    def test_missing_root_skill_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            result = run_validate(Path(temp_dir))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Missing required root file: SKILL.md", result.stderr)

    def test_nested_skill_file_fails_one_skill_invariant(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            write_clean_skill(root / "SKILL.md")
            nested = root / "docs"
            nested.mkdir(parents=True, exist_ok=True)
            write_clean_skill(nested / "SKILL.md")
            result = run_validate(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Additional SKILL.md files found", result.stderr)

    def test_conflicting_skill_artifact_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            write_clean_skill(root / "SKILL.md")
            (root / "skills.md").write_text("duplicate", encoding="utf-8")
            result = run_validate(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Conflicting skill artifacts found", result.stderr)

    def test_placeholder_detection_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            write_clean_skill(root / "SKILL.md", body="TODO: replace this placeholder.")
            result = run_validate(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Unresolved placeholders:", result.stderr)
            self.assertIn("SKILL.md", result.stderr)


if __name__ == "__main__":
    unittest.main()
