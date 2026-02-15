from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = REPO_ROOT / "tools" / "init_skill.py"


def run_init(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT_PATH), *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=False,
    )


class InitSkillTests(unittest.TestCase):
    def test_happy_path_creates_skill_markdown(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            result = run_init(
                root,
                "demo-skill",
                "--description",
                "Demo skill description.",
                "--author",
                "Alice",
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            generated = (root / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("name: demo-skill", generated)
            self.assertIn("author: Alice", generated)
            self.assertNotIn("{{", generated)

    def test_invalid_skill_name_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            result = run_init(Path(temp_dir), "BadSkill")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("kebab-case", result.stderr)

    def test_missing_template_fails_fast(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            result = run_init(Path(temp_dir), "demo-skill", "--template", "missing.md")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("--template does not exist", result.stderr)

    def test_unresolved_template_placeholders_fail(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            template = root / "SKILL.template.md"
            template.write_text(
                "name: {{SKILL_NAME}}\nowner: {{UNRESOLVED_TOKEN}}\n",
                encoding="utf-8",
            )
            result = run_init(root, "demo-skill", "--template", str(template))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Unresolved placeholders", result.stderr)

    def test_output_path_escape_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            result = run_init(Path(temp_dir), "demo-skill", "--output", "../escape.md")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("must stay inside repository root", result.stderr)


if __name__ == "__main__":
    unittest.main()
