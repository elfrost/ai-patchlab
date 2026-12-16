# Project: ai-patchlab

> Ce fichier est lu automatiquement par Claude Code au début de chaque session.
> Il définit les règles, standards et contexte du projet.

## About
AI PatchLab is an AI-assisted security remediation toolkit. The MVP focuses on a local Python scanner that accepts a repository path, normalizes security findings, and writes JSON plus Markdown reports for remediation planning.
This project can optionally include a parallel Codex/OpenAI runtime via `AGENTS.md` and `.agents/skills/`.

## Project Awareness & Context
- Always read ROADMAP.md at the start of a new conversation to understand the current state
- Check DECISIONS.md for past architectural decisions and context
- Check PRPs/ folder for any existing implementation plans
- Read examples/ before implementing new features to match existing patterns
- Check INITIAL.md for the current feature requirements
- Run `/status` at the start of a session for a quick project snapshot

## Tech Stack
- Python 3.11+
- Local CLI scanner foundation (Semgrep, Gitleaks, Trivy, pip-audit, opt-in local AI review)
- JSON and Markdown report generation
- Data stack selected for repository analysis workflows
- MySQL 8.0 (aiomysql for async, available but not required in v0.1)
- Playwright (optional extra `[scraping]`, si scraping requis plus tard)
- Discord webhooks (alertes optionnelles plus tard)
- Loguru (logging)
- pytest + pytest-asyncio + pytest-mock (testing)
- ruff + black (linting/formatting)
- httpx (async HTTP client)
- pydantic + pydantic-settings + python-dotenv (validation + config)
- Standard-library `subprocess` for external scanner runners (no remote endpoints)

## Key Directories
- `fingerprint/` — Web template fingerprinting (v0.1, experimental): seed loader, extractors, indexer CLI, web probe, matchers, scoring, JSON+MD match report. Local-first, single-target probe, probabilistic signal only.
- `fingerprint/models.py` — Frozen dataclasses (`RepoFingerprint`, `AssetFingerprint`, `HtmlSignature`, `MatchResult`, `MatchSignal`) and the canonical `band_for_score()` helper used by writer and validator
- `fingerprint/config.py` — `FingerprintConfig` (pydantic-settings, `AI_PATCHLAB_FINGERPRINT_` env prefix): bytes cap per asset, asset cap per target, timeouts, user agent
- `fingerprint/git_seeds.py` — Loader + validator for `fingerprint/seeds/repos.json` + deterministic `slug_from_repo_url`
- `fingerprint/seeds/repos.json` — Curated seed list (committed; expand via PR only)
- `fingerprint/extractors/` — Pure functions over a cloned repo: `favicon.py`, `static_assets.py`, `html_signatures.py`
- `fingerprint/repo_index.py` — Clones a seed via `scanner.git_source.cloned_repo`, runs extractors, writes `fingerprint/db/<slug>.json`
- `fingerprint/run_index.py` — CLI: `.venv/Scripts/python.exe fingerprint/run_index.py --rebuild` / `--repo-url <url>`
- `fingerprint/web_probe.py` — Sync `httpx.Client` probe with robots.txt respect, scheme allowlist, hard bytes/asset caps; optional `transport=` param for tests
- `fingerprint/matchers/` — `asset_hash.py`, `html_regex.py`; registered in `fingerprint/matchers/__init__.py:MATCHERS`
- `fingerprint/scoring.py` — Bounded weighted score (`WEIGHT_VALUES`) — single source of truth, tested directly
- `fingerprint/run_match.py` — CLI: `.venv/Scripts/python.exe fingerprint/run_match.py --target <url>` → writes `reports/fingerprint/match_<host>_<UTC>.json` + `.md`; always exits 0
- `fingerprint/report.py` — JSON + Markdown writer for match results; disclaimer block is mandatory
- `fingerprint/db/` — Per-repo fingerprint JSONs (gitignored except `.gitkeep`; regenerable from seeds)
- `reports/fingerprint/` — Generated match reports
- `scanner/` — Scanner CLI, finding model, recommendation enrichment, report generation, scanner registry
- `scanner/run_scan.py` — CLI entry point (`.venv/Scripts/python.exe scanner/run_scan.py --repo <path>` or `--from-git-url <url>`)
- `scanner/git_source.py` — Shallow-clone a public git URL into a temp directory via the `cloned_repo` context manager; cleanup-on-exit, `shell=False`, no remote API calls
- `scanner/paths.py` — `rebase_finding_paths(findings, repo_root)` rewrites each finding's `file` (and `id` when it embeds the same path) to a repo-relative POSIX path so reports survive temp-dir cleanup
- `scanner/ignore.py` — `apply_ignore(findings, patterns)` + `load_ignore_patterns(path)` provide `.gitignore`-style path suppression of findings (used by the `--ignore-file` CLI flag). Empty-file findings are never suppressed. `DEFAULT_SAMPLE_IGNORE_PATTERNS` holds the demo/sample/example subtree patterns opted into via the `--ignore-samples` flag
- `scanner/models.py` — Normalized `Finding` dataclass + severity/confidence enums + `FINDING_FIELDS`; `Finding.is_meta` flags scanner-infrastructure findings that `--min-severity` must never drop
- `scanner/recommendations.py` — Deterministic keyword-based recommendation enrichment
- `scanner/coverage.py` — Per-scanner coverage derived from meta findings (`ToolCoverage`, `build_coverage`, `EXPECTED_TOOLS`, `is_complete`); feeds `reports/coverage.json` and the report's Scan Coverage block
- `scanner/verdict_corpus.py` — Corpus validation and aggregation (`validate_payload` reports every problem in one pass, `load_corpus` reads `corpus/verdicts/`)
- `scanner/run_verdict_check.py` — CLI: `--check <verdicts.json>` (exit 2 on any problem, required by `/daily` Phase 4) and `--summary` (count the whole corpus)
- `scanner/run_orphan_check.py` — CLI: finds `/daily` runs that died without recording themselves (a `runs_recent` entry left `in-progress` by an earlier day, or `reports/<slug>/` output newer than `last_run` with no post and no run record). Exit 2 on any orphan, required by `/daily` Phase 0; `--write-pause` creates `.daily-paused`, `--acknowledge` closes the orphans after review
- `corpus/verdicts/` — Committed dismissal corpus, one file per scan; the durable half, since `reports/` is gitignored
- `scanner/verdicts.py` — Dismissal records (`VerdictRecord`, `summarize_removed`, `count_by_reason`, `load_records`) with closed `SCANNER_REASON_CODES` / `CURATION_REASON_CODES` vocabularies; feeds `reports/verdicts.json` and the report's Dismissed section
- `scanner/report_markdown.py` — Markdown rendering, split out of `report.py` to stay under the 300-line ceiling (`write_markdown_report` is still re-exported from `scanner.report`)
- `scanner/confidence.py` — Centralized `Finding.confidence` rules (one function per scanner + `confidence_for_meta_finding` for shared `not-installed` / `scan-error` / etc.)
- `scanner/report.py` — JSON + Markdown report writers (severity-grouped, "Top Findings" highlight block, patch suggestion blocks); also exposes `filter_by_min_severity` and `select_top_findings`
- `scanner/config.py` — Disabled-by-default AI review configuration loaded from environment / `.env` (`AI_PATCHLAB_*`)
- `scanner/remediation/` — Deterministic patch suggestion engine (`patch_suggestions.py`) for known vulnerability patterns
- `scanner/scanners/` — Scanner adapters: `semgrep.py`, `gitleaks.py`, `trivy.py`, `dependency_scan.py`, `ai_review.py`, plus `common.py` placeholder helper and `__init__.py` registry (`SCANNERS`)
- `scanner/tools/` — External scanner process runners: `semgrep_runner.py`, `gitleaks_runner.py`, `trivy_runner.py`, `pip_audit_runner.py`, `ai_review_runner.py`; plus `requirements_sanitizer.py`, which strips editable and local-path lines from a target's requirements files before pip-audit sees them
- `reports/` — Generated security reports (`security_report.json`, `security_report.md`)
- `reports/verdicts.json` — Dismissal corpus: one row per rule family removed, with a reason code and a count
- `reports/coverage.json` — Per-scanner coverage manifest written on every scan (what each tool actually examined, plus a `complete` flag)
- `reports/raw/` — Raw scanner JSON outputs (`semgrep.json`, `gitleaks.json`, `trivy.json`, `pip-audit.json`, `ai-review.json` when enabled)
- `src/` — Legacy scaffold entry point (kept for template parity)
- `src/main.py` — Legacy point d'entrée (`python -m src.main`) — currently a loguru-wired async stub with TODOs
- `.github/workflows/ci.yml` — CI: ruff + black + pytest on Python 3.11 and 3.13 (the 3.13 leg catches stdlib removals such as PEP 594 dropping `cgi`)
- `reports/disclosures/` — Drafted private disclosure emails awaiting a manual send (gitignored with the rest of `reports/`)
- `tests/` — Tests pytest (`test_scanner_foundation.py`, `test_semgrep_scanner.py`, `test_gitleaks_scanner.py`, `test_trivy_scanner.py`, `test_dependency_scan.py`, `test_ai_review.py`, `test_patch_suggestions.py`, `test_recommendations.py`, `test_meta_findings.py`, `test_confidence_field_rules.py`, `test_coverage.py`, `test_verdicts.py`, `test_verdict_corpus.py`, `test_orphan_check.py`)
- `tests/conftest.py` — Fixtures partagées (`mock_db`, `mock_http_client`, `mock_discord`, `test_config`, session `event_loop`)
- `examples/` — Code de référence — LIRE AVANT D'IMPLÉMENTER (api_client, config, discord_alert, mysql, playwright_scraper, scheduler, service)
- `PRPs/` — Product Requirements Prompts (actifs)
- `PRPs/done/` — PRPs complétés (archive — `2026-05-12-trivy-integration.md`, `20260513-phase-3-ai-review-behavior.md`)
- `PRPs/templates/` — Templates PRP réutilisables (`prp_base.md`)
- `docs/` — GitHub Pages site (Jekyll, theme `cayman`): `_config.yml`, `index.md` (landing: intro, six featured scans, compact 83-row table), `scan-log.md` (full prose archive of every scan entry), `fixed.md` + `clean.md` (curated collections generated from the index table — never from keyword inference), `scans/` (per-scan write-ups), top-level pages (`work-with-me.md` conversion funnel, `daybreak-and-local-first.md` positioning essay vs OpenAI Daybreak), `templates/scan-post.md` (template, excluded from publish)
- `logs/` — Log files (gitignored except .gitkeep)
- `AGENTS.md` — Codex/OpenAI runtime instructions (kept in parity with this file)
- `.agents/skills/` — Codex skills for repeatable workflows (one folder per skill — kickoff, generate-prp, execute-prp, fix-issue, pipeline, tdd, review-code, refactor, retrospective, next, upgrade-status, status, audit-project, housekeeping, cleanup, security-scan, dependency-check, performance, document, monitor-setup, rollback, create-skill, daily, ez-project-workflow)
- `.claude/commands/` — Claude slash command definitions (one Markdown file per command)
- `.claude/agents/` — Claude subagent definitions (architect, code-reviewer, debugger, dependency-manager, documentation-writer, integration-tester, orchestrator, performance-profiler, refactorer, release-manager, researcher, security-auditor, smart-context, tester)
- `.claude/pipelines/` — Reusable pipeline YAML definitions (`feature.yml`, `bugfix.yml`, `security.yml`, `release.yml`)

## Coding Standards

### Python
- Type hints REQUIRED on all functions
- Docstrings Google-style on public functions
- Files max 300 lines — split if bigger (note: `scanner/remediation/patch_suggestions.py` is ~280 lines and approaching the limit)
- Variable/function names in English
- Comments OK in French
- Use `async/await` for all I/O when async is appropriate (the scanner core is synchronous on purpose because it waits for scanner subprocesses; `src/main.py` and DB code use async)
- Logging with `loguru` — never use print() in production code (note: `scanner/run_scan.py` uses `print()` only to emit CLI report paths; this is intentional for the local CLI surface)
- Config via `.env` files / `AI_PATCHLAB_*` env vars — never hardcode secrets (see `examples/config_pattern.py` and `scanner/config.py`)
- Use `pathlib.Path` for file paths
- Use `pydantic` models for data validation (config); use `@dataclass(frozen=True)` for internal normalized records (e.g. `Finding`)
- Always run external scanner subprocesses with `shell=False` and an explicit argv list

### File Structure
- One class per file for major components
- Group related functions in modules
- `__init__.py` should only contain imports (the `scanner/scanners/__init__.py` registry tuple `SCANNERS` is the canonical pattern for scanner registration)
- Keep utils genuinely generic

### Naming
- Files: `snake_case.py`
- Classes: `PascalCase`
- Functions/variables: `snake_case`
- Constants: `UPPER_SNAKE_CASE`
- Private: prefix with `_`

### Scanner adapter contract
- Each scanner in `scanner/scanners/` exposes one `scan_<name>(repo_path: Path, reports_dir: Path) -> list[Finding]` function and is registered in `scanner/scanners/__init__.py:SCANNERS`
- Scanners must never raise on a missing or failing external tool — emit a normalized `info` finding instead so the report still completes
- Each adapter pipes its findings through `apply_patch_suggestions(enrich_findings(...))` before returning
- Each external tool runner lives in `scanner/tools/<tool>_runner.py`, returns a frozen `*Result` dataclass, writes the raw JSON to `reports/raw/<tool>.json`, and executes an explicit argument list with `shell=False` and captures stdout/stderr
- New scanners must follow the same registry + runner split — do not call subprocesses directly from `scanner/scanners/*`
- Any finding built with `confidence_for_meta_finding(...)` must also set `is_meta=True` so `--min-severity` cannot drop it
- Every suppression step in `run_scan` records what it removed via `summarize_removed(before, after, reason_code)` — a narrower report must never shrink its own numbers silently (ADR-016)
- `reason_code` values are a closed vocabulary in `scanner/verdicts.py`; add a code to the module rather than inventing one at a call site, or the corpus stops being countable
- Curation rows are hand-written JSON, so the dataclass never runs on them — `/daily` Phase 4 MUST get exit 0 from `scanner/run_verdict_check.py --check` before publishing (ADR-017). `rule` is required on every row; `verdict` takes one of five values and the sentence goes in `detail`
- `confirmed-real` is first-party only; an upstream dependency merely behind a fixed version is `dependency-currency`
- Coverage is derived from the raw `collect_findings` output **before** `apply_ignore` (`scanner/run_scan.py`) — `--ignore-file` does not exempt meta findings, so deriving it later would let a path pattern hide the fact that a tool never ran
- Adding a scanner to `SCANNERS` requires adding its `Finding.tool` value to `scanner/coverage.py:EXPECTED_TOOLS`; `tests/test_coverage.py::TestRegistryDrift` fails until you do
- `Finding.confidence` values come from `scanner/confidence.py` — never inline `confidence="high"` / `"medium"` / `"low"` in a scanner adapter; add or reuse a rule function instead

### Fingerprint adapter contract
- Extractors in `fingerprint/extractors/` are pure functions over a cloned repo path (and the active `FingerprintConfig` when bytes caps matter). They never call subprocess, never reach the network, and never raise on a missing file — they return `None` or an empty tuple.
- Matchers in `fingerprint/matchers/` take a `(RepoFingerprint, TargetSnapshot)` pair and return `list[MatchSignal]`. They are registered in `fingerprint/matchers/__init__.py:MATCHERS`. A mismatch is the empty list, not an exception.
- The indexer (`fingerprint/repo_index.py:index_seed`) is the only place that performs a git clone in this module. It clones through `scanner.git_source.cloned_repo` — never re-implement cloning.
- The web probe (`fingerprint/web_probe.py:fetch_target`) is the only place that makes outbound HTTP requests. Scheme allowlist is `http`/`https` only; `robots.txt` is honoured before any other fetch; bytes per asset and total assets per target are hard-capped.
- The match CLI (`fingerprint/run_match.py`) always exits 0 (partial-result discipline). An empty DB, an unreachable target, a bad scheme, and a robots disallow all produce a valid JSON + Markdown report with the appropriate `notes` value.
- The Markdown report ALWAYS includes the disclaimer (`fingerprint/report.py:DISCLAIMER`). Tests assert the disclaimer is present even for empty result sets, and that attribution words ("confirmed", "proven", "stolen", "copied") never appear.
- Score banding goes through `band_for_score()` in `fingerprint/models.py` — single source of truth for both the validator (`MatchResult.__post_init__`) and the writer.
- Seed list (`fingerprint/seeds/repos.json`) is curated and committed. Adding a new entry is a human PR — never auto-discover repos via the GitHub API.

## Slash Commands (Claude Code)
```
/kickoff              — Interview interactive → génère INITIAL.md
/generate-prp FILE    — Recherche + génère un PRP d'implémentation
/execute-prp FILE     — Exécute un PRP (implémente la feature)
/review-code          — Code review automatisée
/status               — Snapshot rapide de l'état du projet
/next                 — Suggère les 1-3 prochaines actions selon l'état actuel du projet
/upgrade-status       — Compare le projet au template courant; liste les features manquantes
/audit-project        — Audit du CLAUDE.md
/cleanup              — Analyse de dead code
/housekeeping         — Mise à jour docs post-implémentation
/rollback             — Rollback sécuritaire des changements
/retrospective [PRP]  — Rétrospective: vide=sprint 2 semaines, "last" ou nom de PRP=self-healing per-PRP en contexte frais
/create-skill DESC    — Génère un nouveau skill (command + agent) à partir d'une description
/upgrade-to-project   — Upgrade MVP vers Project mode (orchestrator + extended phases)
/security-scan [PATH] — Full security audit: secrets, deps vulnérables, OWASP patterns
/refactor [PATH]      — Analyse code smells + complexité, refactoring ciblé avec validation
/fix-issue DESC       — End-to-end: diagnose -> fix -> test -> review -> commit
/idea-to-pr DESC      — End-to-end: idea -> research -> design -> implement -> test -> review -> PR
/pipeline NAME [DESC] — Execute un pipeline (feature, bugfix, security, release, ou custom)
/dependency-check     — Audit dependances: vulnerabilites, updates, compatibilite
/do DESC              — Smart router (file: `smart-router.md`): décris ce que tu veux → route vers la bonne action
/document [SCOPE]     — Auto-génère la documentation (api, data, architecture, modules, all)
/performance [PATH]   — Profile le code, identifie bottlenecks et optimisations
/monitor-setup [TYPE] — Configure health checks, alerting, uptime (health, alerts, uptime, all)
/tdd DESC             — Implémentation Red-Green-Refactor stricte (Iron Law: pas de code sans test failing observé)
/daily [MODE]         — Pipeline autonome quotidien scan→curation→post→issue→PR (MODE: vide=autonome, --dry-run, --status-only). Garde-fous: 1 scan/jour, quality-gate sur dépôt d'issue, détection strict-norm, kill switch `.daily-paused`, interrupted-run guard (`scanner/run_orphan_check.py`), questions pour l'utilisateur dans `.daily-questions.md`
```

## Claude Subagents (`.claude/agents/`)
Use the Task tool with the matching `subagent_type` to delegate a focused job:
- `architect` — high-impact design decisions (output an ADR)
- `code-reviewer` — diff-level review
- `debugger` — failure reproduction and root-cause
- `dependency-manager` — dependency upgrades and audits
- `documentation-writer` — generate or refresh docs
- `integration-tester` — end-to-end / integration test design
- `orchestrator` — multi-phase Project-mode workflows
- `performance-profiler` — profiling and hot-path analysis
- `refactorer` — code-smell and refactor planning
- `release-manager` — release checklist execution
- `researcher` — codebase / external research
- `security-auditor` — security review (used by `/security-scan`)
- `smart-context` — keeps this file aligned with reality (used by `/audit-project`)
- `tester` — unit test design and execution

## Codex Skills (`.agents/skills/`)
Mirror of slash commands for the Codex runtime: kickoff, generate-prp, execute-prp, fix-issue, pipeline, tdd, review-code, refactor, retrospective, next, upgrade-status, status, audit-project, housekeeping, cleanup, security-scan, dependency-check, performance, document, monitor-setup, rollback, create-skill, daily, plus `ez-project-workflow` (operating rules). `AGENTS.md` lists which Claude commands intentionally have no Codex mirror (`/do`, `/idea-to-pr`, `/upgrade-to-project`).

## Pipelines (`.claude/pipelines/`)
- `feature.yml` — feature delivery
- `bugfix.yml` — defect triage and fix
- `security.yml` — full security audit pipeline
- `release.yml` — release checklist

## Common Commands
```bash
# Dev
.venv/Scripts/python.exe scanner/run_scan.py --repo "C:\path\to\repo"  # Run scanner foundation
.venv/Scripts/python.exe scanner/run_scan.py --repo "." --reports-dir reports  # Self-scan
python -m src.main                                   # Legacy entry point
.venv/Scripts/python.exe -m pytest tests/ -v                            # Run all tests
.venv/Scripts/python.exe -m pytest tests/ -v -k "test_name"             # Run specific test

# Lint & Format
.venv/Scripts/ruff.exe check scanner src/ tests/ fingerprint/          # Lint
.venv/Scripts/ruff.exe check scanner src/ tests/ fingerprint/ --fix    # Auto-fix lint issues
.venv/Scripts/python.exe -m black scanner src/ tests/ fingerprint/      # Format

# Web template fingerprinting (experimental)
.venv/Scripts/python.exe fingerprint/run_index.py --rebuild                                 # Rebuild local DB from seed list (real git clones)
.venv/Scripts/python.exe fingerprint/run_match.py --target https://example.com              # Probe a single live URL against the local DB

# Setup (nouveau projet)
python -m venv .venv && source .venv/bin/activate   # REQUIRED - never run off the global interpreter
pip install -e ".[dev]"                  # Install deps from pyproject.toml
pip install -e ".[scraping]"             # Optional Playwright extra
cp .env.example .env                     # Configure environment

# External scanners (install separately, must be on PATH)
semgrep --version
gitleaks version
trivy --version
.venv/Scripts/python.exe -m pip install pip-audit && pip-audit --version

# Optional AI review (disabled by default — see scanner/config.py)
$env:AI_PATCHLAB_AI_REVIEW_ENABLED = "true"
$env:AI_PATCHLAB_AI_REVIEW_PROVIDER = "local_command"
$env:AI_PATCHLAB_AI_REVIEW_COMMAND  = "C:\tools\ai-review-wrapper.cmd"

# Database
# Schema in docs/schema.sql (not yet created — `docs/` is empty)
```

## MCP Servers
- **memory** — Persistance Claude Code entre sessions
- **mysql** — Accès direct à la DB via `@bytebase/dbhub` (configurer `MYSQL_DSN` dans `.env`)
  - Utilise la variable `MYSQL_DSN` au format: `mysql://user:password@host:port/database`
  - cPanel: `mysql://cpaneluser_dbuser:password@sql.yourhost.com:3306/cpaneluser_dbname`
  - Requiert: IP whitelistée dans cPanel > Remote MySQL
  - Premier lancement: `npx @bytebase/dbhub@latest --help` pour pré-cacher le package

## Database Conventions
- MySQL tables in `snake_case`
- Always include `id` (AUTO_INCREMENT), `created_at`, `updated_at`
- Indexes on frequently queried columns
- Schema migrations: append new SQL to `docs/schema.sql` with date comment
- Use parameterized queries — NEVER string concatenation for SQL
- Connection pooling with aiomysql
- Migration format in `docs/schema.sql`:
  ```sql
  -- Migration: YYYY-MM-DD — Description
  ALTER TABLE ... ;
  ```

## Error Handling
- ALWAYS wrap external calls (API, scraping, DB) in try/except
- Log errors with full context using loguru
- Retry logic with exponential backoff for network calls (see `examples/api_client_pattern.py`)
- NEVER silently suppress errors
- Use custom exception classes for domain-specific errors
- Scanner runners catch `OSError` and `subprocess.TimeoutExpired`, write a safe empty raw JSON, and return a structured `*Result` instead of propagating
- Semgrep, Gitleaks, Trivy, and pip-audit default to 300 seconds per subprocess. A timeout returns code 124 and produces a scan error in coverage. Semgrep, Gitleaks, and Trivy run in a kill-on-close Job Object on Windows (pywin32) or a dedicated process group on POSIX.

## Testing
- pytest for all tests (`pytest-asyncio` mode is `auto`, see `pyproject.toml`)
- Fixtures in `tests/conftest.py` (DB mock, HTTP mock, Discord mock, test config, session event loop)
- Mock external calls (API, DB, subprocess) in unit tests
- Test critical calculation functions thoroughly
- Use `pytest-asyncio` for async tests
- Markers available: `@pytest.mark.slow`, `@pytest.mark.integration`
- Each scanner adapter has a dedicated test module under `tests/test_<scanner>.py`

## Privacy
- Keep personal email addresses and absolute home paths out of files and commit metadata. Check staged changes before committing, outgoing commits before pushing, and the full history before making a repository public.
- For private, local, or analysis-only requests, keep results in private chat and gitignored `reports/`. Do not create posts, issues, or pull requests. If permission to publish is unclear, ask the user first.
- Before creating a local override such as `CLAUDE.local.md`, verify that Git ignores it. Never stage or commit local overrides.

## Git Workflow
- Create a branch for each feature
- Descriptive commit messages in English
- Format: `type: description` (feat, fix, refactor, docs, test)
- Never commit directly to main
- Run tests before committing

## Roadmap Management
- Always check ROADMAP.md first
- Progression: `[ ]` Todo → `[-]` In Progress 🏗️ → `[x]` Done ✅
- Add timestamp (YYYY/MM/DD) when status changes
- Update ROADMAP.md after completing each task

## Architecture Decisions
- All architectural decisions are logged in `DECISIONS.md`
- Before making a structural decision, check DECISIONS.md for precedent
- Use the architect agent (`/architect` or Task tool) for complex decisions
- Format: ADR (Architecture Decision Record) — date, decision, context, consequences
- Current ADRs of record: ADR-001 scaffold, ADR-002 data stack, ADR-003 placeholder adapters, ADR-004 Gitleaks, ADR-005 Semgrep, ADR-006 recommendation enrichment, ADR-007 patch suggestions, ADR-008 Trivy, ADR-009 pip-audit, ADR-010 disabled-by-default AI review boundary, ADR-011 centralized scanner confidence rules, ADR-012 probabilistic web template fingerprinting boundary, ADR-013 meta findings exempt from severity filtering, ADR-014 field-derived confidence tiers, ADR-015 coverage is a report artifact, ADR-016 dismissals recorded as counted rule families, ADR-017 a closed vocabulary needs a closer

## Known Gotchas
- **Do not tag scan posts by keyword inference.** A classifier over post bodies was built and rejected 2026-09-18: validated against 9 posts of known ground truth it gave klavis **6** finding classes where the real finding was dependency CVEs, and got 3 of 9 project families wrong (OpenBiliClaw as "developer tooling", tracecat as "MCP server"). Post bodies discuss false positives and credited defences at length, so matching them tags a clean scan with the class it *dismissed*. On a site whose whole argument is that pattern-matching produces plausible-but-wrong results, publishing plausible-but-wrong tags is self-refuting. Grouping pages are generated from the **curated index table** instead — hand-maintained, verified data
- **Roughly half of scan targets land on a disclosure channel the pipeline cannot use.** Measured 2026-09-18: 14 disclosures went through an autonomous channel (GitHub private vulnerability reporting, or a public issue), 12 needed a human to send an email or a DM. **Every pipeline stoppage in the project's history came from the human-gated half** — a six-report backlog (25 days, 4 scans lost) and one undeliverable High (33 days, 3 scans lost). `/daily` guardrail 9 now makes channel viability a target-SELECTION criterion, tiered on queue depth, and guardrail 8 defines `unreachable` as the only way to close a report that no channel can carry. The tiering is deliberate: PVR-enabled repos skew mature and commercially backed, so a permanent preference would bias the series away from the small projects that most need review
- **A headless `/daily` that dies leaves no trace unless the run recorded itself first.** From 2026-09-25 to 2026-10-03 seven runs scanned a repo and then ended in curation on a model safety stop (the log ends `API Error: ... safeguards flagged this session ... Details: [cyber]`), before Phase 6 wrote any state. `last_run` stayed stale, the one-scan-per-day rule never fired, seven scans were lost and nothing was published; the pipeline was paused on 2026-10-04. The fix is a run record opened at target pick plus `scanner/run_orphan_check.py` in Phase 0. The safety stop itself is platform-side: this repo can detect it, not prevent it. The scheduled wrapper lives OUTSIDE the repo (`%USERPROFILE%\ai-patchlab-daily\run-daily.ps1`, Task Scheduler task `ai-patchlab-daily`, pinned to 13:00 UTC = 09:00 EDT / 08:00 EST) and writes **UTF-16** logs to `logs\daily_<date>_<time>.log` beside it (read them with `encoding='utf-16'`; `cat` shows spaced-out text). Until 2026-10-13 it always exited 0, so Task Scheduler showed success for dead runs; it now exits 1 when Claude fails and 3 whenever `.daily-paused` is present. Until 2026-11-08 a pause found at START still exited 0 with no alert, so the pipeline sat paused 12 days (2026-10-27..11-08) with nobody aware; the wrapper now raises a persistent Windows toast on every paused morning, on a run that pauses itself, and on any failed run (a run that dies before it records itself leaves no orphan, so the toast is its only report; see the verdict bullet below). Keep the wrapper ASCII-only: Windows PowerShell 5.1 misparses non-ASCII
- **A `/daily` run's questions reach the user only through `.daily-questions.md`.** A successful headless run's final message lands in a UTF-16 log nobody reads. On 2026-11-09 three decisions sat there unseen, and one of them, a "no answer in 99 days" nudge, was wrong: the maintainer had fixed the issue 19 days earlier. Phase 6 writes anything the user must decide to `.daily-questions.md` (repo root, gitignored, French), and the wrapper raises a desktop toast while the file exists. **When the user says « questions », read the file and put each question to them, using AskUserQuestion when the choices are clear. Act on the answers, record lasting decisions in `reports/.daily_state.json`, and delete each answered item; delete the file once it is empty**
- **Every `/daily` morning ends with exactly one toast whose first line is the verdict (2026-11-30).** `run-daily.ps1` computes one verdict from the run's facts: `Rien a faire` (a normal toast that does not stay on screen: scan published, or a Claude usage limit with its reset time) or `Action requise : ...` (`scenario='reminder'`: `.daily-paused`, claude.exe or the repo missing, `.daily-questions.md` present, or any failed run, meaning a non-zero exit that is not a usage limit). There is no repeat counter: one look at a transient failure is cheaper than a state machine. Before this, a good run showed nothing, so silence was ambiguous, and every toast said to open Claude in this repo, outside Orca where the owner works. The toast is built with XML DOM calls and falls back to a plain toast that keeps the verdict headline, so it is never lost (the test hook that forces that fallback is honoured only with `-DryRun`); question text goes only to the Orca message, never into the toast, and `.daily-questions.md` is counted right before the verdict so questions written during the run are not missed. A usage limit only counts when it appears in the last 20 lines of claude's output, so an earlier quoted "limit" cannot hide a real failure. An `Action requise` verdict is also sent once, with a single attempt and a 45 s cap, to the director bot with `orca orchestration send --to bot:Directeur-EzWeb --type status --from ai-patchlab-daily-runner` (a Scheduled Task has no Orca terminal, so `--from` is mandatory; the body is a file holding the verdict, the log path and the copied `.daily-questions.md`, pruned with the same 30-file retention as the logs). A failed send is logged, never fatal. The wrapper calls `claude.exe` directly and never falls back to the `claude.cmd` shim: on 2026-11-29 an npm auto-update replaced `claude.cmd` while the run was still going, `cmd.exe` ended the finished run with `The batch file cannot be found.` and `exit=1`, and the owner got a false "the run stopped" toast next to a real question. A missing `claude.exe` is reported as a broken install (`Action requise`), and any exit-code workaround was dropped because `runs_recent` carries no run id or start time that could prove a given run completed. Test any change with `test-daily.ps1 -Scenario <name>` beside the wrapper: it runs `run-daily.ps1` against fixtures with a stub for claude and `-DryRun`, so nothing is shown, sent or started for real; the Scheduled Task never loads it
- **A headless `/daily` must never end its turn with background work pending.** In `claude -p`, ending the turn ends the session, and background agents die with it. On 2026-11-18 a run ended its turn "waiting on the three parallel review slices". The slices died, the wrapper was killed (`0xC000013A`: no end line, no toast), and a verified High sat unfiled until a human finished the run. Phase 4 now runs review slices as foreground Agent calls (`run_in_background: false`), several in one message so they stay parallel
- **Keep file permissions as `Edit(/**)`, never `Read(*)` / `Write(*)`.** Current Claude Code warns about those two rules at every start, and the `/daily` log showed each warning as a red `NativeCommandError` block. `Edit(/**)` keeps writes inside the project prompt-free: path rules use `Edit` for every file-writing tool, and in project settings a leading `/` is the project root. Reads inside the working directories need no rule. Do not widen to bare `Read` or `Write`, which allow every path. On 2026-11-18 a correct rewrite to `Edit(/**)` was reverted by mistake, and the warnings were back the next morning (fixed again in PR #177). The wrapper now also prints every stderr line as plain text
- **Dedup scan candidates by repository identity, not by slug.** Renamed repos slipped the slug check three times. The 2026-11-09 top pick, AgenticResourceRegistry, was Observal/Observal renamed, with a private advisory still in triage. `/daily` Phase 2 now compares current full names, resolving each post's `**Repository:**` link with `gh api repos/<owner>/<name> --jq .full_name`
- Semgrep is a **Python program on the shared user-site interpreter**, not a standalone binary like gitleaks/trivy. Anything that breaks that interpreter breaks Semgrep too — a pydantic downgrade on 2026-08-20 made `semgrep --version` raise ImportError and every scan would have silently lost 52% of its coverage. The project `.venv` does NOT protect it. Check `semgrep --version` before trusting a scan; repair with `python -m pip install --user --upgrade "pydantic>=2.11" "httpx>=0.27"`
- ALWAYS run through `.venv` (`.venv/Scripts/python.exe` on Windows). The project ran for three months off the shared user-site and on 2026-08-20 an unrelated `pip install` downgraded pydantic to 1.x and httpx to 0.21: `scanner`, `fingerprint` and every test stopped importing, while the scan pipeline had passed hours earlier. A global interpreter is a shared mutable dependency
- Meta findings (`Finding.is_meta=True`) survive `--min-severity` but are NOT yet exempt from `--ignore-file` suppression - a path pattern can still hide a coverage warning. Any new finding built with `confidence_for_meta_finding(...)` must also set `is_meta=True`; the two always travel together
- Semgrep coverage comes from the `errors` array, never `paths.skipped`. Across the scan series `skipped` has been empty on every run where rules timed out - including a run where both subprocess-injection rules timed out on the 20k-line file that was the whole API surface. `scan_semgrep` emits `semgrep-partial-coverage` naming each `rule -> file` pair that did not run
- `ai-patchlab` and `2026-05-12` are template placeholders replaced by ez-new-project.ps1 — do not remove from template source files
- aiomysql: toujours fermer le pool avec `await db.disconnect()` dans le finally
- Playwright: `wait_until="networkidle"` peut timeout sur les SPA — utiliser `"domcontentloaded"` si nécessaire
- Discord webhooks: rate limit de 30 messages/minute par webhook
- pydantic-settings: les variables .env sont case-insensitive par défaut
- MCP MySQL (dbhub): si le password contient `@`, `:`, `/` ou `%`, il faut l'URL-encoder dans le DSN
- cPanel MySQL: les noms de DB et users sont préfixés (ex: `cpaneluser_dbname`) — ne pas oublier le préfixe
- AI review must remain disabled by default and local-first. Never add a default remote provider, default endpoint, default model, or default token variable. Any future remote/paid provider requires explicit configuration and a new ADR.
- Scanner subprocess invocations MUST use `shell=False` and an explicit argv list — `shell=True` is the exact anti-pattern the patch engine warns about (see `scanner/remediation/patch_suggestions.py:SUBPROCESS_SHELL_SUGGESTION`)
- Semgrep on Windows: when not on `PATH`, the runner falls back to `Path.home() / AppData/Roaming/Python/Python313/Scripts/semgrep.exe` (see `scanner/tools/semgrep_runner.py:PIP_USER_SEMGREP_PATH`). The Python minor version is hardcoded — if the user installs under a different Python version, the runner will silently skip Semgrep until the constant is updated
- Semgrep UTF-8 output (Windows, 2026-06-11 fix): Semgrep writes its `--output` JSON via Python's default text codec, which on Windows is the locale codepage (cp1252). A repo with non-Latin-1 source content (Chinese/Japanese/Korean comments, emoji) crashes Semgrep mid-write with `UnicodeEncodeError`, leaving a **0-byte report** and exit code 2. `_build_semgrep_env` now forces `PYTHONUTF8=1` + `PYTHONIOENCODING=utf-8` in the child env to prevent this. As defense-in-depth, `scan_semgrep` treats an empty/0-byte report as a `semgrep-scan-error` finding (not silently zero findings). NOTE: the scan-error finding is `info` severity, so a run with `--min-severity medium` still filters it from the report — RESOLVED 2026-08-21: scanner-infrastructure findings now carry `is_meta=True` and are exempt from `--min-severity`
- All external scanners are optional — if a tool is missing, the adapter emits a normalized `info` finding (e.g. `semgrep-not-installed`, `gitleaks-not-installed`, `trivy-not-installed`, `pip-audit-not-installed`, `ai-review-disabled`) instead of failing
- pip-audit supports requirements files, `pyproject.toml` projects, or `pylock.*.toml` locked projects — the runner picks the first match in that order
- pip-audit never sees a target's editable or local-path requirement lines (2026-11-22). pip resolves `-e .`, `.[extra]`, `./pkg` and `file:` entries from its cwd and builds them: a scanned repository's `requirements.txt` was only `-e .[app]`, so pip-audit audited ai-patchlab's own venv while the coverage block said `ran`, and with the target as cwd it would have run the target's build backend. `scanner/tools/requirements_sanitizer.py` drops those lines, recovers the project's own dependencies (and requested extras) from a static `[project]` table in `pyproject.toml`, and otherwise emits the meta finding `dependency-scan-partial` (coverage `partial`). pip-audit also runs from an empty scratch cwd. Known gap, not fixed: a VCS requirement (`git+https://...`) is still handed to pip, which builds it, and a pip-audit run that fails with exit code 1 is indistinguishable from "vulnerabilities found" in the adapter
- AI review timeouts default to 120s (`AI_PATCHLAB_AI_REVIEW_TIMEOUT_SECONDS`); on timeout the runner writes `[]` to `reports/raw/ai-review.json` and emits a normalized error finding so the report still completes
- Fingerprint web probe respects `robots.txt`. Be careful when crafting tests: `urllib.robotparser` splits the live user-agent on `/` before matching, so a robots.txt block for `ai-patchlab-fingerprint/0.1` is matched as `ai-patchlab-fingerprint` (drop the version when authoring rules)
- Fingerprint matching is a SIGNAL, not an attribution. The Markdown report must keep the `DISCLAIMER` block and must never claim a match is "confirmed", "proven", "stolen", or "copied" — these words are blocked by a regression test in `tests/test_fingerprint_report.py`
- The fingerprint CLI accepts exactly one `--target` per invocation. No `--targets-file` flag exists by design — multi-target scanning would require a new ADR
- Fingerprinting must not add DOM-parser dependencies (`beautifulsoup4`, `lxml`) or browser stacks (`playwright`, `selenium`). v0.1 stays on `re` + `hashlib` + `httpx` only

## IMPORTANT RULES
- Keep things SIMPLE — MVP first, iterate later
- Read examples in examples/ before implementing anything new
- Validate each step before moving to the next (Plan → Implement → Validate)
- Do NOT over-engineer — no premature abstractions
- When in doubt, ask before assuming
- Proactively suggest improvements when you spot issues
- ULTRATHINK before making architectural decisions
- Log architectural decisions in DECISIONS.md

## Self-Healing Layer (AI-layer evolution)
When something is painful in an implementation, fix the underlying AI layer — not just the code. The "AI layer" is everything that shapes how the coding agent behaves: `CLAUDE.md`, `AGENTS.md`, `examples/`, `.claude/commands/`, `.claude/agents/`, `.claude/pipelines/`, `.agents/skills/`, PRP templates.

**Rule:** never review the implementer's work in the same context window that produced it. The writer is biased about its own output ("kid grading own homework"). Always run reviews and retrospectives in a fresh conversation.

**Workflow:**
1. `/execute-prp <prp>` → implements + housekeeps + outputs handoff message (does NOT self-review)
2. **New conversation** → `/retrospective last` → identifies AI-layer drift and proposes concrete file edits
3. User approves the proposed edits → applied to CLAUDE.md / examples / skills / agents

**When to skip:** trivial implementations, doc-only changes, or PRPs that went perfectly clean. The retrospective should produce zero items in those cases.

## AUTOMATIC HOUSEKEEPING (do this without being asked)
- After completing any feature or fix, ALWAYS update ROADMAP.md (mark items done with date)
- After any structural change (new files, new folders, new dependencies), update the relevant sections of THIS file (CLAUDE.md)
- If `AGENTS.md` exists, update the matching sections there too so Codex and Claude stay aligned
- After completing a PRP, move it to `PRPs/done/` with date prefix
- After creating temporary/scratch files for debugging, DELETE them when done
- If CLAUDE.md.proposed exists and changes have been applied, DELETE it
- If AGENTS.md.proposed exists and changes have been applied, DELETE it
- When committing, include doc updates in the same commit or a separate "docs:" commit immediately after
- NEVER leave documentation out of sync with code
