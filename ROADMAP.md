# ROADMAP - ai-patchlab

## Conventions
- `[ ]` = Todo
- `[-]` = In Progress (YYYY/MM/DD)
- `[x]` = Completed (YYYY/MM/DD)

---

## Phase 0 - Bootstrap
- [x] Project scaffolded from EzProject v4 template - Project mode (2026-05-12)
- [x] Stack finalized as `data` (2026-05-12)
- [x] Virtual environment + dependencies installed (2026/08/21) - `.venv` created after a shared user-site downgrade of pydantic/httpx broke every import
- [ ] `.env` configured
- [x] `/kickoff` interview completed (2026-05-12)
- [x] `INITIAL.md` populated with MVP v0.1 scanner foundation spec (2026-05-12)

## Phase 1 - Scanner Foundation
- [x] CLI accepts a local repository path (2026-05-12)
- [x] `reports/` is created automatically when missing (2026-05-12)
- [x] JSON and Markdown reports are generated (2026-05-12)
- [x] Normalized finding schema implemented (2026-05-12)
- [x] Placeholder scanner modules added for Semgrep, Gitleaks, Trivy, dependency scan, and AI review (2026-05-12)

## Phase 2 - Real Scanner Integrations
- [x] Add Semgrep execution and result parsing (2026-05-12)
- [x] Add Gitleaks execution and result parsing (2026-05-12)
- [x] Add Trivy execution and result parsing (2026-05-12)
- [x] Add dependency scan execution and result parsing (2026-05-13)

## Phase 3 - Remediation Planning
- [x] Generate actionable remediation recommendations from findings (2026-05-12)
- [x] Add confidence rules for scanner outputs (2026-05-14)
- [x] Add patch-plan Markdown section (2026-05-12)
- [x] Keep AI review local or explicitly user-configured (2026/05/13)

## Phase 3.5 - Public scans & reputation
- [x] Set up GitHub Pages scan log under `docs/` (2026/05/14, restructured into a hub + archive 2026/08/21)
- [x] Add `--from-git-url` to scan a public repo with one command (2026-05-14)
- [x] Add `--min-severity` filter to keep public reports focused (2026-05-14)
- [x] Add a "Top findings" summary block at the top of `security_report.md` (2026-05-14)
- [x] Rebase finding paths to repo-relative posix when scanning so reports survive temp-dir cleanup (2026-05-14)
- [ ] Show the public URL (not the temp clone path) in the report's `Repository:` header when scanning from `--from-git-url`
- [x] First public scan published (2026/05/14) - 83 scans published as of 2026/08/20, 16 confirmed fixes

## Phase 4 - Template Fingerprinting
- [x] Curated seed list committed (`fingerprint/seeds/repos.json`) (2026-05-14)
- [x] Indexer (`fingerprint/run_index.py`) clones seeds via `scanner.git_source.cloned_repo` and writes `fingerprint/db/<slug>.json` (2026-05-14)
- [x] Single-target match CLI (`fingerprint/run_match.py --target <url>`) (2026-05-14)
- [x] Web probe honours `robots.txt`, scheme allowlist, bytes/asset caps (2026-05-14)
- [x] JSON + Markdown match report with mandatory disclaimer (2026-05-14)
- [x] ADR-012 logged (2026-05-14)

## Phase 4.8 - Site navigability
- [x] Prev/next navigation on all 105 scan posts (2026/09/18) - was 1 post in 105 linking to another
- [x] `docs/fixed.md` (24) and `docs/clean.md` (40), generated from the curated index table (2026/09/18)
- [x] Keyword classification of posts evaluated and REJECTED - 3/9 families wrong, klavis over-tagged 6x (2026/09/18)
- [ ] Topical grouping done properly, by reading each post rather than matching it

## Phase 4.7 - Disclosure throughput (the pipeline's measured bottleneck)
- [x] Recover the stranded 2026-11-15 status sweep (2026/11/16) - publish docetl's verified 30th fix and openllmetry's expired outcome; close the interrupted mcp-proxy run and exclude that target from automatic selection after user review
- [x] Channel viability is a target-selection criterion, tiered on manual-queue depth (2026/09/18)
- [x] `unreachable` disposition with four written evidence criteria, closing the deadlock class (2026/09/18)
- [x] Outcome column on the public index documented, and every value in use covered by the legend (2026/09/18)
- [x] A `/daily` run records itself before it can fail (2026/10/13) - run record opened at target pick, `scanner/run_orphan_check.py` in Phase 0 pauses the pipeline on a run that died unfinished. Replayed on the real 2026-09-25..10-03 incident (7 scans lost, nothing published) it stops the pipeline the morning after the first lost scan
- [x] The scheduled wrapper reports failure to Task Scheduler (2026/10/13) - `run-daily.ps1` (outside the repo, in `%USERPROFILE%\ai-patchlab-daily\`) exits 1 when Claude fails and 3 when the run ended with `.daily-paused` present; it used to always exit 0
- [x] Make a halted or paused `/daily` visible without opening a log (2026/11/08) - `run-daily.ps1` raises a persistent Windows toast on every paused morning, on a run that pauses itself and on any failed run, and a pause found at start now exits 3 instead of 0. The 2026-10-04 diagnosis had sat unread for nine days, then the 2026-10-27 pause sat unseen for twelve (2026-10-28..11-08, 12 scan days lost), because a headless run's final message goes only to a UTF-16 log file
- [x] Let the user see and answer a `/daily` run's questions (2026/11/09) - Phase 6 writes them to `.daily-questions.md` (gitignored), the wrapper raises a desktop toast while the file exists, and the user answers in a session by saying « questions ». On 2026-11-09 a successful run's three decisions had sat in the log unseen
- [x] Dedup scan candidates by repository identity, not only by slug (2026/11/09) - renamed repos slipped the slug check three times; that day's top pick was Observal/Observal under its new name
- [x] Headless runs never end their turn with background work pending (2026/11/18) - `/daily` Phase 4 runs review slices as foreground Agent calls. On 2026-11-18 a run ended its turn waiting on three background slices, the session closed with them and the wrapper was killed, leaving a verified High unfiled
- [x] No more red startup warnings in the `/daily` log (2026/11/19) - `Read(*)` / `Write(*)` replaced with project-scoped `Edit(/**)` in both settings files (PR #177; Claude starts with an empty stderr), and the wrapper prints any stderr line as plain text instead of a `NativeCommandError` block
- [x] Prepare the Windows launcher patch to route `Action requise` to PatchLab-Securite (2026/12/03) - [staging and fixture checks](ops/README.md). Deployment of the installed launcher is separate.
- [x] Keep editable and local requirement lines away from pip-audit (2026/11/22) - a scanned repository's `requirements.txt` was only `-e .[app]`, so pip-audit audited the scanner's own venv and coverage still said `ran`. `scanner/tools/requirements_sanitizer.py` drops those lines, falls back to the static `pyproject.toml` dependencies, and otherwise emits `dependency-scan-partial` (coverage `partial`); pip-audit now runs from an empty scratch cwd
- [ ] Track the autonomous/human-gated split per month, to see whether the tiering actually moves it
- [ ] Re-key sweep: assert at startup that no `withheld_finding_*` entry lacks a delivery record (the claude-tap mis-key evaded guardrail 6 for ~20 runs)

## Phase 4.6 - Field-driven curation (from the public scan series)
- [x] Meta findings exempt from `--min-severity` (2026/08/21)
- [x] Semgrep partial-coverage finding built from the `errors` array, not `paths.skipped` (2026/08/21)
- [x] Unaudited-lockfile coverage warning when a repo ships both a lockfile and open version floors (2026/08/21)
- [x] SQL-identifier rule cluster + mutable-action-tag downgraded to low confidence (2026/08/21) - 49% of historical Semgrep output
- [x] Gitleaks confidence keyed on rule id and placeholder shape (2026/08/21) - 93% of historical hits leave the `high` tier
- [ ] Rule applicability check: suppress a framework-specific rule when the framework is not a declared dependency (`sqlalchemy-execute-raw-query` fired 157 times on a project with no SQLAlchemy; `django-no-csrf-token` went 45 for 45 false on FastAPI templates in fossasia/voxbento, 2026-09-28)
- [ ] Gitleaks: fingerprint hits by secret hash and report one finding with N locations (fossasia/voxbento: one CI-only key quoted across `docs/plans/` surfaced as 49 high-severity findings)
- [ ] Custom Semgrep rule: a headless `claude` run with `--dangerously-skip-permissions` and no `--tools` (eugeniughelbur/obsidian-second-brain, 2026-10-24: a hook restricted its agent with `--allowedTools`, which removes nothing under the bypass flag; no shipped rule in any of the four tools could express it)
- [ ] Semgrep partial-coverage advice keyed on error type: recommend a higher `--timeout` only when rules timed out; parse errors never succeed on retry (flagged 2026-09-13, again 2026-09-28 with 0 timeouts in 40 errors)
- [ ] Tell Semgrep's tool-side failures apart from real parse errors in the coverage report: on heymrun/heym (2026-11-18) a `Permission denied` on Semgrep's own Windows temp file came back typed as a syntax error, and the 3,178-line ORM models module got no rules at all
- [ ] Trivy misconfigurations: keep the `Target` path in `Finding.file`. `_is_path_like_resource` (`scanner/scanners/trivy.py`) takes any value with a suffix for a file name, so a Terraform address such as `aws_eks_cluster.main` became the finding's file; on patrickchugh/terravision (2026-11-19) 356 of 384 findings sat under `tests/fixtures/` and no path rule (`--ignore-samples`, the `tests/` candidate-FP flag) could see it
- [ ] Stop Trivy's Terraform scan from fetching and reporting remote modules: on patrickchugh/terravision (2026-11-19) 21 findings came from third-party modules the test fixtures reference by Git URL or registry name, which a local-first scan should not download
- [ ] Report lockfile and open-floor dependency sets as separate rows naming the install path, rather than one merged verdict
- [ ] Timeouts on the semgrep, trivy and gitleaks runners (pip-audit done; the others share the same hang risk)
- [ ] Exempt meta findings from `--ignore-file` suppression as well as `--min-severity`
- [x] Coverage manifest: `reports/coverage.json` + a `## Scan Coverage` block rendered before the findings, so "never ran" cannot render as "found nothing" (2026/09/18) - ADR-015; published posts carry it via `docs/templates/scan-post.md`
- [x] Enforce the dismissal schema where rows are actually written, and commit the corpus (2026/09/22) - ADR-017; `run_verdict_check.py --check` gates `/daily` Phase 4, `corpus/verdicts/` is versioned
- [x] Retain dismissal records with a machine-readable reason instead of deleting suppressed findings (2026/09/21) - ADR-016; `reports/<slug>/verdicts.json`, scanner rows deterministic, curation rows appended by `/daily` Phase 4 from a closed reason vocabulary

## Phase 4.5 - Polish & Stabilize
- [ ] Add integration tests with sample vulnerable repositories
- [x] Add clear scanner failure handling and partial-report behavior (2026/08/21) - `Finding.is_meta` exempts scanner-infrastructure findings from `--min-severity`, Semgrep reports partial coverage from its `errors` array, pip-audit has a 300s timeout
- [ ] Add release checklist

## Phase 5 - Scaling & CI/CD
- [x] CI/CD pipeline - GitHub Actions for lint and tests (2026/08/21) - ruff + black + pytest on Python 3.11 and 3.13
- [ ] Performance profiling - Identify slow scanner steps
- [ ] Optional cache strategy for repeated scans

## Phase 6 - Monitoring & Observability
- [ ] Structured scan logs
- [ ] Optional alerting for scheduled scans
- [ ] Metrics for scan duration and finding counts

## Backlog
- [ ] Patch-ready output generation
- [ ] SARIF export
- [ ] Repository baseline comparison
- [ ] Web UI, after CLI workflow is stable

---

## Completed
<!-- Items completed are moved here with their date -->
- [x] AI-Trader fork scan validated end-to-end with Semgrep/Gitleaks environment fixes and actionable recommendations for observed findings (2026-05-12)
