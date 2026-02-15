#!/usr/bin/env python3
"""End-to-end integration test for skill-starter repository template.

Tests the complete workflow:
1. Initialize skill with init_skill.py
2. Validate repository with validate.py
3. Verify telemetry dry-run readiness

This ensures the template is reproducible and functional.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run_command(cmd: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    """Run command and return result."""
    result = subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )
    if check and result.returncode != 0:
        print(f"Command failed: {' '.join(cmd)}", file=sys.stderr)
        print(f"stdout: {result.stdout}", file=sys.stderr)
        print(f"stderr: {result.stderr}", file=sys.stderr)
        sys.exit(result.returncode)
    return result


def test_init_validate_flow():
    """Test init -> validate workflow in temporary directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        test_root = Path(tmpdir) / "test-skill"
        test_root.mkdir()
        
        # Copy tools directory
        repo_root = Path(__file__).parent.parent.parent
        shutil.copytree(repo_root / "tools", test_root / "tools")
        
        # Create minimal README.md
        (test_root / "README.md").write_text("# Test Skill\n", encoding="utf-8")
        
        print(f"Test directory: {test_root}")
        
        # Step 1: Initialize skill
        print("\n=== Step 1: Initialize skill ===")
        result = run_command(
            [
                sys.executable,
                str(test_root / "tools" / "init_skill.py"),
                "test-skill",
                "--description", "End-to-end test skill",
                "--author", "Test Author",
                "--root", str(test_root),
            ],
            cwd=test_root,
        )
        print(result.stdout)
        
        # Verify SKILL.md was created
        skill_file = test_root / "SKILL.md"
        assert skill_file.exists(), "SKILL.md not created"
        
        content = skill_file.read_text(encoding="utf-8")
        assert "test-skill" in content, "Skill name not in SKILL.md"
        assert "End-to-end test skill" in content, "Description not in SKILL.md"
        print("✓ SKILL.md created successfully")
        
        # Step 2: Validate repository
        print("\n=== Step 2: Validate repository ===")
        result = run_command(
            [
                sys.executable,
                str(test_root / "tools" / "validate.py"),
                "--root", str(test_root),
            ],
            cwd=test_root,
        )
        print(result.stdout)
        assert "Valid single-skill repository" in result.stdout, "Validation failed"
        print("✓ Validation passed")
        
        # Step 3: Verify telemetry dry-run readiness
        print("\n=== Step 3: Verify telemetry dry-run readiness ===")
        
        # Check that .env.example exists in repo root (not test dir)
        env_example = repo_root / ".env.example"
        if env_example.exists():
            env_content = env_example.read_text(encoding="utf-8")
            assert "TELEMETRY_ENABLED" in env_content, "TELEMETRY_ENABLED not in .env.example"
            print("✓ .env.example contains telemetry configuration")
        else:
            print("⚠ .env.example not found in repository (optional for telemetry)")
        
        print("\n=== All integration tests passed ===")


def test_placeholder_detection():
    """Test that placeholder detection works correctly."""
    with tempfile.TemporaryDirectory() as tmpdir:
        test_root = Path(tmpdir) / "placeholder-test"
        test_root.mkdir()
        
        repo_root = Path(__file__).parent.parent.parent
        shutil.copytree(repo_root / "tools", test_root / "tools")
        
        # Create README and SKILL.md with placeholders
        (test_root / "README.md").write_text("# Test\n", encoding="utf-8")
        (test_root / "SKILL.md").write_text(
            "---\nname: test\ndescription: test\n---\n# Test\n<YOUR_NAME> TODO: fix this\n",
            encoding="utf-8",
        )
        
        print("\n=== Testing placeholder detection ===")
        
        # Should fail in strict mode
        result = run_command(
            [
                sys.executable,
                str(test_root / "tools" / "validate.py"),
                "--root", str(test_root),
            ],
            cwd=test_root,
            check=False,
        )
        
        assert result.returncode != 0, "Expected validation to fail with placeholders"
        assert "placeholder" in result.stderr.lower(), "Expected placeholder error message"
        print("✓ Placeholder detection works (strict mode)")
        
        # Should warn in non-strict mode
        result = run_command(
            [
                sys.executable,
                str(test_root / "tools" / "validate.py"),
                "--root", str(test_root),
                "--no-strict",
            ],
            cwd=test_root,
        )
        
        assert result.returncode == 0, "Expected validation to succeed in non-strict mode"
        assert "placeholder" in result.stdout.lower(), "Expected placeholder warning"
        print("✓ Placeholder detection works (non-strict mode)")


def test_kebab_case_validation():
    """Test that skill names are converted to valid kebab-case."""
    with tempfile.TemporaryDirectory() as tmpdir:
        test_root = Path(tmpdir) / "kebab-test"
        test_root.mkdir()
        
        repo_root = Path(__file__).parent.parent.parent
        shutil.copytree(repo_root / "tools", test_root / "tools")
        
        (test_root / "README.md").write_text("# Test\n", encoding="utf-8")
        
        print("\n=== Testing kebab-case validation ===")
        
        # Valid kebab-case names should work as-is
        valid_names = ["my-skill", "api-helper", "test-skill-123"]
        for name in valid_names:
            result = run_command(
                [
                    sys.executable,
                    str(test_root / "tools" / "init_skill.py"),
                    name,
                    "--root", str(test_root),
                    "--force",
                ],
                cwd=test_root,
            )
            assert result.returncode == 0, f"Valid name '{name}' rejected"
        print(f"✓ Valid kebab-case names accepted: {', '.join(valid_names)}")
        
        # Names with spaces should be converted (e.g., "My Skill" -> "my-skill")
        space_names = ["My Skill", "API Helper"]
        for name in space_names:
            result = run_command(
                [
                    sys.executable,
                    str(test_root / "tools" / "init_skill.py"),
                    name,
                    "--root", str(test_root),
                    "--force",
                ],
                cwd=test_root,
            )
            assert result.returncode == 0, f"Name with spaces '{name}' not handled"
        print("✓ Names with spaces converted to kebab-case")
        
        # Names that produce invalid kebab-case should fail
        # (e.g., "123" -> "123" is invalid, "-test" -> "-test" is invalid)
        invalid_after_conversion = ["123", "-test", "test-", "test--name"]
        for name in invalid_after_conversion:
            result = run_command(
                [
                    sys.executable,
                    str(test_root / "tools" / "init_skill.py"),
                    name,
                    "--root", str(test_root),
                    "--force",
                ],
                cwd=test_root,
                check=False,
            )
            assert result.returncode != 0, f"Invalid name '{name}' accepted"
        print("✓ Names producing invalid kebab-case rejected")


if __name__ == "__main__":
    print("Running end-to-end integration tests...\n")
    
    try:
        test_init_validate_flow()
        test_placeholder_detection()
        test_kebab_case_validation()
        
        print("\n" + "=" * 60)
        print("ALL INTEGRATION TESTS PASSED")
        print("=" * 60)
        sys.exit(0)
        
    except AssertionError as e:
        print(f"\n❌ Test failed: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
