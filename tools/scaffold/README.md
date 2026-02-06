# Scaffold Consistency Toolkit

This directory provides a local scaffold workflow aligned to the Agiflow model for
Jira bug bounty work in `~/bug-bounty`.

## What This Adds

- Consistent artifact generation for:
  - `program_profile`
  - `target_profile`
  - `test_session`
  - `finding_candidate`
  - `submission_packet`
  - `postmortem_learning`
- Rule-based validation with machine-readable output:
  - `logs/scaffold-validation/latest.json`
- Registry updates:
  - `programs/_registry.json`
  - `reports/_submissions.json`
- One MCP retrieval alias config:
  - `config/scaffold/one-mcp-aliases.json`

## Commands

Run through wrapper:

```bash
./tools/scaffold/scaffold init
./tools/scaffold/scaffold health
./tools/scaffold/scaffold get-template-path
./tools/scaffold/scaffold get-rules-path
./tools/scaffold/scaffold new-program --program-id hackerone --program-name "HackerOne Jira"
./tools/scaffold/scaffold new-target --program-id hackerone --target-id atlassian --target-name "Atlassian Jira" --target-url "https://atlassian.com"
./tools/scaffold/scaffold start-session --program-id hackerone --target-id atlassian --title "jira-auth-surface-pilot"
./tools/scaffold/scaffold new-finding --program-id hackerone --target-id atlassian --session-id session-2026-02-06-jira-auth-surface-pilot --title "semicolon auth bypass probe"
./tools/scaffold/scaffold prepare-submission --program-id hackerone --target-id atlassian --finding-id finding-semicolon-auth-bypass-probe-20260206
./tools/scaffold/scaffold validate --show-failures
./tools/scaffold/scaffold stats
```

Run with `scaffold:*` style command names:

```bash
./tools/scaffold/scaffold-workflow scaffold:init
./tools/scaffold/scaffold-workflow scaffold:health
./tools/scaffold/scaffold-workflow scaffold:validate --show-failures
./tools/scaffold/scaffold-workflow scaffold:stats
```

Run through make targets:

```bash
cd tools/scaffold
make init
make validate
make stats
```

Parameterized make examples:

```bash
cd tools/scaffold
make new-target PROGRAM_ID=hackerone TARGET_ID=atlassian TARGET_NAME="Atlassian Jira" TARGET_URL="https://atlassian.com"
```

## Agiflow Integration Notes

The config files under `config/scaffold/` map to Agiflow-compatible structure and
can be used with MCP server configs:

- `config/scaffold/scaffold.config.json`
- `config/scaffold/template-registry.json`
- `config/scaffold/rules-registry.json`
- `config/scaffold/mcp-servers.example.json`

If using external MCP servers:

```bash
npx -y @agiflowai/scaffold-mcp
```

Then set template/rules paths to:

- `~/bug-bounty/templates/scaffold/jira-bounty`
- `~/bug-bounty/templates/scaffold-rules/jira-bounty`

## Soft Guardrail Mode

Validation is non-blocking by default. Use strict mode to hard fail:

```bash
./tools/scaffold/scaffold validate --strict --show-failures
```
