# PaperCloak Compass

> **Find the course. Preserve the context.**

PaperCloak Compass is a free, open-source, project-local workflow for organizing work with LLMs. It stores project context, tasks, specifications, decisions, audits, tests, reports, and evidence in ordinary Markdown files and folders.

**Compass** is the persistent system. **The Steward** is the LLM role that helps the user operate it. The Steward guides and explains; the user remains in control.

## Start Compass

Tell the LLM:

> **Start Compass**

Equivalent phrases include:

- Start PaperCloak Compass.
- Use Compass for this project.
- Act as my Steward.
- Steward, continue.

The repository-root `AGENTS.md` maps these phrases to this workflow. Starting Compass performs a read-only identity and structure check, then presents the operation menu. It does **not** authorize implementation, file movement, logging, deployment, deletion, or another consequential action.

## Deterministic initialization

Initialization is performed by the included standard-library Python utility, not improvised independently by each LLM.

From the project root:

```text
python3 PaperCloak-Compass/tools/compass.py init
```

Windows alternative:

```text
py -3 PaperCloak-Compass/tools/compass.py init
```

Convenience launchers are also provided:

```text
PaperCloak-Compass\tools\compass.cmd init
./PaperCloak-Compass/tools/compass.sh init
```

The initializer:

1. verifies the expected folder layout;
2. generates one project UUID;
3. creates the shared root marker `.papercloak-project`;
4. creates `PaperCloak-Compass/COMPASS-STATE.json` with the same UUID;
5. initializes the identity section of `PROJECT.md` using deterministic defaults;
6. restores a clean `STATUS.md`;
7. checks whether Compass files appear to be ignored by Git, when Git is present;
8. prints the exact files that teammates should commit or copy.

Use `--project-name` or `--prefix` to override the safe defaults:

```text
python3 PaperCloak-Compass/tools/compass.py init --project-name "Example Project" --prefix EX
```

The marker and state files are shared project files. Commit or copy both `.papercloak-project` and the complete `PaperCloak-Compass/` folder so teammates receive the same identity and workflow records.

## Startup identity check

`Start Compass` should run:

```text
python3 PaperCloak-Compass/tools/compass.py check --json
```

The check returns one of three outcomes:

- **ready** — marker, state, project profile, and required structure agree;
- **needs_attention** — an initialized workspace exists, but a marker is missing or identity evidence disagrees;
- **initialization_required** — Compass has not been initialized for this project.

A missing root marker must not silently erase or replace existing Compass records. The Steward should explain that the marker may have been omitted from a commit or copied package and offer a safe repair or reinitialization choice.

Git is optional. Compass works in ordinary folders, ZIPs, network shares, other version-control systems, and offline projects. File creation dates, absolute paths, usernames, machine names, and Git remotes are not required identity signals.

## Operation menu

### Understand

1. **Audit** — Inspect the whole project or a specified area and document findings. Do not fix findings.
8. **Show status** — Give a concise, read-only workflow summary.
12. **Validate workflow artifacts** — Check workflow consistency and readiness without changing project code.

### Plan

2. **Process audits** — Convert completed audit findings into individual work-item files.
3. **Plan new work** — Turn a feature, bug, upgrade, or idea into actionable work items.
4. **Prepare tasks** — Refine, split, prioritize, and identify dependencies for inbox tasks.
11. **Initialize or update project profile** — Discover project facts and propose project-specific context.

### Execute

5. **Implement a task** — Implement one approved Ready task and verify it.
6. **Review completed work** — Independently check one task in Review.
7. **Test or verify** — Perform requested build, automated, browser, integration, or regression testing.

### Maintain

9. **Workflow maintenance** — Archive, cancel, reprioritize, or repair workflow records.
10. **Generate report** — Save a Markdown, HTML, or dual-format report.

A user may select an operation by number, name, or ordinary language. The Steward may recommend a sensible next operation, but the user chooses the course.

For a new project, initialize the project identity and profile, then plan or audit the work. For an existing project, show status or describe the help needed.

## Workflow states

```text
Inbox → Ready → Active → Review → Archive
                  ↘ Blocked ↗
```

Folder location is the current workflow state. A failed review returns work to an actionable state; it is not archived as accepted.

## Folder meanings

- `Audits/To-Process`: completed audit reports not yet converted into work items.
- `Audits/Processed`: audit reports successfully converted or deliberately closed.
- `Tasks/Inbox`: proposed work needing preparation or approval.
- `Tasks/Ready`: approved and sufficiently defined work.
- `Tasks/Active`: work currently being implemented; one active task by default.
- `Tasks/Review`: implemented work awaiting independent review.
- `Tasks/Blocked`: work that cannot proceed, with the blocker recorded.
- `Tasks/Archive`: accepted, cancelled, or otherwise closed work.
- `Specifications/Draft`, `Approved`, and `Archive`: behavioural requirements through their lifecycle.
- `Decisions`: durable architectural and product decisions.
- `Tests`: reusable definitions and dated evidence.
- `Reports`: generated read-only snapshots.
- `Logs/YYYY/MM`: chronological operation records.
- `Exports/GitHub`: optional issue-ready files; export never publishes automatically.
- `Archive/SafeToDelete`: reset archives retained for manual inspection.
- `PROJECT.md`: project facts, constraints, commands, and protected areas.
- `STATUS.md`: generated workflow dashboard; do not edit manually.

## When a specification is required

Create a specification when work introduces new behaviour, affects multiple components, contains unresolved product or architectural decisions, or is expected to produce multiple implementation tasks. A small, well-bounded change may proceed directly as a task.

## Rules applying to every operation

1. Respect project instructions and the user's current scope.
2. Do not expose credentials, secrets, personal data, or sensitive values. Redact while preserving useful location evidence.
3. Preserve unrelated and pre-existing changes. Never assume an uncommitted change belongs to the current Steward or a previous AI session.
4. Do not change schemas or data, deploy, send messages, delete material, or perform another consequential action without explicit authorization.
5. Separate confirmed evidence, inferences, recommendations, and unresolved questions.
6. Cite project evidence with paths and line numbers when practical.
7. Record commands and tests with actual outcomes; never claim an unrun test passed.
8. Use stable task IDs in the form `PROJECT-0001`; never reuse an ID.
9. Use one Markdown file per task, named `<ID>-<short-slug>.md`.
10. Move workflow records only after required output is written and verified.
11. Prefer archival over deletion and require exact confirmation for destructive maintenance.
12. Complete one implementation or review per invocation unless a batch is explicitly authorized.
13. Read relevant approved specifications and accepted decisions before related planning or implementation.

## Readiness

Severity describes impact; priority describes scheduling. They are not interchangeable.

A task may move from Inbox to Ready only after approval and when it has a clear outcome, explicit scope and exclusions, evidence or business justification, measurable acceptance criteria, a verification plan, dependencies, security and data impact, rollback considerations where relevant, and no unresolved decision that could materially change implementation.

## Logging

Create a log only after the user selects an operation. A menu-only `Start Compass` invocation creates no log.

Log path:

```text
Logs/YYYY/MM/YYYY-MM-DD_HHMMSS_<operation>_<subject-or-task-id>.md
```

Use `Templates/Log.md`. Record timing, sanitized request, inputs, changes, commands, tests, prior and resulting state, outcome, blockers, risks, and relevant version-control status. Never copy a sensitive prompt blindly into a log.

## Operation instructions

### 1. Audit

Determine scope, audit type, evidence, runtime-testing permission, exclusions, and depth. Default to a static evidence-based audit with no fixes. The Steward writes structured audit JSON matching `Viewer/schemas/audit-input.schema.json`, then runs `compass.py audit create --input <file>`. Python assigns stable audit/finding IDs and creates `Audit-AUD-XXXX.md` plus `AuditDecisions-AUD-XXXX.md`. Do not manually improvise those canonical files when the Python operation is available.

### 2. Process audits

Convert actionable findings into separate tasks using `Templates/Task.md`, preserving source audit and finding IDs. Write and validate all tasks in `Tasks/Inbox` before moving the source audit to `Audits/Processed`.

### 3. Plan new work

Clarify outcome, scope, constraints, acceptance criteria, dependencies, and verification. Use an approved specification when required by the rule above. Write proposed tasks to `Tasks/Inbox`; do not mark them Ready automatically.

### 4. Prepare tasks

Refine selected Inbox tasks, inspect relevant evidence, split oversized work, preserve cross-links, and obtain approval before moving tasks to `Tasks/Ready`.

### 5. Implement a task

Select one Ready task, confirm dependencies and criteria, move it to Active, implement only authorized scope, verify proportionately, and record evidence. Move successful work to Review or genuinely blocked work to Blocked. Do not accept it during implementation.

### 6. Review completed work

Independently review one task against its criteria, changed work, and test evidence. Do not quietly repair defects. Accept to Archive, return revisions to Ready, or move external blockers to Blocked.

### 7. Test or verify

Clarify target, environment, permissions, and defect handling. Execute only authorized tests, preserve evidence, and do not repair failures without separate authorization.

### 8. Show status

Read workflow metadata and summarize counts, active work, blockers, pending audits, review queue, and sensible next choices. Do not edit or move records.

### 9. Workflow maintenance

Clarify exact records and outcome. Repair mismatches, reprioritize, archive, or cancel as directed. Require confirmation before deletion or bulk movement.

### 10. Generate report

Determine subject, scope, format, detail, and destination. Reports are read-only snapshots and must not change workflow state. Keep facts distinct from recommendations.

### 11. Initialize or update project profile

Identity initialization must use `compass.py init`. After identity is established, the Steward may inspect project files and propose additions to `PROJECT.md`. Present proposed content and wait for approval before replacing confirmed project information. This operation changes Compass documentation only.

### 12. Validate workflow artifacts

Perform a read-only consistency check for unique IDs, metadata/folder agreement, valid references, dependencies, readiness gates, evidence, sensitive-information hygiene, and status accuracy. Write findings to `Reports/Markdown`; repair only through a later maintenance operation.

## Specifications and decisions

Use stable IDs (`SPEC-0001`, `DEC-0001`) and cross-link them from tasks. Accepted decisions must not be silently rewritten. Supersede them with a new decision or clearly recorded amendment.

## Safe reset

One Python implementation provides identical behaviour across operating systems:

```text
python3 PaperCloak-Compass/tools/compass.py reset --dry-run
python3 PaperCloak-Compass/tools/compass.py reset
```

The reset archives project-specific records under `Archive/SafeToDelete/reset-TIMESTAMP`, restores blank project and status templates, resets `COMPASS-STATE.json` to an uninitialized state, and removes the matching root marker. It never permanently deletes the archive.

Convenience commands:

```text
PaperCloak-Compass\tools\compass.cmd reset
./PaperCloak-Compass/tools/compass.sh reset
```

## Portability and teamwork

Compass is project-neutral and does not require Git, a hosted service, a database, or an account. When sharing a project, include:

```text
.papercloak-project
PaperCloak-Compass/
```

Do not ignore these paths unless intentionally creating a private single-user Compass workspace. Shared state must not contain access tokens, absolute local paths, usernames, machine names, or secrets.

## Licence

PaperCloak Compass is available under the MIT License.

## Deterministic audits and the Compass Viewer

The Steward reasons about an audit and writes structured JSON. Python validates that input and generates the canonical Markdown records:

```text
python3 PaperCloak-Compass/tools/compass.py audit create --input audit-result.json
python3 PaperCloak-Compass/tools/compass.py audit list --attention
python3 PaperCloak-Compass/tools/compass.py viewer-package audit AUD-0001
```

Open `Viewer/CompassViewer.html`, then load a package file or paste its JSON. The same permanent Viewer is intended for Compass stages including audits, tasks, tests, decisions, reports, and exports; version 0.2.0 provides the complete audit adapter and a generic read-only adapter for other package types.

The Viewer saves decision JSON as **Draft**, **Ready for team review**, or **Approved for processing**. It cannot change project files. Import an approved set through Python, previewing duplicate, stale, already-processed, and conflicting entries before applying clear choices:

```text
python3 PaperCloak-Compass/tools/compass.py import-decisions AuditDecisionSet-....json
python3 PaperCloak-Compass/tools/compass.py import-decisions AuditDecisionSet-....json --apply
```

Viewer JSON is temporary and regenerable. `Audit-AUD-XXXX.md` and `AuditDecisions-AUD-XXXX.md` remain canonical.

> “The Machine is only a tool after all, which can help humanity progress faster by taking some of the burdens of calculations and interpretations off its back. The task of the human brain remains what it has always been; that of discovering new data to be analyzed, and of devising new concepts to be tested.”  
> — Isaac Asimov, “The Evitable Conflict,” *I, Robot* (1950)

PaperCloak Compass was created by **Travis MacDonald**.
