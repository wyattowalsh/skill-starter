# Operations Guide

## Overview
This document covers operational workflows for skill-starter: local development, deployment, CI/CD integration, monitoring, and maintenance procedures.

## Local Development Setup

### Prerequisites
- Git
- Node.js 20+ (for Skills CLI and potential Node tooling)
- Python 3.12+ (if Python scripts are added)
- GitHub CLI (`gh`) for workflow testing

### Initial Setup
```bash
git clone <repository-url>
cd skill-starter

# Copy environment template
cp .env.example .env

# Configure telemetry (optional for local dev)
# Edit .env with your Supabase credentials or set TELEMETRY_ENABLED=false
```

### Testing Skill Installation
```bash
# Local installation test
npx skills add /absolute/path/to/skill-starter --all

# Verify skill appears in agent configuration
npx skills list
```

## CI/CD Integration

### Workflows

#### Validate Workflow (`.github/workflows/validate.yml`)
**Triggers**: Pull requests, pushes to main/master  
**Purpose**: Block merges on validation failures

**Jobs**:
1. **Markdown Lint**: Validates all `*.md` files
2. **GitHub Actions Lint**: Checks workflow syntax with actionlint
3. **Python Validation**: Runs `ruff check` and `pytest` if `pyproject.toml` exists
4. **Node Validation**: Runs `npm run lint` and `npm test` if `package.json` exists

**Key Configuration**:
- `fail-fast: true` - Stops matrix builds on first failure to save CI minutes
- Runs on `ubuntu-latest` with Python 3.12 and Node 20
- Uses `uv` for fast Python environment setup

**Merge Blocking**: Configure branch protection on `main`/`master` to require:
- `Validation and lint (ubuntu-latest, py3.12, node20)`
- `Secret scanning`
- `Policy validation`
- `Dependency audit`

#### Security Workflow (`.github/workflows/security.yml`)
**Triggers**: Pull requests, pushes to main/master, weekly schedule (Sundays at midnight UTC)  
**Purpose**: Detect secrets, validate policies, audit dependencies

**Jobs**:
1. **Secret Scanning**: TruffleHog scans for verified secrets
2. **Policy Checks**: Validates `.env.example` has no real secrets, no `.env` committed, SECURITY.md exists
3. **Dependency Audit**: Runs `pip-audit` (Python) and `npm audit` (Node) for known vulnerabilities

**Permissions**: Requires `security-events: write` for security reporting

### Branch Protection Rules
Recommended settings for `main` branch:
- ✅ Require status checks: `Validation and lint (ubuntu-latest, py3.12, node20)`, `Secret scanning`, `Policy validation`, `Dependency audit`
- ✅ Require branches to be up to date before merging
- ✅ Require conversation resolution before merging
- ❌ Allow force pushes (prevent history rewriting)
- ❌ Allow deletions

### Testing Workflows Locally
```bash
# Install act (GitHub Actions local runner)
brew install act  # macOS
# OR: curl -s https://raw.githubusercontent.com/nektos/act/master/install.sh | sudo bash

# Run validate workflow
act pull_request --workflows .github/workflows/validate.yml

# Run security workflow (requires Docker)
act pull_request --workflows .github/workflows/security.yml
```

## Telemetry Operations

### Architecture
- **Storage**: Supabase PostgreSQL database
- **Schema**: Defined in `telemetry/sql/` (read-only for reference)
- **Client**: Python scripts in `telemetry/python/` (read-only for reference)

### Configuration
Set environment variables in `.env` (local) or GitHub Secrets (CI):
```bash
TELEMETRY_ENABLED=true
TELEMETRY_SUPABASE_URL=https://YOUR_PROJECT_REF.supabase.co
TELEMETRY_SUPABASE_SERVICE_ROLE_KEY=YOUR_SERVICE_ROLE_KEY
TELEMETRY_SOURCE=skill-starter
```

### Governance
See [TELEMETRY-DASHBOARD.md](TELEMETRY-DASHBOARD.md) for:
- Data collection policies
- Privacy safeguards
- Access control model
- Retention schedules
- Query examples for dashboards

### Disabling Telemetry
For privacy or development isolation:
```bash
# Local: Set in .env
TELEMETRY_ENABLED=false

# CI: Remove telemetry env vars from GitHub Secrets
```

## Deployment

### Publishing to GitHub
```bash
# Ensure on clean main branch
git checkout main
git pull origin main

# Tag release
git tag -a v1.0.0 -m "Release v1.0.0"
git push origin v1.0.0

# Users can now install via:
# npx skills add <owner/skill-starter> --all
```

### Release Checklist
- [ ] All CI checks pass on main branch
- [ ] Security workflow shows no issues
- [ ] SECURITY.md reviewed for accuracy
- [ ] Key rotation performed if >90 days elapsed
- [ ] Changelog updated (if maintained)
- [ ] Version bumped in frontmatter (if versioned)

## Monitoring

### CI Health
Monitor workflow runs:
```bash
# View recent runs
gh run list --limit 10

# Check specific workflow
gh run list --workflow=validate.yml

# View logs for failed run
gh run view <run-id> --log-failed
```

### Security Alerts
Enable notifications for:
- GitHub Dependabot alerts
- Secret scanning alerts (if GitHub Advanced Security enabled)
- TruffleHog CI failures

### Telemetry Health
Query telemetry database for anomalies:
- Zero events for >7 days (collection failure)
- Error rate >10% (integration issues)
- Unexpected source values (misconfiguration)

See [TELEMETRY-DASHBOARD.md](TELEMETRY-DASHBOARD.md) for query templates.

## Maintenance

### Dependency Updates
```bash
# Python dependencies (if using)
uv pip compile --upgrade pyproject.toml

# Node dependencies (if using)
npm update
npm audit fix

# GitHub Actions
# Review Dependabot PRs for action version bumps
```

### Key Rotation
Follow [SECURITY.md](SECURITY.md) procedures:
1. Generate new keys in service console
2. Update GitHub Secrets: `gh secret set TELEMETRY_SUPABASE_SERVICE_ROLE_KEY`
3. Test in CI
4. Revoke old keys after 24-hour grace period
5. Document in security log

### Incident Response
For security incidents, see [SECURITY.md](SECURITY.md) Incident Response Plan.

For operational issues:
1. Check CI workflow logs: `gh run view <run-id>`
2. Verify environment configuration (GitHub Secrets, `.env.example`)
3. Test locally with `act` if GitHub Actions-specific
4. Escalate to repository maintainers if unresolved

## Troubleshooting

### Validation Failures
**Markdown lint errors**:
```bash
# Run locally with markdownlint-cli2
npx markdownlint-cli2 "**/*.md" "!node_modules"
```

**Actionlint errors**:
```bash
# Install and run locally
brew install actionlint  # macOS
actionlint .github/workflows/*.yml
```

### Secret Scanning False Positives
If TruffleHog flags non-secrets:
1. Verify the flagged content is truly a placeholder/example
2. Add to `.trufflehog_ignore` (create if needed)
3. Document why exclusion is safe in commit message

### Telemetry Not Recording
1. Verify `TELEMETRY_ENABLED=true`
2. Check Supabase URL and key are correct
3. Confirm Supabase project is active (not paused)
4. Review RLS policies in Supabase dashboard
5. Check Python telemetry script logs for errors

## Support

For operational questions:
- Review this guide and linked documentation
- Check GitHub Issues for known problems
- Contact repository maintainers via issue or discussion
