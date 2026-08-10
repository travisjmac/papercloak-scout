#!/usr/bin/env python3
"""
PaperCloak Compass
Created by Travis MacDonald

“The Machine is only a tool after all, which can help humanity progress faster by
 taking some of the burdens of calculations and interpretations off its back.
 The task of the human brain remains what it has always been; that of discovering
 new data to be analyzed, and of devising new concepts to be tested.”
— Isaac Asimov, “The Evitable Conflict,” I, Robot (1950)

Deterministic project identity, audit records, Viewer packages, decision imports,
workflow status, and safe-reset operations for PaperCloak Compass.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path
from typing import Any

COMPASS_VERSION = "0.2.0"
VIEWER_VERSION = "0.2.0"
PACKAGE_SCHEMA_VERSION = 1
STATE_SCHEMA_VERSION = 1
STRUCTURE_VERSION = 2
COMPASS_FOLDER = "PaperCloak-Compass"
STATE_FILE = "COMPASS-STATE.json"
MARKER_FILE = ".papercloak-project"
AUDIT_DATA_START = "<!-- COMPASS-AUDIT-DATA-START"
AUDIT_DATA_END = "COMPASS-AUDIT-DATA-END -->"
DECISION_DATA_START = "<!-- COMPASS-AUDIT-DECISIONS-DATA-START"
DECISION_DATA_END = "COMPASS-AUDIT-DECISIONS-DATA-END -->"

SEVERITIES = ("critical", "high", "medium", "low", "informational")
CONFIDENCES = ("high", "medium", "low")
AUDIT_ACTIONS = (
    "leave-open", "discuss", "verify", "create-task", "create-specification",
    "defer", "accept-risk", "not-applicable", "duplicate", "already-resolved",
)
DECISION_SET_STATUSES = ("draft", "team-review", "approved")

REQUIRED_PATHS = [
    "AGENTS.md", "README.md", "PROJECT.md", "STATUS.md",
    "Templates/Project.md", "Templates/Status.md", "Templates/Audit.md",
    "Templates/Audit-Decisions.md", "Viewer/CompassViewer.html",
    "Viewer/schemas/compass-package.schema.json",
    "Tasks/Inbox", "Tasks/Ready", "Tasks/Active", "Tasks/Review",
    "Tasks/Blocked", "Tasks/Archive", "Audits/To-Process", "Audits/Processed",
    "Specifications/Draft", "Specifications/Approved", "Specifications/Archive",
    "Decisions", "Tests/Manual", "Tests/Automated", "Tests/Results",
    "Reports/Markdown", "Reports/HTML", "Logs", "Exports/GitHub",
    "Archive/SafeToDelete",
]

CONTENT_DIRS = [
    "Audits/To-Process", "Audits/Processed", "Tasks/Inbox", "Tasks/Ready",
    "Tasks/Active", "Tasks/Review", "Tasks/Blocked", "Tasks/Archive",
    "Reports/Markdown", "Reports/HTML", "Logs", "Specifications/Draft",
    "Specifications/Approved", "Specifications/Archive", "Decisions",
    "Tests/Manual", "Tests/Automated", "Tests/Results", "Exports/GitHub",
    "Viewer/Packages",
]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def roots() -> tuple[Path, Path]:
    tools = Path(__file__).resolve().parent
    compass = tools.parent
    project = compass.parent
    if compass.name != COMPASS_FOLDER:
        raise RuntimeError(f"Expected folder name '{COMPASS_FOLDER}', found '{compass.name}'.")
    return compass, project


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (json.JSONDecodeError, OSError) as exc:
        return {"_error": str(exc)}


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_json(value: Any) -> str:
    return "sha256:" + hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def atomic_write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.is_symlink():
        raise RuntimeError(f"Refusing to replace symlink: {path}")
    temp = path.with_name(path.name + f".tmp-{os.getpid()}-{uuid.uuid4().hex[:8]}")
    temp.write_text(value, encoding="utf-8", newline="\n")
    os.replace(temp, path)


def write_json(path: Path, value: Any) -> None:
    atomic_write_text(path, json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def ensure_within(root: Path, path: Path) -> None:
    root_resolved = root.resolve()
    path_resolved = path.resolve(strict=False)
    if path_resolved != root_resolved and root_resolved not in path_resolved.parents:
        raise RuntimeError(f"Path escapes the Compass workspace: {path}")


def default_prefix(name: str) -> str:
    words = re.findall(r"[A-Za-z0-9]+", name.upper())
    if not words:
        return "PROJ"
    if len(words) == 1:
        return words[0][:6]
    return "".join(word[0] for word in words)[:6]


def validate_prefix(value: str) -> str:
    normalized = re.sub(r"[^A-Za-z0-9]", "", value.upper())
    if not 2 <= len(normalized) <= 8:
        raise ValueError("Task ID prefix must contain 2-8 letters or digits.")
    return normalized


def slugify(value: str, fallback: str = "item") -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return (slug[:72].rstrip("-") or fallback)


def require_string(value: Any, field: str, *, allow_empty: bool = False) -> str:
    if not isinstance(value, str):
        raise ValueError(f"'{field}' must be a string.")
    result = value.strip()
    if not allow_empty and not result:
        raise ValueError(f"'{field}' cannot be empty.")
    return result


def string_list(value: Any, field: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise ValueError(f"'{field}' must be an array of strings.")
    return [item.strip() for item in value if item.strip()]


def detect_vcs(project: Path) -> str:
    if (project / ".git").exists():
        return "git"
    if (project / ".hg").exists():
        return "mercurial"
    if (project / ".svn").exists():
        return "svn"
    return "none"


def missing_structure(compass: Path) -> list[str]:
    return [path for path in REQUIRED_PATHS if not (compass / path).exists()]


def identity_from_project(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    keys = {
        "Project ID": "projectId", "Project": "projectName",
        "Task ID prefix": "taskIdPrefix", "Project root name": "projectRootName",
        "Initialized": "initialized",
    }
    result: dict[str, str] = {}
    for label, key in keys.items():
        match = re.search(rf"^- {re.escape(label)}:\s*(.*)$", text, re.MULTILINE)
        if match:
            result[key] = match.group(1).strip()
    return result


def update_project_identity(path: Path, *, project_id: str, name: str, prefix: str,
                            root_name: str, initialized: bool) -> None:
    text = path.read_text(encoding="utf-8")
    start = "<!-- COMPASS-IDENTITY-START -->"
    end = "<!-- COMPASS-IDENTITY-END -->"
    if start not in text or end not in text:
        raise RuntimeError("PROJECT.md is missing canonical Compass identity markers.")
    block = "\n".join([
        start,
        f"- Project ID: {project_id if initialized else ''}",
        f"- Project: {name if initialized else ''}",
        f"- Task ID prefix: {prefix if initialized else ''}",
        f"- Project root name: {root_name if initialized else ''}",
        f"- Initialized: {'yes' if initialized else 'no'}",
        end,
    ])
    text = re.sub(re.escape(start) + r".*?" + re.escape(end), block, text, flags=re.S)
    reviewed = dt.date.today().isoformat() if initialized else "YYYY-MM-DD"
    text = re.sub(r"^Last reviewed:.*$", f"Last reviewed: {reviewed}", text, flags=re.M)
    atomic_write_text(path, text)


def git_ignore_warning(project: Path) -> list[str]:
    if not (project / ".git").exists():
        return []
    warnings: list[str] = []
    for rel in (MARKER_FILE, COMPASS_FOLDER):
        try:
            proc = subprocess.run(
                ["git", "check-ignore", "-q", rel], cwd=project,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
            )
            if proc.returncode == 0:
                warnings.append(f"'{rel}' is ignored by Git; teammates may not receive shared Compass state.")
        except OSError:
            break
    return warnings


def state_or_error() -> dict[str, Any]:
    compass, _ = roots()
    state = read_json(compass / STATE_FILE)
    if not isinstance(state, dict) or state.get("_error"):
        raise RuntimeError("COMPASS-STATE.json is missing or invalid.")
    return state


def check() -> dict[str, Any]:
    compass, project = roots()
    issues: list[str] = []
    warnings: list[str] = []
    missing = missing_structure(compass)
    if missing:
        issues.append("Missing required Compass paths: " + ", ".join(missing))
    state = read_json(compass / STATE_FILE)
    marker = read_json(project / MARKER_FILE)
    if not isinstance(state, dict) or state.get("_error"):
        return {
            "status": "initialization_required", "projectRoot": str(project),
            "issues": ["COMPASS-STATE.json is missing or invalid."], "warnings": warnings,
        }
    if not state.get("initialized"):
        return {
            "status": "initialization_required", "projectRoot": str(project),
            "issues": issues or ["Compass has not been initialized for this project."],
            "warnings": warnings,
        }
    if marker is None:
        warnings.append("The root .papercloak-project marker is missing. It may not have been committed or copied.")
    elif not isinstance(marker, dict) or marker.get("_error"):
        issues.append("The root .papercloak-project marker is invalid JSON.")
    else:
        if marker.get("projectId") != state.get("projectId"):
            issues.append("Root marker projectId does not match COMPASS-STATE.json.")
        if marker.get("compassFolder") != COMPASS_FOLDER:
            issues.append("Root marker points to a different Compass folder.")
    profile = identity_from_project(compass / "PROJECT.md")
    if profile.get("projectId") != state.get("projectId"):
        issues.append("PROJECT.md project ID does not match COMPASS-STATE.json.")
    if profile.get("initialized", "").lower() != "yes":
        issues.append("PROJECT.md is not marked initialized.")
    if state.get("schemaVersion") != STATE_SCHEMA_VERSION:
        issues.append("Unsupported state schema version.")
    if state.get("structureVersion") != STRUCTURE_VERSION:
        issues.append("Unsupported Compass structure version; reinstall or upgrade Compass.")
    warnings.extend(git_ignore_warning(project))
    status = "needs_attention" if issues or marker is None else "ready"
    return {
        "status": status, "projectRoot": str(project), "projectId": state.get("projectId"),
        "projectName": state.get("projectName"), "issues": issues, "warnings": warnings,
    }


def cmd_check(args: argparse.Namespace) -> int:
    result = check()
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"PaperCloak Compass check: {result['status']}")
        if result.get("projectName"):
            print(f"Project: {result['projectName']}")
        for item in result.get("issues", []):
            print(f"ERROR: {item}")
        for item in result.get("warnings", []):
            print(f"WARNING: {item}")
    return 0 if result["status"] == "ready" else 2


def cmd_init(args: argparse.Namespace) -> int:
    compass, project = roots()
    missing = missing_structure(compass)
    if missing:
        raise RuntimeError("Cannot initialize; required paths are missing: " + ", ".join(missing))
    existing = read_json(compass / STATE_FILE) or {}
    marker = read_json(project / MARKER_FILE)
    if isinstance(existing, dict) and existing.get("initialized") and not args.force:
        raise RuntimeError("Compass is already initialized. Run 'check', or use --force only after reviewing existing records.")
    if marker and isinstance(marker, dict) and not marker.get("_error") and not args.force:
        raise RuntimeError("A .papercloak-project marker already exists. Run 'check' before changing identity.")
    name = (args.project_name or project.name).strip()
    if not name:
        raise ValueError("Project name cannot be empty.")
    prefix = validate_prefix(args.prefix or default_prefix(name))
    project_id = str(uuid.uuid4())
    state = {
        "schemaVersion": STATE_SCHEMA_VERSION, "compassVersion": COMPASS_VERSION,
        "structureVersion": STRUCTURE_VERSION, "initialized": True,
        "projectId": project_id, "projectName": name, "taskIdPrefix": prefix,
        "initializedAt": utc_now(), "projectRootName": project.name,
        "versionControl": {"type": detect_vcs(project)},
    }
    marker_value = {
        "schemaVersion": 1, "projectId": project_id, "projectName": name,
        "compassFolder": COMPASS_FOLDER,
    }
    shutil.copy2(compass / "Templates" / "Project.md", compass / "PROJECT.md")
    update_project_identity(
        compass / "PROJECT.md", project_id=project_id, name=name, prefix=prefix,
        root_name=project.name, initialized=True,
    )
    shutil.copy2(compass / "Templates" / "Status.md", compass / "STATUS.md")
    write_json(compass / STATE_FILE, state)
    write_json(project / MARKER_FILE, marker_value)
    refresh_status()
    print("PaperCloak Compass initialized.")
    print(f"Project: {name}")
    print(f"Project ID: {project_id}")
    print(f"Task prefix: {prefix}")
    print("Share or commit:")
    print(f"  {MARKER_FILE}")
    print("  AGENTS.md")
    print(f"  {COMPASS_FOLDER}/")
    for warning in git_ignore_warning(project):
        print(f"WARNING: {warning}")
    return 0


def cmd_repair_marker(args: argparse.Namespace) -> int:
    compass, project = roots()
    state = state_or_error()
    if not state.get("initialized"):
        raise RuntimeError("Compass is not initialized; run init instead.")
    marker = project / MARKER_FILE
    if marker.exists() and not args.force:
        raise RuntimeError("Marker already exists. Use check before replacing it.")
    value = {
        "schemaVersion": 1, "projectId": state["projectId"],
        "projectName": state["projectName"], "compassFolder": COMPASS_FOLDER,
    }
    write_json(marker, value)
    print("Restored .papercloak-project from shared Compass state.")
    return 0


def files_to_archive(compass: Path) -> list[Path]:
    files: list[Path] = []
    for rel in CONTENT_DIRS:
        base = compass / rel
        if base.exists():
            files.extend(path for path in base.rglob("*") if path.is_file() and path.name != ".gitkeep")
    for rel in ("PROJECT.md", "STATUS.md", "COMPASS-STATE.json"):
        path = compass / rel
        if path.exists():
            files.append(path)
    return sorted(set(files))


def cmd_reset(args: argparse.Namespace) -> int:
    compass, project = roots()
    timestamp = dt.datetime.now().strftime("%Y-%m-%d_%H%M%S")
    archive = compass / "Archive" / "SafeToDelete" / f"reset-{timestamp}"
    files = files_to_archive(compass)
    marker = project / MARKER_FILE
    print("PaperCloak Compass safe reset")
    print(f"Files to archive: {len(files)}")
    print(f"Archive: {archive}")
    if marker.exists():
        print(f"Root marker to remove after archiving state: {marker.name}")
    if args.dry_run:
        return 0
    if not args.yes:
        answer = input("Type RESET to continue: ").strip()
        if answer != "RESET":
            print("Reset cancelled. No files were changed.")
            return 1
    archive.mkdir(parents=True, exist_ok=False)
    manifest = [
        "# PaperCloak Compass reset archive", "", f"Created: {utc_now()}", "",
        "## Archived files", "",
    ]
    for source in files:
        rel = source.relative_to(compass)
        destination = archive / rel
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(destination))
        manifest.append(f"- `{rel.as_posix()}`")
    atomic_write_text(archive / "RESET-MANIFEST.md", "\n".join(manifest) + "\n")
    shutil.copy2(compass / "Templates" / "Project.md", compass / "PROJECT.md")
    shutil.copy2(compass / "Templates" / "Status.md", compass / "STATUS.md")
    state = {
        "schemaVersion": STATE_SCHEMA_VERSION, "compassVersion": COMPASS_VERSION,
        "structureVersion": STRUCTURE_VERSION, "initialized": False,
        "projectId": None, "projectName": None, "taskIdPrefix": None,
        "initializedAt": None, "projectRootName": None,
        "versionControl": {"type": "unknown"},
    }
    write_json(compass / STATE_FILE, state)
    if marker.exists():
        marker.unlink()
    print("Reset complete. No archived content was permanently deleted.")
    return 0


def next_audit_id(compass: Path) -> str:
    highest = 0
    for base in (compass / "Audits" / "To-Process", compass / "Audits" / "Processed"):
        if not base.exists():
            continue
        for path in base.iterdir():
            match = re.match(r"AUD-(\d{4,})", path.name, re.IGNORECASE)
            if match:
                highest = max(highest, int(match.group(1)))
    return f"AUD-{highest + 1:04d}"


def normalize_evidence(value: Any, finding_index: int) -> list[dict[str, str]]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError(f"findings[{finding_index}].evidence must be an array.")
    result: list[dict[str, str]] = []
    for index, entry in enumerate(value):
        if isinstance(entry, str):
            result.append({"path": "", "lines": "", "description": entry.strip()})
            continue
        if not isinstance(entry, dict):
            raise ValueError(f"findings[{finding_index}].evidence[{index}] must be a string or object.")
        description = require_string(entry.get("description", ""), f"findings[{finding_index}].evidence[{index}].description")
        result.append({
            "path": str(entry.get("path", "")).strip(),
            "lines": str(entry.get("lines", "")).strip(),
            "description": description,
        })
    return result


def normalize_audit_input(raw: Any, state: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError("Audit input must be a JSON object.")
    title = require_string(raw.get("title", ""), "title")
    findings_raw = raw.get("findings")
    if not isinstance(findings_raw, list) or not findings_raw:
        raise ValueError("'findings' must be a non-empty array.")
    findings: list[dict[str, Any]] = []
    for index, item in enumerate(findings_raw):
        if not isinstance(item, dict):
            raise ValueError(f"findings[{index}] must be an object.")
        severity = str(item.get("severity", "")).strip().lower()
        confidence = str(item.get("confidence", "")).strip().lower()
        if severity not in SEVERITIES:
            raise ValueError(f"findings[{index}].severity must be one of: {', '.join(SEVERITIES)}")
        if confidence not in CONFIDENCES:
            raise ValueError(f"findings[{index}].confidence must be one of: {', '.join(CONFIDENCES)}")
        findings.append({
            "title": require_string(item.get("title", ""), f"findings[{index}].title"),
            "severity": severity,
            "confidence": confidence,
            "summary": require_string(item.get("summary", ""), f"findings[{index}].summary"),
            "evidence": normalize_evidence(item.get("evidence"), index),
            "impact": require_string(item.get("impact", ""), f"findings[{index}].impact"),
            "uncertainty": require_string(item.get("uncertainty", "None recorded."), f"findings[{index}].uncertainty"),
            "verificationGuidance": string_list(item.get("verificationGuidance"), f"findings[{index}].verificationGuidance"),
            "implementationGuidance": string_list(item.get("implementationGuidance"), f"findings[{index}].implementationGuidance"),
            "risks": string_list(item.get("risks"), f"findings[{index}].risks"),
            "affectedAreas": string_list(item.get("affectedAreas"), f"findings[{index}].affectedAreas"),
        })
    scope_raw = raw.get("scope", {})
    if isinstance(scope_raw, list):
        scope = {"included": string_list(scope_raw, "scope"), "excluded": [], "missingInformation": []}
    elif isinstance(scope_raw, dict):
        scope = {
            "included": string_list(scope_raw.get("included"), "scope.included"),
            "excluded": string_list(scope_raw.get("excluded"), "scope.excluded"),
            "missingInformation": string_list(scope_raw.get("missingInformation"), "scope.missingInformation"),
        }
    else:
        raise ValueError("'scope' must be an object or array of strings.")
    return {
        "title": title,
        "slug": slugify(str(raw.get("slug") or title), "audit"),
        "auditType": require_string(raw.get("auditType", "general"), "auditType"),
        "method": require_string(raw.get("method", "static-review"), "method"),
        "runtimeTesting": require_string(raw.get("runtimeTesting", "not-authorized"), "runtimeTesting"),
        "projectChanges": require_string(raw.get("projectChanges", "none"), "projectChanges"),
        "executiveSummary": require_string(raw.get("executiveSummary", raw.get("summary", "")), "executiveSummary"),
        "scope": scope,
        "findings": findings,
        "openQuestions": string_list(raw.get("openQuestions"), "openQuestions"),
        "recommendations": string_list(raw.get("recommendations"), "recommendations"),
        "createdBy": require_string(raw.get("createdBy", "Compass Steward"), "createdBy"),
        "projectId": state.get("projectId"),
        "projectName": state.get("projectName"),
    }


def audit_counts(findings: list[dict[str, Any]]) -> dict[str, int]:
    counts = {severity: 0 for severity in SEVERITIES}
    for finding in findings:
        counts[finding["severity"]] += 1
    return counts


def decision_counts(items: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {"total": len(items)}
    for item in items:
        state = str(item.get("state", "pending"))
        counts[state] = counts.get(state, 0) + 1
    counts["attentionRequired"] = sum(
        1 for item in items if item.get("state") in {"pending", "discussion", "verification-required", "deferred", "conflict"}
    )
    return counts


def markdown_list(values: list[str], empty: str = "None recorded.") -> str:
    if not values:
        return f"- {empty}"
    return "\n".join(f"- {value}" for value in values)


def embedded_block(start: str, end: str, data: Any) -> str:
    return f"{start}\n{json.dumps(data, indent=2, ensure_ascii=False)}\n{end}"


def render_audit_markdown(audit: dict[str, Any]) -> str:
    counts = audit_counts(audit["findings"])
    lines = [
        "---", f"id: {audit['auditId']}", f"title: {json.dumps(audit['title'], ensure_ascii=False)}",
        "status: to-process", f"revision: {audit['revision']}", f"created: {audit['createdAt']}",
        f"audit_type: {audit['auditType']}", f"method: {audit['method']}",
        f"runtime_testing: {audit['runtimeTesting']}", f"project_changes: {audit['projectChanges']}",
        "---", "", f"# {audit['auditId']} — {audit['title']}", "", "## Executive summary", "",
        audit["executiveSummary"], "", "## Audit facts", "",
        f"- Created by: {audit['createdBy']}", f"- Created: {audit['createdAt']}",
        f"- Method: {audit['method']}", f"- Runtime testing: {audit['runtimeTesting']}",
        f"- Project changes: {audit['projectChanges']}", "", "## Scope", "", "### Included", "",
        markdown_list(audit["scope"]["included"]), "", "### Excluded", "",
        markdown_list(audit["scope"]["excluded"]), "", "### Missing information", "",
        markdown_list(audit["scope"]["missingInformation"]), "", "## Finding summary", "",
        "| Severity | Count |", "|---|---:|",
    ]
    for severity in SEVERITIES:
        lines.append(f"| {severity.title()} | {counts[severity]} |")
    lines.extend(["", "## Findings", ""])
    for finding in audit["findings"]:
        lines.extend([
            f"### {finding['findingId']} — {finding['title']}", "",
            f"- **Severity:** {finding['severity']}", f"- **Confidence:** {finding['confidence']}", "",
            "#### Summary", "", finding["summary"], "", "#### Evidence", "",
        ])
        if finding["evidence"]:
            for evidence in finding["evidence"]:
                location = evidence["path"]
                if evidence["lines"]:
                    location += f":{evidence['lines']}"
                prefix = f"`{location}` — " if location else ""
                lines.append(f"- {prefix}{evidence['description']}")
        else:
            lines.append("- No direct path evidence recorded.")
        lines.extend([
            "", "#### Potential impact", "", finding["impact"], "",
            "#### Uncertainty", "", finding["uncertainty"], "",
            "#### Verification guidance", "", markdown_list(finding["verificationGuidance"]), "",
            "#### Implementation guidance", "", markdown_list(finding["implementationGuidance"]), "",
            "#### Risks", "", markdown_list(finding["risks"]), "",
            "#### Affected areas", "", markdown_list(finding["affectedAreas"]), "", "---", "",
        ])
    lines.extend([
        "## Open questions", "", markdown_list(audit["openQuestions"]), "",
        "## Recommendations", "", markdown_list(audit["recommendations"]), "",
        "## Machine-readable source", "",
        "The following block is maintained by `compass.py`. Do not edit it manually.", "",
        embedded_block(AUDIT_DATA_START, AUDIT_DATA_END, audit), "",
    ])
    return "\n".join(lines)


def render_decisions_markdown(record: dict[str, Any]) -> str:
    counts = decision_counts(record["items"])
    record["counts"] = counts
    lines = [
        "---", f"audit_id: {record['auditId']}", f"audit_revision: {record['auditRevision']}",
        f"decision_record_version: {record['recordVersion']}", f"last_updated: {record['updatedAt']}",
        "---", "", f"# Decisions for {record['auditId']}", "",
        "> Canonical shared decision status. Update through `compass.py`; do not edit counts or machine data manually.",
        "", "## Summary", "", "| State | Count |", "|---|---:|",
    ]
    for state_name in sorted(key for key in counts if key not in {"total", "attentionRequired"}):
        lines.append(f"| {state_name.replace('-', ' ').title()} | {counts[state_name]} |")
    lines.extend([
        f"| **Total** | **{counts['total']}** |",
        f"| **Attention required** | **{counts['attentionRequired']}** |", "", "## Finding decisions", "",
    ])
    for item in record["items"]:
        lines.extend([
            f"### {item['findingId']} — {item['title']}", "",
            f"- Severity: {item['severity']}", f"- Current state: {item['state']}",
            f"- Selected action: {item.get('action') or ''}", f"- Assigned to: {item.get('assignee') or ''}",
            f"- Priority: {item.get('priority') or ''}", f"- Decided by: {item.get('decidedBy') or ''}",
            f"- Decided at: {item.get('decidedAt') or ''}", f"- Review after: {item.get('reviewAfter') or ''}",
            f"- Related record: {item.get('relatedRecord') or ''}",
            f"- Source decision sets: {', '.join(item.get('sourceDecisionSets', []))}",
            f"- Notes: {item.get('notes') or ''}", "",
        ])
    lines.extend([
        "## Machine-readable source", "",
        "The following block is maintained by `compass.py`. Do not edit it manually.", "",
        embedded_block(DECISION_DATA_START, DECISION_DATA_END, record), "",
    ])
    return "\n".join(lines)


def extract_embedded(path: Path, start: str, end: str) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    pattern = re.escape(start) + r"\s*\n(.*?)\n" + re.escape(end)
    match = re.search(pattern, text, flags=re.S)
    if not match:
        raise RuntimeError(f"Machine-readable Compass block is missing from {path}.")
    try:
        value = json.loads(match.group(1))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Machine-readable Compass block is invalid in {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise RuntimeError(f"Machine-readable Compass block must be an object in {path}.")
    return value


def find_audit_folder(compass: Path, audit_id: str) -> Path:
    normalized = audit_id.upper()
    for base in (compass / "Audits" / "To-Process", compass / "Audits" / "Processed"):
        matches = [path for path in base.glob(f"{normalized}-*") if path.is_dir()]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            raise RuntimeError(f"Multiple audit folders match {normalized}.")
    raise RuntimeError(f"Audit not found: {normalized}")


def audit_paths(folder: Path, audit_id: str) -> tuple[Path, Path]:
    return folder / f"Audit-{audit_id}.md", folder / f"AuditDecisions-{audit_id}.md"


def cmd_audit_create(args: argparse.Namespace) -> int:
    compass, _ = roots()
    state = state_or_error()
    if not state.get("initialized"):
        raise RuntimeError("Compass must be initialized before creating an audit.")
    source = Path(args.input).expanduser().resolve()
    raw = read_json(source)
    if not isinstance(raw, dict) or raw.get("_error"):
        raise ValueError(f"Audit input is missing or invalid JSON: {source}")
    normalized = normalize_audit_input(raw, state)
    audit_id = next_audit_id(compass)
    created = utc_now()
    findings: list[dict[str, Any]] = []
    for index, finding in enumerate(normalized["findings"], start=1):
        findings.append({"findingId": f"{audit_id}-F{index:02d}", **finding})
    audit = {
        "schemaVersion": 1, "auditId": audit_id, "revision": 1,
        "title": normalized["title"], "slug": normalized["slug"],
        "status": "to-process", "createdAt": created, "createdBy": normalized["createdBy"],
        "compassVersion": COMPASS_VERSION, "projectId": normalized["projectId"],
        "projectName": normalized["projectName"], "auditType": normalized["auditType"],
        "method": normalized["method"], "runtimeTesting": normalized["runtimeTesting"],
        "projectChanges": normalized["projectChanges"],
        "executiveSummary": normalized["executiveSummary"], "scope": normalized["scope"],
        "findings": findings, "openQuestions": normalized["openQuestions"],
        "recommendations": normalized["recommendations"],
    }
    record = {
        "schemaVersion": 1, "auditId": audit_id, "auditRevision": 1,
        "recordVersion": 1, "updatedAt": created, "projectId": state.get("projectId"),
        "items": [
            {
                "findingId": finding["findingId"], "title": finding["title"],
                "severity": finding["severity"], "state": "pending", "action": None,
                "assignee": None, "priority": None, "decidedBy": None, "decidedAt": None,
                "reviewAfter": None, "relatedRecord": None, "notes": None,
                "sourceDecisionSets": [],
            }
            for finding in findings
        ],
    }
    folder = compass / "Audits" / "To-Process" / f"{audit_id}-{audit['slug']}"
    ensure_within(compass, folder)
    folder.mkdir(parents=True, exist_ok=False)
    for sub in ("Decision-Sets/Incoming", "Decision-Sets/Processed", "Decision-Sets/Conflicting", "Decision-Sets/Superseded"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
        atomic_write_text(folder / sub / ".gitkeep", "")
    audit_path, decisions_path = audit_paths(folder, audit_id)
    atomic_write_text(audit_path, render_audit_markdown(audit))
    atomic_write_text(decisions_path, render_decisions_markdown(record))
    refresh_status()
    print("PaperCloak Compass — Audit created")
    print(f"Audit ID: {audit_id}")
    print(f"Findings: {len(findings)}")
    counts = audit_counts(findings)
    for severity in SEVERITIES:
        print(f"{severity.title():15} {counts[severity]}")
    print("Created:")
    print(f"  {audit_path.relative_to(compass.parent)}")
    print(f"  {decisions_path.relative_to(compass.parent)}")
    print("Structure validation: passed")
    print("Audit accuracy: requires human or independent review")
    return 0


def audit_records(compass: Path) -> list[tuple[Path, dict[str, Any], dict[str, Any]]]:
    records: list[tuple[Path, dict[str, Any], dict[str, Any]]] = []
    for base in (compass / "Audits" / "To-Process", compass / "Audits" / "Processed"):
        if not base.exists():
            continue
        for folder in sorted(path for path in base.iterdir() if path.is_dir()):
            match = re.match(r"(AUD-\d+)", folder.name, re.IGNORECASE)
            if not match:
                continue
            audit_id = match.group(1).upper()
            audit_path, decisions_path = audit_paths(folder, audit_id)
            if not audit_path.exists() or not decisions_path.exists():
                continue
            records.append((folder, extract_embedded(audit_path, AUDIT_DATA_START, AUDIT_DATA_END), extract_embedded(decisions_path, DECISION_DATA_START, DECISION_DATA_END)))
    return records


def local_git_summary(project: Path, relative_file: Path | None = None) -> dict[str, Any]:
    if not (project / ".git").exists():
        return {"isGit": False}
    def run(*command: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["git", *command], cwd=project, text=True, capture_output=True, check=False)
    branch = run("branch", "--show-current").stdout.strip()
    upstream_proc = run("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    upstream = upstream_proc.stdout.strip() if upstream_proc.returncode == 0 else None
    result: dict[str, Any] = {"isGit": True, "branch": branch or None, "upstream": upstream}
    if relative_file is not None:
        status = run("status", "--porcelain", "--", relative_file.as_posix()).stdout.strip()
        result["fileHasLocalChanges"] = bool(status)
    if upstream:
        counts = run("rev-list", "--left-right", "--count", f"HEAD...{upstream}")
        if counts.returncode == 0:
            left, right = counts.stdout.strip().split()
            result["ahead"] = int(left)
            result["behind"] = int(right)
            result["remoteTrackingMayBeStale"] = True
    return result


def cmd_audit_list(args: argparse.Namespace) -> int:
    compass, project = roots()
    requested_state = args.state
    results = []
    for folder, audit, record in audit_records(compass):
        counts = decision_counts(record["items"])
        if requested_state and counts.get(requested_state, 0) == 0:
            continue
        if args.attention and counts.get("attentionRequired", 0) == 0:
            continue
        results.append((folder, audit, record, counts))
    if args.json:
        payload = []
        for folder, audit, record, counts in results:
            payload.append({
                "auditId": audit["auditId"], "title": audit["title"], "folder": str(folder),
                "auditRevision": audit["revision"], "decisionRecordVersion": record["recordVersion"],
                "counts": counts,
            })
        print(json.dumps(payload, indent=2))
        return 0
    if not results:
        print("No audits matched the requested filter.")
        return 0
    print("PaperCloak Compass — Audit review queue")
    for folder, audit, record, counts in results:
        print(f"\n{audit['auditId']} · {audit['title']}")
        print(f"  Findings: {counts['total']} · Attention required: {counts['attentionRequired']}")
        details = [f"{key}={value}" for key, value in sorted(counts.items()) if key not in {"total", "attentionRequired"} and value]
        print("  " + " · ".join(details))
        if args.git:
            rel = (folder / f"AuditDecisions-{audit['auditId']}.md").relative_to(project)
            info = local_git_summary(project, rel)
            if info.get("isGit"):
                print(f"  Git: branch={info.get('branch') or 'detached'} upstream={info.get('upstream') or 'none'} localChanges={info.get('fileHasLocalChanges')}")
                if info.get("behind", 0):
                    print(f"  WARNING: local remote-tracking reference is {info['behind']} commit(s) behind; run an authorized fetch before relying on it.")
    return 0


def package_actions() -> list[dict[str, Any]]:
    return [
        {"id": "leave-open", "label": "Leave open"},
        {"id": "discuss", "label": "Discuss"},
        {"id": "verify", "label": "Verify / gather evidence"},
        {"id": "create-task", "label": "Create task", "fields": ["assignee", "priority"]},
        {"id": "create-specification", "label": "Create specification", "fields": ["assignee", "priority"]},
        {"id": "defer", "label": "Defer", "fields": ["reviewAfter", "notes"]},
        {"id": "accept-risk", "label": "Accept risk", "fields": ["notes"]},
        {"id": "not-applicable", "label": "Not applicable", "fields": ["notes"]},
        {"id": "duplicate", "label": "Duplicate", "fields": ["relatedRecord", "notes"]},
        {"id": "already-resolved", "label": "Already resolved", "fields": ["relatedRecord", "notes"]},
    ]


def cmd_viewer_package(args: argparse.Namespace) -> int:
    compass, _ = roots()
    audit_id = args.audit_id.upper()
    folder = find_audit_folder(compass, audit_id)
    audit_path, decisions_path = audit_paths(folder, audit_id)
    audit = extract_embedded(audit_path, AUDIT_DATA_START, AUDIT_DATA_END)
    record = extract_embedded(decisions_path, DECISION_DATA_START, DECISION_DATA_END)
    decision_by_id = {item["findingId"]: item for item in record["items"]}
    package_id = f"PCP-{audit_id}-{dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    package = {
        "papercloakCompass": {
            "schemaVersion": PACKAGE_SCHEMA_VERSION,
            "packageVersion": 1,
            "compassVersion": COMPASS_VERSION,
            "stage": "audits",
            "packageType": "audit-review",
            "packageId": package_id,
            "createdAt": utc_now(),
            "createdBy": "PaperCloak Compass Python utility",
            "projectId": audit.get("projectId"),
            "projectName": audit.get("projectName"),
            "viewerRequirements": {"minimumVersion": VIEWER_VERSION, "testedThroughVersion": VIEWER_VERSION},
        },
        "source": {
            "auditId": audit_id,
            "auditRevision": audit["revision"],
            "decisionRecordVersion": record["recordVersion"],
            "auditHash": sha256_json(audit),
            "decisionHash": sha256_json(record),
            "canonicalAuditPath": str(audit_path.relative_to(compass.parent).as_posix()),
            "canonicalDecisionPath": str(decisions_path.relative_to(compass.parent).as_posix()),
        },
        "summary": {
            "title": audit["title"], "executiveSummary": audit["executiveSummary"],
            "findingCounts": audit_counts(audit["findings"]),
            "decisionCounts": decision_counts(record["items"]),
        },
        "audit": {key: value for key, value in audit.items() if key != "findings"},
        "items": [
            {"itemType": "audit-finding", "finding": finding, "currentDecision": decision_by_id.get(finding["findingId"])}
            for finding in audit["findings"]
        ],
        "availableActions": package_actions(),
        "processingRules": {
            "partialApprovalAllowed": True,
            "approvedEditsInvalidateApproval": True,
            "approvedPackageDoesNotModifyProject": True,
            "requiredReasonsFor": ["accept-risk", "not-applicable", "duplicate"],
            "requiredDateFor": ["defer"],
        },
    }
    if args.output:
        output = Path(args.output).expanduser().resolve()
    else:
        output_dir = compass / "Viewer" / "Packages"
        output_dir.mkdir(parents=True, exist_ok=True)
        output = output_dir / f"AuditReview-{audit_id}-{dt.datetime.now().strftime('%Y-%m-%d_%H%M%S')}.json"
    write_json(output, package)
    print(f"Viewer package created: {output}")
    print(f"Open {compass / 'Viewer' / 'CompassViewer.html'} and load or paste the JSON.")
    if args.print_json:
        print(json.dumps(package, indent=2, ensure_ascii=False))
    return 0


def validate_decision_set(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError("Decision set must be a JSON object.")
    envelope = data.get("papercloakCompass")
    if not isinstance(envelope, dict):
        raise ValueError("Missing papercloakCompass envelope.")
    if envelope.get("packageType") != "audit-decision-set":
        raise ValueError("packageType must be 'audit-decision-set'.")
    if envelope.get("stage") != "audits":
        raise ValueError("stage must be 'audits'.")
    if envelope.get("schemaVersion") != PACKAGE_SCHEMA_VERSION:
        raise ValueError(f"Unsupported package schema version: {envelope.get('schemaVersion')}")
    status = str(data.get("status", "")).strip()
    if status not in DECISION_SET_STATUSES:
        raise ValueError(f"status must be one of: {', '.join(DECISION_SET_STATUSES)}")
    decisions = data.get("decisions")
    if not isinstance(decisions, list) or not decisions:
        raise ValueError("decisions must be a non-empty array.")
    seen: set[str] = set()
    for index, item in enumerate(decisions):
        if not isinstance(item, dict):
            raise ValueError(f"decisions[{index}] must be an object.")
        finding_id = require_string(item.get("findingId", ""), f"decisions[{index}].findingId")
        if finding_id in seen:
            raise ValueError(f"Duplicate findingId in decision set: {finding_id}")
        seen.add(finding_id)
        action = str(item.get("action", "")).strip()
        if action not in AUDIT_ACTIONS:
            raise ValueError(f"decisions[{index}].action is invalid: {action}")
        if action in {"accept-risk", "not-applicable", "duplicate"} and not str(item.get("notes", "")).strip():
            raise ValueError(f"decisions[{index}].notes is required for action '{action}'.")
        if action == "defer" and not str(item.get("reviewAfter", "")).strip():
            raise ValueError(f"decisions[{index}].reviewAfter is required for defer.")
    return data


def classify_decisions(data: dict[str, Any], audit: dict[str, Any], record: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    categories: dict[str, list[dict[str, Any]]] = {"clear": [], "alreadyProcessed": [], "duplicate": [], "conflicting": [], "stale": []}
    current = {item["findingId"]: item for item in record["items"]}
    source = data.get("source", {}) if isinstance(data.get("source"), dict) else {}
    audit_stale = source.get("auditRevision") != audit.get("revision") or source.get("auditHash") != sha256_json(audit)
    for decision in data["decisions"]:
        finding_id = decision["findingId"]
        existing = current.get(finding_id)
        entry = {"decision": decision, "current": existing}
        if audit_stale or existing is None:
            categories["stale"].append(entry)
            continue
        current_action = existing.get("action")
        current_state = existing.get("state", "pending")
        if current_state in {"processed", "resolved"}:
            categories["alreadyProcessed"].append(entry)
        elif current_action == decision.get("action") and (existing.get("assignee") or "") == (decision.get("assignee") or ""):
            categories["duplicate"].append(entry)
        elif current_state == "pending" and not current_action:
            categories["clear"].append(entry)
        else:
            categories["conflicting"].append(entry)
    return categories


def state_for_action(action: str, assignee: str | None) -> str:
    if action == "leave-open":
        return "pending"
    if action == "discuss":
        return "discussion"
    if action == "verify":
        return "verification-required"
    if action in {"create-task", "create-specification"}:
        return "assigned" if assignee else "approved"
    if action == "defer":
        return "deferred"
    if action == "accept-risk":
        return "accepted-risk"
    if action == "not-applicable":
        return "not-applicable"
    if action == "duplicate":
        return "duplicate"
    if action == "already-resolved":
        return "resolved"
    raise ValueError(f"Unsupported action: {action}")


def unique_destination(directory: Path, name: str) -> Path:
    candidate = directory / name
    if not candidate.exists():
        return candidate
    stem = Path(name).stem
    suffix = Path(name).suffix
    for index in range(2, 1000):
        candidate = directory / f"{stem}-{index}{suffix}"
        if not candidate.exists():
            return candidate
    raise RuntimeError(f"Unable to select a unique destination in {directory}")


def cmd_import_decisions(args: argparse.Namespace) -> int:
    compass, _ = roots()
    source_path = Path(args.input).expanduser().resolve()
    data = validate_decision_set(read_json(source_path))
    if data["status"] != "approved":
        raise RuntimeError("Only an approved decision set may be processed. Draft and team-review files remain non-authorizing.")
    source = data.get("source")
    if not isinstance(source, dict):
        raise ValueError("Decision set is missing source metadata.")
    audit_id = require_string(source.get("auditId", ""), "source.auditId").upper()
    folder = find_audit_folder(compass, audit_id)
    audit_path, decisions_path = audit_paths(folder, audit_id)
    audit = extract_embedded(audit_path, AUDIT_DATA_START, AUDIT_DATA_END)
    record = extract_embedded(decisions_path, DECISION_DATA_START, DECISION_DATA_END)
    categories = classify_decisions(data, audit, record)
    print(f"Decision set: {data.get('decisionSetId') or data['papercloakCompass'].get('packageId')}")
    labels = (("clear", "Clear to apply"), ("alreadyProcessed", "Already processed"), ("duplicate", "Duplicate approval"), ("conflicting", "Conflicting"), ("stale", "Stale"))
    for key, label in labels:
        print(f"{label:20} {len(categories[key])}")
    exceptions = sum(len(categories[key]) for key in ("alreadyProcessed", "duplicate", "conflicting", "stale"))
    if not args.apply and not args.apply_clear:
        print("No files changed. Re-run with --apply when every item is clear, or --apply-clear to apply only clear items.")
        return 3 if exceptions else 0
    if args.apply and exceptions:
        raise RuntimeError("The decision set contains exceptions. Resolve them or use --apply-clear to apply only clear items.")
    clear = categories["clear"]
    if not clear:
        print("No clear decisions were available to apply. No files changed.")
        return 3
    decision_set_id = str(data.get("decisionSetId") or data["papercloakCompass"].get("packageId") or uuid.uuid4())
    now = utc_now()
    current = {item["findingId"]: item for item in record["items"]}
    for entry in clear:
        decision = entry["decision"]
        item = current[decision["findingId"]]
        action = decision["action"]
        assignee = str(decision.get("assignee") or "").strip() or None
        item.update({
            "state": state_for_action(action, assignee), "action": action,
            "assignee": assignee, "priority": str(decision.get("priority") or "").strip() or None,
            "decidedBy": str(data.get("approvedBy") or data.get("savedBy") or "").strip() or None,
            "decidedAt": str(data.get("approvedAt") or now),
            "reviewAfter": str(decision.get("reviewAfter") or "").strip() or None,
            "relatedRecord": str(decision.get("relatedRecord") or "").strip() or None,
            "notes": str(decision.get("notes") or "").strip() or None,
        })
        sources = item.setdefault("sourceDecisionSets", [])
        if decision_set_id not in sources:
            sources.append(decision_set_id)
    record["recordVersion"] = int(record.get("recordVersion", 0)) + 1
    record["updatedAt"] = now
    atomic_write_text(decisions_path, render_decisions_markdown(record))
    processed_dir = folder / "Decision-Sets" / "Processed"
    processed_dir.mkdir(parents=True, exist_ok=True)
    copied = unique_destination(processed_dir, source_path.name)
    shutil.copy2(source_path, copied)
    receipt = {
        "schemaVersion": 1, "receiptId": str(uuid.uuid4()), "auditId": audit_id,
        "decisionSetId": decision_set_id, "processedAt": now,
        "appliedFindingIds": [entry["decision"]["findingId"] for entry in clear],
        "exceptions": {key: [entry["decision"]["findingId"] for entry in value] for key, value in categories.items() if key != "clear" and value},
        "resultingDecisionRecordVersion": record["recordVersion"],
        "sourceFile": copied.name,
    }
    receipt_path = processed_dir / f"ProcessingReceipt-{dt.datetime.now().strftime('%Y-%m-%d_%H%M%S')}.json"
    write_json(receipt_path, receipt)
    refresh_status()
    print(f"Applied {len(clear)} clear decision(s).")
    print(f"Updated: {decisions_path}")
    print(f"Receipt: {receipt_path}")
    return 0 if not exceptions else 3


def cmd_validate_package(args: argparse.Namespace) -> int:
    path = Path(args.input).expanduser().resolve()
    data = read_json(path)
    if not isinstance(data, dict) or data.get("_error"):
        raise ValueError(f"Invalid JSON: {path}")
    envelope = data.get("papercloakCompass")
    if not isinstance(envelope, dict):
        raise ValueError("Missing papercloakCompass envelope.")
    schema = envelope.get("schemaVersion")
    if schema != PACKAGE_SCHEMA_VERSION:
        raise ValueError(f"Unsupported package schema version: {schema}")
    package_type = envelope.get("packageType")
    if package_type == "audit-decision-set":
        validate_decision_set(data)
    elif package_type != "audit-review":
        print(f"WARNING: generic package type '{package_type}' has only envelope validation in Compass {COMPASS_VERSION}.")
    print("Package validation: passed")
    print(f"Stage: {envelope.get('stage')}")
    print(f"Type: {package_type}")
    print(f"Required Viewer: {envelope.get('viewerRequirements', {}).get('minimumVersion', 'not specified')}")
    return 0


def count_files(path: Path, pattern: str = "*.md") -> int:
    return sum(1 for item in path.glob(pattern) if item.is_file() and item.name != ".gitkeep") if path.exists() else 0


def refresh_status() -> dict[str, Any]:
    compass, _ = roots()
    state = read_json(compass / STATE_FILE) or {}
    audits = audit_records(compass)
    pending_audits = 0
    deferred_findings = 0
    attention_findings = 0
    for folder, _, record in audits:
        if folder.parent.name == "To-Process":
            counts = decision_counts(record["items"])
            if counts["attentionRequired"]:
                pending_audits += 1
            deferred_findings += counts.get("deferred", 0)
            attention_findings += counts["attentionRequired"]
    summary = {
        "auditsRequiringAttention": pending_audits,
        "auditFindingsRequiringAttention": attention_findings,
        "deferredAuditFindings": deferred_findings,
        "draftSpecifications": count_files(compass / "Specifications" / "Draft"),
        "approvedSpecifications": count_files(compass / "Specifications" / "Approved"),
        "inboxTasks": count_files(compass / "Tasks" / "Inbox"),
        "readyTasks": count_files(compass / "Tasks" / "Ready"),
        "activeTasks": count_files(compass / "Tasks" / "Active"),
        "reviewTasks": count_files(compass / "Tasks" / "Review"),
        "blockedTasks": count_files(compass / "Tasks" / "Blocked"),
        "archivedTasks": count_files(compass / "Tasks" / "Archive"),
    }
    if not state.get("initialized"):
        identity = "- Compass has not been initialized for this project."
        next_action = "- Initialize Compass for this project."
    else:
        identity = f"- Project: {state.get('projectName')}\n- Project ID: {state.get('projectId')}\n- Compass version: {COMPASS_VERSION}"
        next_action = "- Review pending audit findings." if attention_findings else "- Describe the next project operation."
    rows = [
        ("Audits requiring attention", pending_audits),
        ("Audit findings requiring attention", attention_findings),
        ("Deferred audit findings", deferred_findings),
        ("Draft specifications", summary["draftSpecifications"]),
        ("Approved specifications", summary["approvedSpecifications"]),
        ("Inbox tasks", summary["inboxTasks"]), ("Ready tasks", summary["readyTasks"]),
        ("Active tasks", summary["activeTasks"]), ("Review tasks", summary["reviewTasks"]),
        ("Blocked tasks", summary["blockedTasks"]), ("Archived tasks", summary["archivedTasks"]),
    ]
    lines = [
        "# Compass status", "", "> Generated by PaperCloak Compass — do not edit manually.", "",
        f"Generated: {utc_now()}", "", "## Identity", "", identity, "", "## Summary", "",
        "| Area | Count |", "|---|---:|",
    ]
    lines.extend(f"| {label} | {value} |" for label, value in rows)
    lines.extend(["", "## Suggested next operation", "", next_action, ""])
    atomic_write_text(compass / "STATUS.md", "\n".join(lines))
    return summary


def cmd_status(args: argparse.Namespace) -> int:
    summary = refresh_status()
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print("PaperCloak Compass status refreshed.")
        for key, value in summary.items():
            print(f"{key}: {value}")
    return 0


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description="PaperCloak Compass utility")
    root.add_argument("--version", action="version", version=f"PaperCloak Compass {COMPASS_VERSION}")
    sub = root.add_subparsers(dest="command", required=True)

    check_parser = sub.add_parser("check", help="Read-only identity and structure check")
    check_parser.add_argument("--json", action="store_true")
    check_parser.set_defaults(func=cmd_check)

    init_parser = sub.add_parser("init", help="Initialize Compass deterministically")
    init_parser.add_argument("--project-name")
    init_parser.add_argument("--prefix")
    init_parser.add_argument("--force", action="store_true")
    init_parser.set_defaults(func=cmd_init)

    reset_parser = sub.add_parser("reset", help="Archive project state and return Compass to an uninitialized template")
    reset_parser.add_argument("--dry-run", action="store_true")
    reset_parser.add_argument("--yes", action="store_true")
    reset_parser.set_defaults(func=cmd_reset)

    marker_parser = sub.add_parser("repair-marker", help="Restore a missing root marker from matching shared state")
    marker_parser.add_argument("--force", action="store_true")
    marker_parser.set_defaults(func=cmd_repair_marker)

    status_parser = sub.add_parser("status", help="Regenerate STATUS.md from canonical records")
    status_parser.add_argument("--json", action="store_true")
    status_parser.set_defaults(func=cmd_status)

    audit_parser = sub.add_parser("audit", help="Create and inspect deterministic audit records")
    audit_sub = audit_parser.add_subparsers(dest="audit_command", required=True)
    audit_create = audit_sub.add_parser("create", help="Create canonical audit Markdown from structured LLM JSON")
    audit_create.add_argument("--input", required=True)
    audit_create.set_defaults(func=cmd_audit_create)
    audit_list = audit_sub.add_parser("list", help="List audits and canonical decision states")
    audit_list.add_argument("--state", choices=("pending", "discussion", "verification-required", "assigned", "approved", "deferred", "accepted-risk", "not-applicable", "duplicate", "resolved", "conflict"))
    audit_list.add_argument("--attention", action="store_true", help="Show only audits with findings needing attention")
    audit_list.add_argument("--git", action="store_true", help="Show local Git/upstream tracking information without network access")
    audit_list.add_argument("--json", action="store_true")
    audit_list.set_defaults(func=cmd_audit_list)

    viewer_parser = sub.add_parser("viewer-package", help="Create a portable JSON package for CompassViewer.html")
    viewer_sub = viewer_parser.add_subparsers(dest="viewer_command", required=True)
    viewer_audit = viewer_sub.add_parser("audit", help="Create an audit-review Viewer package")
    viewer_audit.add_argument("audit_id")
    viewer_audit.add_argument("--output")
    viewer_audit.add_argument("--print-json", action="store_true")
    viewer_audit.set_defaults(func=cmd_viewer_package)

    import_parser = sub.add_parser("import-decisions", help="Validate and consolidate an approved audit decision set")
    import_parser.add_argument("input")
    mode = import_parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="Apply only when every item is clear")
    mode.add_argument("--apply-clear", action="store_true", help="Apply clear items and leave exceptions unchanged")
    import_parser.set_defaults(func=cmd_import_decisions)

    validate_parser = sub.add_parser("validate-package", help="Validate a Viewer or decision JSON package")
    validate_parser.add_argument("input")
    validate_parser.set_defaults(func=cmd_validate_package)
    return root


def main() -> int:
    args = parser().parse_args()
    try:
        return args.func(args)
    except (RuntimeError, ValueError, OSError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
