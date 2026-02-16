<div align="center">
  <h1>my-skill-name</h1>
  <p>
    A GitHub template for <a href="https://agentskills.io">AI agent skills</a><br>
    built with <a href="https://github.com/wyattowalsh/skill-starter">skill-starter</a>
  </p>

  <a href="https://github.com/wyattowalsh/skill-starter/actions/workflows/validate.yml"><img src="https://github.com/wyattowalsh/skill-starter/actions/workflows/validate.yml/badge.svg" alt="Validate"></a>
  <a href="https://agentskills.io/specification"><img src="https://img.shields.io/badge/spec-agentskills.io-6366f1" alt="Spec"></a>
  <a href="https://github.com/wyattowalsh/skill-starter/generate"><img src="https://img.shields.io/badge/PRs-welcome-brightgreen" alt="PRs Welcome"></a>
  <br><br>
  <a href="https://github.com/wyattowalsh/skill-starter/generate"><img src="https://img.shields.io/badge/Use_this_template-blue?style=for-the-badge" alt="Use this template"></a>
</div>

<br>

<details>
<summary><strong>Table of Contents</strong></summary>

- [Quick Start](#quick-start)
- [What's Included](#whats-included)
- [Installation](#installation)
- [Skill Structure](#skill-structure)
- [SKILL.md Reference](#skillmd-reference)
- [Development](#development)
- [Publishing](#publishing)
- [Growing to Multi-Skill](#growing-to-multi-skill)
- [FAQ](#faq)

</details>

## Quick Start

```mermaid
flowchart LR
  T["Use this template"] --> E["Edit SKILL.md"]
  E --> P["Push to GitHub"]
  P --> V{"CI validates"}
  V -->|pass| I["npx skills add\nuser/skill"]
  V -->|fail| E
```

1. Click **[Use this template](https://github.com/wyattowalsh/skill-starter/generate)** to create your repo
2. Edit `SKILL.md` — set `name:` to match your repo name, write your `description:`
3. Push and test: `npx skills add YOUR_USERNAME/your-skill-name --all`

<details>
<summary><strong>Post-clone checklist</strong></summary>

- [ ] Set `name:` in `SKILL.md` to your repo's kebab-case name
- [ ] Write a real `description:` in third person with trigger phrases
- [ ] Replace this README's header, badge URLs, and description
- [ ] Update `LICENSE` copyright (or swap license entirely)
- [ ] Delete directories you don't need (`scripts/`, `assets/`, `references/`)
- [ ] Write skill instructions in the `SKILL.md` body
- [ ] Test locally: `npx skills add ./ --list`

</details>

## What's Included

| File | Purpose | Required |
|------|---------|:--------:|
| `SKILL.md` | Skill definition — frontmatter metadata + markdown body | **yes** |
| `references/` | On-demand docs loaded only when agents follow a link | no |
| `scripts/` | Executable code the skill invokes at runtime | no |
| `assets/` | Static resources — templates, data files, images | no |
| `LICENSE` | License file (copied to consumers) | recommended |
| `.github/workflows/validate.yml` | CI pipeline — frontmatter validation + markdown lint | recommended |
| `_config/.markdownlint.yaml` | Lint config (excluded from installation via `_` prefix) | no |

> [!NOTE]
> Only `SKILL.md` is required. Everything else is scaffolding you can keep or delete.
> The CI pipeline catches common mistakes before they reach consumers.

## Installation

```sh
npx skills add YOUR_USERNAME/my-skill-name
```

See [CLI documentation](https://github.com/vercel-labs/skills) for all install methods.

> [!TIP]
> `README.md` and `_`-prefixed paths are automatically excluded from installation.
> See [exclusion rules](#skill-structure) below.

## What This Skill Does

<!-- Describe what your skill does, when agents should invoke it, and what makes it effective. -->

## Skill Structure

<!-- All directories are optional — delete what you don't need. -->

```text
my-skill-name/
│
│  # ── Installed by `npx skills add` ─────────────────
├── SKILL.md                 # Skill definition — frontmatter + body (required)
├── references/              # On-demand docs linked from SKILL.md body
│   └── REFERENCE.md         #   loaded only when the agent follows the link
├── scripts/                 # Executable code the skill invokes
├── assets/                  # Static resources (templates, data files, images)
├── LICENSE                  # License file
├── .gitignore
├── .github/
│   └── workflows/
│       └── validate.yml     # CI: frontmatter + markdown lint
│
│  # ── Excluded from installation ────────────────────
├── README.md                # Repo docs (hardcoded exclusion)
└── _config/                 # Build/lint config (excluded via _ prefix)
    └── .markdownlint.yaml
```

> [!IMPORTANT]
> The CLI copies **everything** except these four exclusions
> ([source](https://github.com/vercel-labs/skills/blob/main/src/installer.ts)):
> `README.md`, `metadata.json`, `_`-prefixed paths, `.git/`

Everything else — including `LICENSE`, `.gitignore`, `.github/`, and all subdirectories — is copied into the consumer's skills directory.

### Progressive disclosure

Skills load in three stages[^1]:

```mermaid
flowchart LR
  A["**Discovery**\n`name` + `description`\n~100 tokens"]
  B["**Activation**\nSKILL.md body\n< 5k tokens"]
  C["**On-demand**\nreferences/ scripts/ assets/\nas needed"]
  A --> B -.-> C
```

Keep `SKILL.md` lean. Move detailed docs to `references/` and link from the body.

## SKILL.md Reference

The skill definition uses [YAML frontmatter](https://agentskills.io/specification) plus a markdown body.

### Frontmatter fields

<details>
<summary><strong>All 6 frontmatter fields</strong></summary>

| Field | Required | Constraints | Spec |
|-------|----------|-------------|------|
| `name` | **yes** | 1–64 chars, lowercase alphanumeric + hyphens, no leading/trailing/consecutive `-`, must match parent dir, [NFKC-normalized](https://unicode.org/reports/tr15/) | [spec](https://agentskills.io/specification#name) |
| `description` | **yes** | 1–1024 chars. **Primary trigger** — pack use cases, trigger phrases, and negative triggers here | [spec](https://agentskills.io/specification#description) |
| `license` | no | License name or path to bundled file (e.g. `MIT`, `Proprietary. LICENSE.txt has complete terms`) | [spec](https://agentskills.io/specification#license) |
| `compatibility` | no | 1–500 chars. Runtime/environment requirements (e.g. `Requires Node.js 18+`) | [spec](https://agentskills.io/specification#compatibility) |
| `metadata` | no | `key: value` map (values coerced to strings). Common keys: `author`, `version` | [spec](https://agentskills.io/specification#metadata) |
| `allowed-tools` | no | Space-delimited pre-approved tools. **Experimental** — support varies by agent | [spec](https://agentskills.io/specification#allowed-tools) |

Only these six fields are accepted by the [reference validator](https://github.com/agentskills/agentskills) — unknown fields cause validation errors.

</details>

<details>
<summary><strong>Writing an effective description</strong></summary>

The `description` field is the single most important line in your skill. It controls whether agents discover and activate your skill[^2].

**Before** — vague, no triggers, second person:

```yaml
description: A skill that helps with testing things
```

**After** — specific, trigger-rich, third person:

```yaml
description: >-
  Generates unit tests for Python functions using pytest. Triggers on
  "write tests for", "add test coverage", "generate pytest". Supports
  fixtures, parametrize, and mock patterns. Do NOT activate for
  JavaScript testing or manual test plans.
```

Rules:

- Write in **third person** — "Generates..." not "I generate..."
- Front-load **trigger phrases** — what users say when they need this skill
- Include **negative triggers** — "Do NOT activate for X" prevents false matches
- Stay under **1024 characters** — but use every character that adds signal

</details>

### Body best practices

From the [skill-creator](https://github.com/anthropics/skills/tree/main/skills/skill-creator) meta-skill and top-performing skills on [skills.sh](https://skills.sh):

> [!TIP]
> The `description` field is the **primary trigger** for skill activation — the body
> is only loaded after the description matches. Put all "when to use" information
> in the description, not the body.

- **Imperative voice** — tell the agent what to do, not what the skill is
- **Examples over explanations** — concrete input/output pairs in code blocks
- **One level deep** — link to `references/` and `scripts/` directly from `SKILL.md`; no nested chains
- **Challenge every line** — "the context window is a public good" ([skill-creator](https://github.com/anthropics/skills/tree/main/skills/skill-creator))

<details>
<summary><strong>Body patterns used by top skills</strong></summary>

| Pattern | Example | When to use |
|---------|---------|-------------|
| Quick-reference table + sections | [pdf](https://github.com/anthropics/skills/tree/main/skills/pdf), [docx](https://github.com/anthropics/skills/tree/main/skills/docx) | Tool/library skills with multiple workflows |
| Rule catalog (index + rule files) | [react-best-practices](https://github.com/vercel-labs/agent-skills/tree/main/skills/react-best-practices) | Codified knowledge with many discrete rules |
| Phased workflow | [mcp-builder](https://github.com/anthropics/skills/tree/main/skills/mcp-builder) | Multi-step processes |
| Decision tree | [webapp-testing](https://github.com/anthropics/skills/tree/main/skills/webapp-testing) | Approach depends on context |
| Router to references | [internal-comms](https://github.com/anthropics/skills/tree/main/skills/internal-comms) | Variant-specific content in reference files |
| Pure guidelines | [frontend-design](https://github.com/anthropics/skills/tree/main/skills/frontend-design) | Creative/aesthetic skills |

</details>

## Development

### Validate locally

```sh
# Quick check — name + description present
FM=$(sed -n '2,/^---$/p' SKILL.md | head -n -1)
echo "$FM" | grep -q '^name:' && echo "$FM" | grep -q '^description:' && \
echo "valid" || echo "invalid: missing name or description"
```

> [!NOTE]
> CI runs a [fuller validation](.github/workflows/validate.yml) on every push and PR:
> kebab-case name format, placeholder detection, body line count, and broken reference links.

### Lint markdown

```sh
npx markdownlint-cli2 "**/*.md" --config _config/.markdownlint.yaml
```

### Test installation

```sh
npx skills add ./ --list
```

## Publishing

1. Push to GitHub
2. Verify: `npx skills add YOUR_USERNAME/my-skill-name --all`
3. Check the [skills.sh](https://skills.sh) leaderboard once installs accumulate

> [!WARNING]
> If `name:` in `SKILL.md` does not match your repository directory name, consumers
> may get installation errors. The CI pipeline validates kebab-case format but cannot
> check the directory match — verify this manually.

## Growing to Multi-Skill

To ship multiple skills from one repo:

```text
my-repo/
├── skills/
│   ├── skill-one/
│   │   └── SKILL.md
│   └── skill-two/
│       ├── SKILL.md
│       ├── scripts/
│       └── references/
└── .claude-plugin/
    └── marketplace.json       # optional — groups skills into named collections
```

The CLI [searches these directories](https://github.com/vercel-labs/skills/blob/main/src/skills.ts) in priority order: repo root, `skills/`, `skills/.curated/`, `skills/.experimental/`, then agent-specific paths (`.claude/skills/`, `.cursor/skills/`, etc.).

<details>
<summary><strong>marketplace.json schema</strong></summary>

Optional plugin manifest for grouping skills ([example](https://github.com/anthropics/skills/blob/main/.claude-plugin/marketplace.json)):

```json
{
  "name": "my-skill-collection",
  "metadata": { "version": "1.0.0" },
  "plugins": [
    {
      "name": "core-skills",
      "source": "./",
      "skills": ["./skills/skill-one", "./skills/skill-two"]
    }
  ]
}
```

</details>

## FAQ

<details>
<summary><strong>My skill isn't being discovered — what's wrong?</strong></summary>

Check the `description` field in `SKILL.md`. Discovery depends entirely on the description matching user intent. Common fixes:

- Add concrete trigger phrases ("create a widget", "debug the frobnitz")
- Add negative triggers ("Do NOT activate for X")
- Write in third person ("Generates..." not "I generate...")
- Make sure `name:` matches your directory name exactly

</details>

<details>
<summary><strong>How do I test changes without publishing?</strong></summary>

Install from your local directory:

```sh
npx skills add ./ --all
```

This copies your skill files into the local agent's skill directory, identical to a remote install. Use `--list` instead of `--all` to preview what would be copied.

</details>

<details>
<summary><strong>What's the difference between <code>description</code> and the body?</strong></summary>

| | `description` (frontmatter) | Body (markdown) |
|-|----------------------------|-----------------|
| **When loaded** | Always — during discovery | Only after description matches |
| **Purpose** | Trigger activation | Guide execution |
| **Token budget** | ~100 tokens | < 5k tokens |
| **Voice** | Third person ("Generates...") | Imperative ("Generate...") |

Put **all** "when to use" information in the description. The body tells the agent **how** to execute.

</details>

<details>
<summary><strong>How many agents support skills?</strong></summary>

The [skills specification](https://agentskills.io) is supported by Claude Code, Cursor, Windsurf, Cline, Amp, and [many more](https://github.com/vercel-labs/skills#supported-agents). Any agent that reads `SKILL.md` frontmatter follows the same discovery and activation flow.

</details>

<details>
<summary><strong>Can I use a different license?</strong></summary>

Yes. Replace the `LICENSE` file and update `license:` in `SKILL.md` frontmatter. The license field accepts either a name (`MIT`, `Apache-2.0`) or a reference to a bundled file (`Proprietary. LICENSE.txt has complete terms`).

</details>

---

<div align="center">
  <strong>Links</strong>
  <br><br>
  <a href="https://agentskills.io/specification">Specification</a> · <a href="https://agentskills.io/what-are-skills">What Are Skills</a> · <a href="https://github.com/vercel-labs/skills">CLI</a> · <a href="https://github.com/anthropics/skills">Anthropic Skills</a> · <a href="https://github.com/vercel-labs/agent-skills">Vercel Skills</a> · <a href="https://skills.sh">Leaderboard</a>
  <br><br>
  <sub>Built with <a href="https://github.com/wyattowalsh/skill-starter">skill-starter</a></sub>
</div>

[^1]: [Progressive disclosure model](https://agentskills.io/what-are-skills) — skills load incrementally to minimize context window usage.

[^2]: The description is injected into the agent's system prompt during discovery. Write it as if the agent will read it verbatim — because it will.
