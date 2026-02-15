# Release Checklist

## Pre-Release Validation

### 1. Repository Structure
- [ ] Single `SKILL.md` exists at repository root
- [ ] `README.md` exists and is up to date
- [ ] `.gitignore` is configured properly
- [ ] No nested `SKILL.md` files in subdirectories
- [ ] Optional directories (`scripts/`, `references/`, `assets/`, `telemetry/`) are organized

### 2. Skill Definition Quality
- [ ] Frontmatter contains required fields: `name`, `description`
- [ ] Skill name is kebab-case (e.g., `my-skill`)
- [ ] Skill name matches repository folder name
- [ ] Description is clear and concise
- [ ] No unresolved placeholders (e.g., `<YOUR_NAME>`, `TODO:`, `CHANGEME:`)

### 3. Validation Tests
- [ ] Run `uv run python tools/validate.py` - passes
- [ ] Run `uv run python tools/init_skill.py --help` - executes successfully
- [ ] Run integration tests: `uv run python tests/integration/test_repo_template_e2e.py`
- [ ] Run CI command tests: `bash tests/integration/test_ci_commands.sh`

### 4. CI/CD Configuration
- [ ] GitHub Actions workflow (`.github/workflows/validate.yml`) is configured
- [ ] CI validation gate tests pass locally
- [ ] All linters pass (markdownlint, actionlint, ruff if applicable)

### 5. Telemetry (if applicable)
- [ ] `.env.example` contains telemetry configuration template
- [ ] Telemetry dry-run tested (if enabled)
- [ ] `telemetry/` directory structure is correct

### 6. Documentation
- [ ] `README.md` explains installation and usage
- [ ] `SKILL.md` follows spec-first structure
- [ ] `references/` contains detailed documentation (if needed)
- [ ] Examples are up to date and reproducible

### 7. Installation Testing
- [ ] Local installation works: `npx skills add /absolute/path/to/repo --all`
- [ ] GitHub installation works: `npx skills add <owner/repo> --all`
- [ ] Skill appears in agent's skill list after installation

## Release Process

### 8. Version Control
- [ ] All changes committed to feature branch
- [ ] Branch merged to main/master via pull request
- [ ] PR reviewed and approved
- [ ] CI checks pass on PR

### 9. Tagging
- [ ] Tag release with semantic version (e.g., `v1.0.0`)
- [ ] Tag includes release notes summarizing changes
- [ ] Tag pushed to remote: `git push origin v1.0.0`

### 10. Post-Release Verification
- [ ] Skill installs correctly from GitHub after release
- [ ] Installation instructions in README work as documented
- [ ] No broken links in documentation

## Common Issues and Fixes

### Placeholder Errors
- Run `uv run python tools/validate.py` to detect unresolved placeholders
- Search for patterns: `<placeholder>`, `{{placeholder}}`, `TODO:`, `CHANGEME:`
- Replace or remove before publishing

### Multiple SKILL.md Files
- Ensure only one `SKILL.md` exists at repository root
- Remove or relocate any nested skill files
- Verify with: `find . -name "SKILL.md" -not -path "*/.*"`

### Kebab-Case Name Issues
- Skill name must match pattern: `^[a-z][a-z0-9]*(-[a-z0-9]+)*$`
- Examples: `my-skill`, `api-helper-v2`, `test-123`
- Not allowed: `MySkill`, `my_skill`, `123-skill`, `my--skill`

### CI Failures
- Locally run the same commands that CI runs
- Check Python syntax: `uv run python -m py_compile tools/*.py`
- Lint markdown: Install and run markdownlint
- Validate GitHub Actions: Install and run actionlint

## Integration Test Commands

Quick reference for running all integration tests:

```bash
# Full end-to-end Python tests
uv run python tests/integration/test_repo_template_e2e.py

# CI command validation tests
bash tests/integration/test_ci_commands.sh

# Manual validation
uv run python tools/validate.py --root .

# Dry-run skill initialization (in test directory)
uv run python tools/init_skill.py test-skill --description "Test" --author "You"
```

## Emergency Rollback

If release has critical issues:

1. Create hotfix branch from previous tag
2. Apply minimal fix
3. Fast-track PR review
4. Tag and release hotfix version (e.g., `v1.0.1`)
5. Document issue in release notes

## Maintenance Notes

- Review and update this checklist after each release
- Add new validation steps as tooling evolves
- Keep integration tests in sync with new features
- Update CI workflow when dependencies change


## Remaining Integration Risks

- Telemetry dry-run currently validates template/config readiness; no external telemetry backend call is executed in local dry-run mode.
- GitHub Actions workflow logic is validated locally but still depends on hosted runner parity for full CI confidence.
- Shell integration checks target POSIX environments; Windows shell compatibility is not covered by `test_ci_commands.sh`.
