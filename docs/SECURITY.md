# Security Policy

## Overview
This document defines security practices for skill-starter, including secret management, key rotation, vulnerability response, and policy enforcement.

## Secret Management

### Environment Variables
- **Never commit** `.env` files containing real secrets
- Use `.env.example` with placeholder values only (e.g., `<YOUR_KEY_HERE>`)
- Store production secrets in:
  - GitHub Secrets for CI/CD
  - Local `.env` files (gitignored)
  - Secure credential managers (1Password, AWS Secrets Manager, etc.)

### Supabase Keys
Two key types are used for telemetry:
- **Anon/Public Key**: Safe for client-side use, row-level security enforced
- **Service Role Key**: Full database access, **never expose** in logs, client code, or version control

### Key Rotation Schedule
| Secret Type | Rotation Frequency | Trigger Conditions |
|-------------|-------------------|-------------------|
| Service Role Keys | Every 90 days | Immediately on suspected compromise |
| API Tokens | Every 180 days | Team member departure, breach detection |
| GitHub PATs | Every 90 days | Permission scope changes |

### Key Rotation Procedure
1. Generate new key in service console (Supabase, GitHub, etc.)
2. Update production environment (GitHub Secrets, deployment config)
3. Verify services operate with new key
4. Revoke old key after 24-hour grace period
5. Document rotation in internal security log

## Vulnerability Response

### Reporting
Report security issues to repository maintainers via:
- GitHub private vulnerability reporting / Security Advisories (preferred)
- Direct maintainer contact if public disclosure risk exists

### Response Timeline
- **Critical**: Patch within 24 hours
- **High**: Patch within 7 days
- **Medium**: Patch within 30 days
- **Low**: Address in next planned release

## CI Security Enforcement

### Automated Checks
The `security.yml` workflow enforces:
- Secret scanning (TruffleHog) on all commits
- `.env.example` placeholder validation
- No committed `.env` files
- Dependency vulnerability audits (Python: pip-audit, Node: npm audit)
- Security policy documentation presence

### Pull Request Requirements
PRs cannot merge if:
- Secrets detected in code or commit history
- High/critical dependency vulnerabilities present
- Security policy checks fail

## Supply Chain Security

### Dependency Management
- Review dependency changes in PRs
- Use `npm audit` / `pip-audit` before adding dependencies
- Prefer immutable refs for third-party GitHub Actions (full commit SHA or trusted release tag)
- Monitor GitHub Dependabot alerts

### Third-Party Integrations
- Minimize external service dependencies
- Audit permissions for GitHub Apps and OAuth apps
- Document all service integrations in OPERATIONS.md

## Telemetry Security

### Data Classification
Telemetry data is **non-sensitive operational metadata**:
- Skill invocation timestamps
- Execution status (success/failure/error)
- Generic error types (not error details)

**Never log**:
- User prompts or agent responses
- File contents or code snippets
- Environment variable values
- Personal identifiable information (PII)

### Access Control
- Supabase Row-Level Security (RLS) policies enforce read/write boundaries
- Service role access limited to CI/CD pipelines
- Production database access requires MFA

## Incident Response Plan

### Detection
Monitor for:
- GitHub secret scanning alerts
- TruffleHog CI failures
- Unusual telemetry access patterns
- Dependency vulnerability notifications

### Containment
1. Revoke compromised credentials immediately
2. Rotate all related keys within 1 hour
3. Audit access logs for unauthorized activity
4. Notify affected users if data exposure occurred

### Recovery
1. Deploy patched version
2. Verify exploit vector is closed
3. Update security documentation
4. Conduct post-mortem within 7 days

## Compliance

### License Compatibility
- MIT license allows broad use with attribution
- Audit dependencies for GPL/AGPL conflicts
- Document license obligations in OPERATIONS.md

### Data Retention
- Telemetry retained for 90 days by default
- PII (if ever collected) must be purged within 30 days on request
- Security logs retained for 1 year minimum

## Security Checklist

Before each release:
- [ ] No secrets in git history (`git log -p | grep -i 'password\|secret\|key'`)
- [ ] `.env.example` uses placeholder values only
- [ ] All dependencies audited (`npm audit`, `pip-audit`)
- [ ] Security workflow passes on main branch
- [ ] Key rotation performed if >90 days since last rotation
- [ ] SECURITY.md updated with new risks or procedures

## Contact

For security concerns, contact repository maintainers or use GitHub's private vulnerability reporting feature.
