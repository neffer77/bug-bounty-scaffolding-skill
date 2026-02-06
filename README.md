# Bug Bounty Scaffolding Skill

Standalone repository for the Jira bug bounty scaffolding toolkit.

## Includes

- Scaffold config and registries in `config/scaffold/`
- Validation schemas in `config/schemas/`
- Jira-specific templates in `templates/scaffold/jira-bounty/`
- Rule packs in `templates/scaffold-rules/jira-bounty/`
- Local CLI in `tools/scaffold/`

## Quick Start

```bash
cd tools/scaffold
./scaffold init
./scaffold health
./scaffold validate --show-failures
```

`init` creates standard output roots (`programs/`, `targets/`, `reports/`, `logs/`) when missing.

## Main Commands

```bash
./tools/scaffold/scaffold init
./tools/scaffold/scaffold new-program --program-id hackerone --program-name "HackerOne Jira Programs"
./tools/scaffold/scaffold new-target --program-id hackerone --target-id atlassian --target-name "Atlassian Jira" --target-url "https://atlassian.com"
./tools/scaffold/scaffold start-session --program-id hackerone --target-id atlassian --title "jira-auth-surface-pilot"
./tools/scaffold/scaffold new-finding --program-id hackerone --target-id atlassian --session-id session-2026-02-06-jira-auth-surface --title "semicolon-auth-bypass-surface-probe"
./tools/scaffold/scaffold prepare-submission --program-id hackerone --target-id atlassian --finding-id finding-semicolon-auth-bypass-surface
./tools/scaffold/scaffold validate --show-failures
./tools/scaffold/scaffold stats
```
