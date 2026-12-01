---
layout: default
title: "TNT-Likely/PanWatch: security scan"
description: "Security scan of TNT-Likely/PanWatch: 77 tool findings at medium+, all dismissed, plus 1 real finding from hand review, reproduced locally and reported privately to the maintainer, detail withheld. Local-first curated review: Semgrep, Gitleaks, Trivy, pip-audit."
date: 2026-12-01
---

# TNT-Likely/PanWatch — security scan

**Repository:** [TNT-Likely/PanWatch](https://github.com/TNT-Likely/PanWatch)
**Commit scanned:** `9d82d5d` (`main`)
**Scan date:** 2026-12-01
**Disclosure status:** one finding, rated Critical in the report (severity is the maintainer's call), is
being reported privately to the maintainer, at the address in the repository's `SECURITY.md`. The policy
rules out public issues, and GitHub private vulnerability reporting is off. This page does not describe
the finding, or the part of the project it is in, until a fix ships.

## Summary

| Severity | Count |
| --- | ---: |
| Critical | 0 |
| High | 24 |
| Medium | 53 |
| Low | 0 |
| Info | 3 |

**Total findings:** 77 at `--min-severity medium`, plus 3 info rows that are coverage meta findings.
All 77 were dismissed after curation. One real finding came from reading the code. No tool finding points
at it.

PanWatch (2.6k★, MIT) is a self-hosted AI stock monitor for the A-share, Hong Kong and US markets. It
watches a portfolio and a watchlist, raises price alerts, writes AI research reports through a
TradingAgents integration, runs a paper-trading simulator, and sends alerts to Telegram, WeCom, DingTalk,
Feishu, Discord, Bark and other channels. It ships as a Docker image with a FastAPI backend and a React
frontend. It also has a companion mobile API and a read-only MCP endpoint for AI assistants. `src/` and
`packages/` hold 324 Python files (about 70,000 lines), with 115 TypeScript files in the frontend. In the
two months before the scan, 70 pull requests were merged from five people.

**Scope of this write-up.** Every tool finding was checked at its call site or by family. The hand review
ran as three parallel slices, and all three completed:

- authentication and route protection;
- outbound requests and secret handling;
- the agent and tool layer, code execution and the file system.

The reported item was reproduced locally. The relevant code was copied verbatim into a scratch application,
served on 127.0.0.1 and probed with raw requests, with controls that came back negative where they should.
The suggested fix was then run against the same probes. The full application and its Docker image were not
started. Read the result as "the tools' 77 findings are accounted for, plus one finding from hand review",
not as a full audit.

## Scan coverage

| Tool | Status | Detail |
| --- | --- | --- |
| `semgrep` | `partial` | Semgrep did not cover every file it was pointed at |
| `gitleaks` | `ran` | Ran without reporting a coverage problem. |
| `trivy` | `ran` | Ran without reporting a coverage problem. |
| `dependency-scan` | `partial` | Local or editable requirements were not covered by the dependency scan |
| `ai-security-review` | `not_run` | AI security review is disabled |

**Coverage complete:** no. Here is what that means.

- **Semgrep reported 11 errors, none on application code.** There were no rule timeouts. All 11 are partial
  parses: GitHub workflow YAML (8), a CI policy script, the Dockerfile and one agent-skill YAML file. Every
  Python file in `src/` and `packages/` was scanned.
- **Five in-repo packages were not audited for dependencies.** `requirements-runtime.txt` installs
  `packages/marketdata` and four `pan-agent-*` / `pan-investment-research` packages as editable installs.
  pip-audit is not handed editable lines (that would run the target's build backend), and the root
  `pyproject.toml` has no static dependency table to recover them from. The other 134 resolved packages
  came back with no advisories. Trivy read `frontend/pnpm-lock.yaml`. No lockfile covers the Python side.

## Top findings

### 1. One finding, reported privately

- **Tool:** manual review. No rule in the four tools covers it.
- **Confidence:** high. It was reproduced on a verbatim local copy of the shipped code, with controls. The
  suggested fix was checked against the same requests.
- **Status:** drafted on 2026-12-01 for the address in the repository's `SECURITY.md`, together with a
  few smaller items found in the same review.
- **Detail:** withheld, including the part of the project it is in, until a fix ships. This page will be
  updated then.

## Why the rest were dismissed

| Reason | Findings |
| --- | ---: |
| `by-design` | 32 |
| `not-reachable` | 23 |
| `sql-identifier-fp` | 14 |
| `dependency-currency` | 5 |
| `domain-noun-collision` | 2 |
| `mitigated-in-app` | 1 |
| `confirmed-real` (manual review) | 1 |

**Action tags (28).** Third-party GitHub Actions pinned by tag rather than commit SHA. This is a
supply-chain hardening point, and the most common single row in the series.

**SQL identifiers (14).** SQLAlchemy `text()` statements in the persistence layer and the migrations,
assembled from hard-coded table and column names, plus a `PRAGMA busy_timeout` that interpolates a
constant. No request value reaches any of them. This is the most frequent false positive in the series.

**Dependencies (18 rows).** Thirteen are Vite and PostCSS build-time packages (picomatch, postcss, nanoid,
source-map-js), which do not ship in the static bundle. Five are React Router advisories for open
redirects through navigation targets. The router is in the runtime bundle, so a lockfile bump is worth
doing, but the app's routes do not take attacker-supplied navigation targets.

**The rest.**
- A Gitleaks "generic API key" that is `token = uuid4().hex`, a lease token for alert delivery.
- A credential-logging rule on a line that flushes an LLM's answer *tokens* and logs a task id.
- Three dynamic imports over constant `tradingagents.*` module lists, and a smoke-test script that
  polls the local container.
- SHA-1 used as a vendor's request signature and as a notification dedupe key, neither a security hash.
- A release workflow whose interpolated inputs come only from maintainers and tag pushes.
- Wildcard CORS with credentials. A cross-site page cannot ride a session, because the API
  authenticates with a bearer token held by the frontend, not a cookie.
- Two hardening notes kept for the private report: the container runs as root, and a charting library
  is loaded from a public CDN with no version pin and no integrity hash.

## Patterns observed

**Write tools that wait for the human.** The AI assistant can create, update and delete price alerts,
and nothing more destructive. All three tools are marked as writes that need confirmation. The runtime
stores the exact arguments with the pending approval and runs those stored arguments on resume, so the
model cannot swap them after the user clicks approve. Destructive tools are denied outright. There is no
shell, code-execution, file-write or arbitrary-URL tool. Paper trading is a simulator, off by default,
and there is no real broker integration.

**A second credential system built carefully.** The mobile API does not reuse the web login token. It
issues its own random 256-bit device tokens, stores them hashed and compares them in constant time.
Access tokens last 15 minutes and refresh tokens rotate, with a replay window. Pairing a phone uses a
challenge and a claim key.

**Fixed destinations.** Every notification channel posts to its vendor's own host. Only Bark's server
address and the outbound proxy are free-form, and only the owner sets them. The "test this channel" and
"test this model" endpoints use stored configuration and take no URL from the request. Market-data
vendors use constant hosts, with symbols only in paths and query strings.

**No raw HTML in the frontend.** There is no `dangerouslySetInnerHTML`, `innerHTML` or raw-HTML Markdown
plugin anywhere in `frontend/src`. Two components that render third-party links check the scheme first.

**Hand review against tool output.** The tools produced 77 findings: 28 action tags, 18 dependency rows
and 14 SQL identifiers among them, and none was real. No tool finding falls inside the real one. It
came from reading how the project's parts fit together, which no per-file rule does.

## Notes on the tool

- **Editable in-repo packages.** This is the first target in the series that installs its own
  sub-packages as editable requirements, and the coverage block named all five lines. The dependency
  scan could recover their dependencies from each sub-package's own `pyproject.toml`, the same way it
  already recovers a root project's.

## Disclosure timeline

- 2026-12-01 — scan run, hand review, and local reproduction with controls
- 2026-12-01 — private report drafted for the address in `SECURITY.md` (GitHub private vulnerability
  reporting is off, and the policy rules out public issues)
- 2026-12-01 — public post (this page), detail withheld
