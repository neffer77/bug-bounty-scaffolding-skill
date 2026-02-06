#!/usr/bin/env python3
"""Local scaffold CLI for Jira bug bounty artifact consistency."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config/scaffold/scaffold.config.json"
TEMPLATE_REGISTRY_PATH = ROOT / "config/scaffold/template-registry.json"
RULES_REGISTRY_PATH = ROOT / "config/scaffold/rules-registry.json"
PROGRAMS_REGISTRY_PATH = ROOT / "programs/_registry.json"
SUBMISSIONS_REGISTRY_PATH = ROOT / "reports/_submissions.json"


PLACEHOLDER_RE = re.compile(r"{{\s*([a-zA-Z0-9_]+)\s*}}")


def now_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return slug or "artifact"


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def dump_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
        fh.write("\n")


def substitute(template: str, values: dict[str, Any]) -> str:
    def replace(match: re.Match[str]) -> str:
        key = match.group(1)
        return str(values.get(key, ""))

    return PLACEHOLDER_RE.sub(replace, template)


def read_text(path: Path) -> str:
    with path.open("r", encoding="utf-8") as fh:
        return fh.read()


def write_text(path: Path, content: str, force: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not force:
        raise FileExistsError(f"{path} already exists (pass --force to overwrite)")
    with path.open("w", encoding="utf-8") as fh:
        fh.write(content)


def parse_frontmatter(content: str) -> tuple[dict[str, str], str]:
    if not content.startswith("---\n"):
        return {}, content

    marker = "\n---\n"
    end_idx = content.find(marker, 4)
    if end_idx == -1:
        return {}, content

    fm_block = content[4:end_idx]
    body = content[end_idx + len(marker) :]
    metadata: dict[str, str] = {}
    for raw_line in fm_block.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        metadata[key.strip()] = value.strip()

    return metadata, body


def extract_h2_sections(markdown_body: str) -> set[str]:
    return {match.group(1).strip() for match in re.finditer(r"^\s*##\s+(.+?)\s*$", markdown_body, re.MULTILINE)}


def load_core_configs() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    config = load_json(CONFIG_PATH)
    templates = load_json(TEMPLATE_REGISTRY_PATH)
    rules = load_json(RULES_REGISTRY_PATH)
    return config, templates, rules


def save_config(config: dict[str, Any]) -> None:
    dump_json(CONFIG_PATH, config)


def create_artifact(artifact_type: str, values: dict[str, Any], force: bool = False) -> Path:
    config, template_registry, _ = load_core_configs()
    artifact = template_registry["artifacts"][artifact_type]

    template_path = ROOT / config["templatePath"] / artifact["template"]
    if not template_path.exists():
        raise FileNotFoundError(f"Template not found: {template_path}")

    output_rel = substitute(artifact["output"], values)
    output_path = ROOT / output_rel

    template_content = read_text(template_path)
    rendered = substitute(template_content, values)
    write_text(output_path, rendered, force=force)
    return output_path


def read_or_init_registry(path: Path, empty_shape: dict[str, Any]) -> dict[str, Any]:
    if path.exists():
        return load_json(path)
    return empty_shape


def update_program_registry(program_id: str, program_name: str, platform: str) -> None:
    registry = read_or_init_registry(
        PROGRAMS_REGISTRY_PATH,
        {"version": "1.0.0", "programs": [], "last_updated": None},
    )

    now = now_utc()
    programs = registry.get("programs", [])
    for program in programs:
        if program.get("id") == program_id:
            program["name"] = program_name
            program["platform"] = platform
            program["last_updated"] = now
            break
    else:
        programs.append(
            {
                "id": program_id,
                "name": program_name,
                "platform": platform,
                "status": "active",
                "created_at": now,
                "last_updated": now,
            }
        )

    registry["programs"] = sorted(programs, key=lambda item: item["id"])
    registry["last_updated"] = now
    dump_json(PROGRAMS_REGISTRY_PATH, registry)


def update_submissions_registry(
    submission_id: str,
    finding_id: str,
    target_id: str,
    status: str,
    severity: str,
) -> None:
    registry = read_or_init_registry(
        SUBMISSIONS_REGISTRY_PATH,
        {
            "version": "1.0.0",
            "submissions": [],
            "stats": {
                "total": 0,
                "accepted": 0,
                "duplicate": 0,
                "informative": 0,
                "not_applicable": 0,
            },
            "last_updated": None,
        },
    )

    now = now_utc()
    submissions = registry.get("submissions", [])
    for submission in submissions:
        if submission.get("id") == submission_id:
            submission.update(
                {
                    "finding_id": finding_id,
                    "target_id": target_id,
                    "status": status,
                    "severity": severity,
                    "updated_at": now,
                }
            )
            break
    else:
        submissions.append(
            {
                "id": submission_id,
                "finding_id": finding_id,
                "target_id": target_id,
                "status": status,
                "severity": severity,
                "created_at": now,
                "updated_at": now,
            }
        )

    registry["submissions"] = sorted(submissions, key=lambda item: item["id"])
    registry["stats"]["total"] = len(submissions)
    registry["last_updated"] = now
    dump_json(SUBMISSIONS_REGISTRY_PATH, registry)


def read_finding_frontmatter(target_id: str, finding_id: str) -> dict[str, str]:
    finding_path = ROOT / f"targets/{target_id}/findings/{finding_id}.md"
    if not finding_path.exists():
        return {}
    content = read_text(finding_path)
    metadata, _ = parse_frontmatter(content)
    return metadata


def find_scaffold_markdown_files() -> list[Path]:
    patterns = [
        "programs/*/profiles/*.md",
        "targets/*/profiles/*.md",
        "targets/*/sessions/*.md",
        "targets/*/findings/*.md",
        "reports/submissions/*.md",
        "reports/postmortems/*.md",
    ]

    files: list[Path] = []
    for pattern in patterns:
        files.extend(ROOT.glob(pattern))
    return sorted(set(files))


def validate_single_file(
    path: Path,
    common_rules: dict[str, Any],
    artifact_rules: dict[str, Any],
) -> dict[str, Any]:
    content = read_text(path)
    metadata, body = parse_frontmatter(content)
    errors: list[str] = []
    warnings: list[str] = []

    artifact_type = metadata.get("artifact_type")
    if not artifact_type:
        errors.append("Missing frontmatter key: artifact_type")
        return {
            "file": str(path.relative_to(ROOT)),
            "artifact_type": "unknown",
            "errors": errors,
            "warnings": warnings,
        }

    rules = artifact_rules.get(artifact_type, {})
    required_frontmatter = common_rules.get("required_frontmatter", []) + rules.get("required_frontmatter", [])
    for key in sorted(set(required_frontmatter)):
        value = metadata.get(key, "")
        if value == "":
            errors.append(f"Missing frontmatter key: {key}")

    allowed_status = set(common_rules.get("allowed_statuses", []))
    status = metadata.get("status", "")
    if status and status not in allowed_status:
        errors.append(f"Invalid status '{status}', expected one of: {sorted(allowed_status)}")

    allowed_severity = set(rules.get("allowed_severity", []))
    if allowed_severity:
        severity = metadata.get("severity", "").lower()
        if severity and severity not in allowed_severity:
            errors.append(f"Invalid severity '{severity}', expected one of: {sorted(allowed_severity)}")

    sections = extract_h2_sections(body)
    for section in rules.get("required_sections", []):
        if section not in sections:
            errors.append(f"Missing required section: {section}")

    # Cross-link checks between artifacts.
    target_id = metadata.get("target_id", "")
    session_id = metadata.get("session_id", "")
    finding_id = metadata.get("finding_id", "")
    must_link = set(rules.get("must_link", []))
    if "session_file" in must_link and target_id and session_id not in {"", "n/a"}:
        session_path = ROOT / f"targets/{target_id}/sessions/{session_id}.md"
        if not session_path.exists():
            errors.append(f"Linked session file not found: {session_path.relative_to(ROOT)}")
    if "finding_file" in must_link and target_id and finding_id not in {"", "n/a"}:
        finding_path = ROOT / f"targets/{target_id}/findings/{finding_id}.md"
        if not finding_path.exists():
            errors.append(f"Linked finding file not found: {finding_path.relative_to(ROOT)}")

    return {
        "file": str(path.relative_to(ROOT)),
        "artifact_type": artifact_type,
        "errors": errors,
        "warnings": warnings,
    }


def build_validation_report() -> dict[str, Any]:
    config, _, rules_registry = load_core_configs()
    rules_root = ROOT / config["rulesPath"]
    common_rules = load_json(rules_root / rules_registry["commonRules"])
    artifact_rules: dict[str, Any] = {}
    for artifact_type, rule_file in rules_registry["artifactRules"].items():
        artifact_rules[artifact_type] = load_json(rules_root / rule_file)

    files = find_scaffold_markdown_files()
    file_reports = [validate_single_file(path, common_rules, artifact_rules) for path in files]

    failed = [report for report in file_reports if report["errors"]]
    passed = [report for report in file_reports if not report["errors"]]

    return {
        "generated_at": now_utc(),
        "total_files": len(files),
        "passed": len(passed),
        "failed": len(failed),
        "results": file_reports,
    }


def cmd_init(args: argparse.Namespace) -> int:
    config, templates, rules = load_core_configs()

    for root_name in config.get("outputRoots", []):
        (ROOT / root_name).mkdir(parents=True, exist_ok=True)

    report_path = ROOT / config["validation"]["writeReportTo"]
    report_path.parent.mkdir(parents=True, exist_ok=True)

    template_dir = ROOT / config["templatePath"]
    rules_dir = ROOT / config["rulesPath"]

    health = {
        "timestamp": now_utc(),
        "status": "ok",
        "namespace": config["namespace"],
        "template_dir": str(template_dir.relative_to(ROOT)),
        "rules_dir": str(rules_dir.relative_to(ROOT)),
        "template_count": len(templates.get("artifacts", {})),
        "rule_count": len(rules.get("artifactRules", {})),
        "report_path": str(report_path.relative_to(ROOT)),
    }

    if args.json:
        print(json.dumps(health, indent=2))
    else:
        print("Scaffold initialized.")
        print(f"- Namespace: {health['namespace']}")
        print(f"- Templates: {health['template_count']} in {health['template_dir']}")
        print(f"- Rules: {health['rule_count']} in {health['rules_dir']}")
        print(f"- Validation report: {health['report_path']}")
    return 0


def cmd_health(args: argparse.Namespace) -> int:
    config, templates, rules = load_core_configs()
    template_dir = ROOT / config["templatePath"]
    rules_dir = ROOT / config["rulesPath"]

    health = {
        "timestamp": now_utc(),
        "namespace": config["namespace"],
        "template_path": str(Path(config["templatePath"])),
        "rules_path": str(Path(config["rulesPath"])),
        "template_path_exists": template_dir.exists(),
        "rules_path_exists": rules_dir.exists(),
        "template_count": len(templates.get("artifacts", {})),
        "rule_count": len(rules.get("artifactRules", {})),
    }

    if args.json:
        print(json.dumps(health, indent=2))
    else:
        print("Scaffold health")
        print(f"- Namespace: {health['namespace']}")
        print(f"- Template path: {health['template_path']} (exists={health['template_path_exists']})")
        print(f"- Rules path: {health['rules_path']} (exists={health['rules_path_exists']})")
        print(f"- Templates registered: {health['template_count']}")
        print(f"- Rule packs registered: {health['rule_count']}")
    return 0


def cmd_set_template_path(args: argparse.Namespace) -> int:
    config = load_json(CONFIG_PATH)
    new_path = args.path.strip().rstrip("/")
    config["templatePath"] = new_path
    save_config(config)
    print(new_path)
    return 0


def cmd_set_rules_path(args: argparse.Namespace) -> int:
    config = load_json(CONFIG_PATH)
    new_path = args.path.strip().rstrip("/")
    config["rulesPath"] = new_path
    save_config(config)
    print(new_path)
    return 0


def cmd_get_template_path(args: argparse.Namespace) -> int:
    config = load_json(CONFIG_PATH)
    print(config["templatePath"])
    return 0


def cmd_get_rules_path(args: argparse.Namespace) -> int:
    config = load_json(CONFIG_PATH)
    print(config["rulesPath"])
    return 0


def cmd_new_program(args: argparse.Namespace) -> int:
    program_id = slugify(args.program_id)
    title = args.program_name or program_id.replace("-", " ").title()
    created_at = now_utc()
    values = {
        "artifact_id": f"{program_id}-program-profile",
        "program_id": program_id,
        "title": title,
        "owner": args.owner,
        "tags": args.tags,
        "created_at": created_at,
        "updated_at": created_at,
        "platform": args.platform,
    }
    path = create_artifact("program_profile", values, force=args.force)
    update_program_registry(program_id, title, args.platform)
    print(path.relative_to(ROOT))
    return 0


def cmd_new_target(args: argparse.Namespace) -> int:
    target_id = slugify(args.target_id)
    program_id = slugify(args.program_id)
    title = args.target_name or target_id.replace("-", " ").title()
    created_at = now_utc()
    values = {
        "artifact_id": f"{target_id}-target-profile",
        "program_id": program_id,
        "target_id": target_id,
        "title": title,
        "owner": args.owner,
        "tags": args.tags,
        "created_at": created_at,
        "updated_at": created_at,
        "target_url": args.target_url,
    }
    path = create_artifact("target_profile", values, force=args.force)
    print(path.relative_to(ROOT))
    return 0


def cmd_start_session(args: argparse.Namespace) -> int:
    target_id = slugify(args.target_id)
    program_id = slugify(args.program_id)
    created_at = now_utc()
    date_component = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    session_id = args.session_id or f"session-{date_component}-{slugify(args.title)}"
    values = {
        "artifact_id": session_id,
        "program_id": program_id,
        "target_id": target_id,
        "session_id": session_id,
        "title": args.title,
        "owner": args.owner,
        "tags": args.tags,
        "created_at": created_at,
        "updated_at": created_at,
    }
    path = create_artifact("test_session", values, force=args.force)
    print(path.relative_to(ROOT))
    return 0


def cmd_new_finding(args: argparse.Namespace) -> int:
    target_id = slugify(args.target_id)
    program_id = slugify(args.program_id)
    created_at = now_utc()
    finding_id = args.finding_id or f"finding-{slugify(args.title)}-{datetime.now(timezone.utc).strftime('%Y%m%d')}"
    values = {
        "artifact_id": finding_id,
        "program_id": program_id,
        "target_id": target_id,
        "session_id": args.session_id,
        "finding_id": finding_id,
        "title": args.title,
        "owner": args.owner,
        "tags": args.tags,
        "created_at": created_at,
        "updated_at": created_at,
        "severity": args.severity.lower(),
        "cwe": args.cwe,
    }
    path = create_artifact("finding_candidate", values, force=args.force)
    print(path.relative_to(ROOT))
    return 0


def cmd_prepare_submission(args: argparse.Namespace) -> int:
    target_id = slugify(args.target_id)
    program_id = slugify(args.program_id)
    finding_id = slugify(args.finding_id)
    created_at = now_utc()

    finding_meta = read_finding_frontmatter(target_id, finding_id)
    session_id = args.session_id or finding_meta.get("session_id", "n/a")
    severity = args.severity.lower()
    if severity == "tbd":
        severity = finding_meta.get("severity", "tbd").lower()

    submission_id = args.submission_id or (
        f"submission-{finding_id}-{datetime.now(timezone.utc).strftime('%Y%m%d')}"
    )
    title = args.title or f"Submission Draft - {finding_id}"

    values = {
        "artifact_id": submission_id,
        "program_id": program_id,
        "target_id": target_id,
        "session_id": session_id,
        "finding_id": finding_id,
        "submission_id": submission_id,
        "title": title,
        "owner": args.owner,
        "tags": args.tags,
        "created_at": created_at,
        "updated_at": created_at,
        "severity": severity,
    }
    path = create_artifact("submission_packet", values, force=args.force)
    update_submissions_registry(submission_id, finding_id, target_id, "ready_for_submission", severity)
    print(path.relative_to(ROOT))
    return 0


def cmd_new_postmortem(args: argparse.Namespace) -> int:
    target_id = slugify(args.target_id)
    program_id = slugify(args.program_id)
    created_at = now_utc()
    artifact_id = args.postmortem_id or (
        f"postmortem-{args.session_id}-{datetime.now(timezone.utc).strftime('%Y%m%d')}"
    )
    values = {
        "artifact_id": artifact_id,
        "program_id": program_id,
        "target_id": target_id,
        "session_id": args.session_id,
        "finding_id": args.finding_id,
        "submission_id": args.submission_id,
        "title": args.title,
        "owner": args.owner,
        "tags": args.tags,
        "created_at": created_at,
        "updated_at": created_at,
    }
    path = create_artifact("postmortem_learning", values, force=args.force)
    print(path.relative_to(ROOT))
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    config, _, _ = load_core_configs()
    report = build_validation_report()
    report_path = ROOT / config["validation"]["writeReportTo"]
    dump_json(report_path, report)

    print(f"Validation report written: {report_path.relative_to(ROOT)}")
    print(f"- Files scanned: {report['total_files']}")
    print(f"- Passed: {report['passed']}")
    print(f"- Failed: {report['failed']}")

    if args.show_failures and report["failed"] > 0:
        for item in report["results"]:
            if item["errors"]:
                print(f"\n{item['file']}")
                for error in item["errors"]:
                    print(f"  - {error}")

    if args.strict and report["failed"] > 0:
        return 1
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    files = find_scaffold_markdown_files()
    by_type: dict[str, int] = {}
    by_status: dict[str, int] = {}
    by_target: dict[str, int] = {}

    for path in files:
        metadata, _ = parse_frontmatter(read_text(path))
        artifact_type = metadata.get("artifact_type", "unknown")
        status = metadata.get("status", "unknown")
        target = metadata.get("target_id", "unknown")

        by_type[artifact_type] = by_type.get(artifact_type, 0) + 1
        by_status[status] = by_status.get(status, 0) + 1
        by_target[target] = by_target.get(target, 0) + 1

    stats = {
        "generated_at": now_utc(),
        "total_files": len(files),
        "by_type": dict(sorted(by_type.items())),
        "by_status": dict(sorted(by_status.items())),
        "by_target": dict(sorted(by_target.items())),
    }

    if args.json:
        print(json.dumps(stats, indent=2))
    else:
        print(f"Scaffold artifact stats ({stats['total_files']} files)")
        print("- By type:")
        for key, value in stats["by_type"].items():
            print(f"  - {key}: {value}")
        print("- By status:")
        for key, value in stats["by_status"].items():
            print(f"  - {key}: {value}")
        print("- By target:")
        for key, value in stats["by_target"].items():
            print(f"  - {key}: {value}")

    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Jira bug bounty scaffold helper")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Initialize scaffold directories and health checks")
    init_parser.add_argument("--json", action="store_true", help="Print init health as JSON")
    init_parser.set_defaults(func=cmd_init)

    health_parser = subparsers.add_parser("health", help="Show scaffold configuration and path health")
    health_parser.add_argument("--json", action="store_true")
    health_parser.set_defaults(func=cmd_health)

    set_template = subparsers.add_parser("set-template-path", help="Set template root path in scaffold config")
    set_template.add_argument("--path", required=True)
    set_template.set_defaults(func=cmd_set_template_path)

    set_rules = subparsers.add_parser("set-rules-path", help="Set rules root path in scaffold config")
    set_rules.add_argument("--path", required=True)
    set_rules.set_defaults(func=cmd_set_rules_path)

    get_template = subparsers.add_parser("get-template-path", help="Get template root path")
    get_template.set_defaults(func=cmd_get_template_path)

    get_rules = subparsers.add_parser("get-rules-path", help="Get rules root path")
    get_rules.set_defaults(func=cmd_get_rules_path)

    common_defaults = {
        "owner_default": os.environ.get("USER", "unknown"),
        "tags_default": "jira-bounty,scaffold",
    }

    new_program = subparsers.add_parser("new-program", help="Create a scaffolded program profile")
    new_program.add_argument("--program-id", required=True)
    new_program.add_argument("--program-name")
    new_program.add_argument("--platform", default="hackerone")
    new_program.add_argument("--owner", default=common_defaults["owner_default"])
    new_program.add_argument("--tags", default=common_defaults["tags_default"])
    new_program.add_argument("--force", action="store_true")
    new_program.set_defaults(func=cmd_new_program)

    new_target = subparsers.add_parser("new-target", help="Create a scaffolded target profile")
    new_target.add_argument("--program-id", required=True)
    new_target.add_argument("--target-id", required=True)
    new_target.add_argument("--target-name")
    new_target.add_argument("--target-url", default="https://target.example")
    new_target.add_argument("--owner", default=common_defaults["owner_default"])
    new_target.add_argument("--tags", default=common_defaults["tags_default"])
    new_target.add_argument("--force", action="store_true")
    new_target.set_defaults(func=cmd_new_target)

    start_session = subparsers.add_parser("start-session", help="Create a scaffolded testing session")
    start_session.add_argument("--program-id", required=True)
    start_session.add_argument("--target-id", required=True)
    start_session.add_argument("--title", required=True)
    start_session.add_argument("--session-id")
    start_session.add_argument("--owner", default=common_defaults["owner_default"])
    start_session.add_argument("--tags", default=common_defaults["tags_default"])
    start_session.add_argument("--force", action="store_true")
    start_session.set_defaults(func=cmd_start_session)

    new_finding = subparsers.add_parser("new-finding", help="Create a scaffolded finding candidate")
    new_finding.add_argument("--program-id", required=True)
    new_finding.add_argument("--target-id", required=True)
    new_finding.add_argument("--session-id", required=True)
    new_finding.add_argument("--title", required=True)
    new_finding.add_argument("--finding-id")
    new_finding.add_argument("--severity", default="tbd")
    new_finding.add_argument("--cwe", default="CWE-TBD")
    new_finding.add_argument("--owner", default=common_defaults["owner_default"])
    new_finding.add_argument("--tags", default=common_defaults["tags_default"])
    new_finding.add_argument("--force", action="store_true")
    new_finding.set_defaults(func=cmd_new_finding)

    submission = subparsers.add_parser("prepare-submission", help="Create a scaffolded submission packet")
    submission.add_argument("--program-id", required=True)
    submission.add_argument("--target-id", required=True)
    submission.add_argument("--finding-id", required=True)
    submission.add_argument("--session-id")
    submission.add_argument("--submission-id")
    submission.add_argument("--title")
    submission.add_argument("--severity", default="tbd")
    submission.add_argument("--owner", default=common_defaults["owner_default"])
    submission.add_argument("--tags", default=common_defaults["tags_default"])
    submission.add_argument("--force", action="store_true")
    submission.set_defaults(func=cmd_prepare_submission)

    postmortem = subparsers.add_parser("new-postmortem", help="Create a scaffolded postmortem artifact")
    postmortem.add_argument("--program-id", required=True)
    postmortem.add_argument("--target-id", required=True)
    postmortem.add_argument("--session-id", required=True)
    postmortem.add_argument("--title", required=True)
    postmortem.add_argument("--finding-id", default="n/a")
    postmortem.add_argument("--submission-id", default="n/a")
    postmortem.add_argument("--postmortem-id")
    postmortem.add_argument("--owner", default=common_defaults["owner_default"])
    postmortem.add_argument("--tags", default=common_defaults["tags_default"])
    postmortem.add_argument("--force", action="store_true")
    postmortem.set_defaults(func=cmd_new_postmortem)

    validate = subparsers.add_parser("validate", help="Validate scaffolded artifacts against rule packs")
    validate.add_argument("--strict", action="store_true", help="Fail with exit code 1 on validation errors")
    validate.add_argument(
        "--show-failures",
        action="store_true",
        help="Print per-file validation failures to stdout",
    )
    validate.set_defaults(func=cmd_validate)

    stats = subparsers.add_parser("stats", help="Show scaffold artifact counts")
    stats.add_argument("--json", action="store_true")
    stats.set_defaults(func=cmd_stats)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:  # noqa: BLE001
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
