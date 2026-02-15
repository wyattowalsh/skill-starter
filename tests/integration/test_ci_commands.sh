#!/bin/bash
# Integration test script for CI commands
# Tests the complete validation workflow using actual CI-like commands

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

echo "==================================="
echo "CI Commands Integration Test"
echo "==================================="
echo "Repository: $REPO_ROOT"
echo ""

# Track failures
FAILED=0

# Test function
run_test() {
    local test_name="$1"
    shift
    echo ">>> Running: $test_name"
    if "$@"; then
        echo "✓ PASSED: $test_name"
        echo ""
        return 0
    else
        echo "✗ FAILED: $test_name"
        echo ""
        FAILED=$((FAILED + 1))
        return 1
    fi
}

# 1. Validate single-skill repository structure
run_test "Validate repository structure" \
    uv run python tools/validate.py --root "$REPO_ROOT"

# 2. Check that init tool is executable
run_test "Check init_skill.py is executable" \
    uv run python tools/init_skill.py --help

# 3. Check that validate tool is executable
run_test "Check validate.py is executable" \
    uv run python tools/validate.py --help

# 4. Verify SKILL.md exists and has required frontmatter
run_test "Verify SKILL.md frontmatter" \
    bash -c 'grep -q "^name:" SKILL.md && grep -q "^description:" SKILL.md'

# 5. Verify README.md exists
run_test "Verify README.md exists" \
    test -f README.md

# 6. Verify .gitignore exists
run_test "Verify .gitignore exists" \
    test -f .gitignore

# 7. Check for Python syntax errors in tools
if command -v uv >/dev/null 2>&1; then
    run_test "Check Python syntax in init_skill.py" \
        uv run python -m py_compile tools/init_skill.py
    
    run_test "Check Python syntax in validate.py" \
        uv run python -m py_compile tools/validate.py
fi

# 8. Verify telemetry dry-run readiness
if [ -f .env.example ]; then
    run_test "Verify telemetry configuration template" \
        bash -c 'grep -q "TELEMETRY_ENABLED" .env.example'
else
    echo "⚠ WARNING: .env.example not found (optional)"
fi

# 9. Check GitHub Actions workflow exists
if [ -f .github/workflows/validate.yml ]; then
    run_test "Verify CI workflow exists" \
        test -f .github/workflows/validate.yml
    
    # Check workflow has key validation steps
    run_test "Verify CI workflow has validation step" \
        grep -q "Python validation gate" .github/workflows/validate.yml
else
    echo "⚠ WARNING: .github/workflows/validate.yml not found (optional)"
fi

# 10. Verify no multiple SKILL.md files
run_test "Verify single SKILL.md (no duplicates in subdirs)" \
    bash -c '[ $(find . -name "SKILL.md" -not -path "*/\.*" -not -path "*/node_modules/*" -not -path "*/.venv/*" | wc -l) -eq 1 ]'

# 11. Verify directory structure (optional directories can be empty)
for dir in scripts references assets telemetry; do
    if [ -d "$dir" ]; then
        echo "✓ Optional directory exists: $dir"
    fi
done

# Report results
echo "==================================="
echo "Test Summary"
echo "==================================="

if [ $FAILED -eq 0 ]; then
    echo "ALL TESTS PASSED ✓"
    exit 0
else
    echo "FAILED: $FAILED test(s)"
    exit 1
fi
