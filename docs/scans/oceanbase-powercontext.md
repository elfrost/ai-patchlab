---
layout: default
title: "oceanbase/powercontext: security scan"
description: "Security scan of oceanbase/powercontext: 1,273 findings at medium+, 1 real finding from hand review, reproduced on the published release and reported privately to the vendor's security team, detail withheld. Local-first curated review: Semgrep, Gitleaks, Trivy, pip-audit."
date: 2026-11-30
---

# oceanbase/powercontext — security scan

**Repository:** [oceanbase/powercontext](https://github.com/oceanbase/powercontext)
**Commit scanned:** `246f70b` (`main`)
**Scan date:** 2026-11-30
**Disclosure status:** one finding is being reported privately to OceanBase's security team, at the
address named in the organisation's `SECURITY.md`. GitHub private vulnerability reporting is
switched off on the repository, and a public issue would disclose the finding. This page does not
describe it, or the part of the project it is in, until a fix ships.

## Summary

| Severity | Count |
| --- | ---: |
| Critical | 12 |
| High | 1023 |
| Medium | 238 |
| Low | 0 |
| Info | 3 |

**Total findings:** 1,273 at `--min-severity medium`, plus 3 info rows that are coverage meta
findings. One is real after curation, and it was found by reading the code. No tool finding
points at it. The other 1,273 were dismissed.

PowerContext (1.9k★, Apache-2.0) is OceanBase's open-source context service for AI agents. It
turns conversations, documents and work records into memory that agents can search and recall.
It supports handoffs between sessions and agents, Scopes that isolate teams, projects or users,
and "Dream", which proposes memory and prompt revisions for human review. It runs as a server
over HTTP and MCP. It integrates with Codex, Claude Code and other agent hosts, and adds a
dashboard, a preview desktop app and a Rust gateway. The `src/` tree holds 644 Python files
(222,000 lines, 28,000 of them generated API models). Pull requests were merged from 13 people
in the two months before the scan.

**Scope of this write-up.** Every tool finding was checked at its call site or by family. The hand
review ran as three parallel slices, and all three completed:

- authorization and Scope isolation in multi-user mode;
- content that crosses a trust boundary: plugins, document ingestion, archive handling and
  dashboard rendering;
- the HTTP surface as a whole.

The reported item was reproduced against the published 1.6.0 release from PyPI, run locally in a
scratch data directory, with a differential and two controls. One browser-side step was not run
in a browser, and the report says so. Read the result as "the tools' 1,273 findings are accounted
for, plus one finding from hand review", not as a full audit.

## Scan coverage

| Tool | Status | Detail |
| --- | --- | --- |
| `semgrep` | `partial` | Semgrep did not cover every file it was pointed at |
| `gitleaks` | `ran` | Ran without reporting a coverage problem. |
| `trivy` | `ran` | Ran without reporting a coverage problem. |
| `dependency-scan` | `partial` | A shipped lockfile was not covered by the dependency scan |
| `ai-security-review` | `not_run` | AI security review is disabled |

**Coverage complete:** no. Here is what that means.

- **Semgrep reported 110 errors:**
  - **Rule timeouts (6).** Five are on generated API models and storage table definitions, plus
    one on an agent-host plugin. Only the named rules timed out (insecure HTTP transport, tainted
    HTML response, hardcoded token, NaN injection). The other rules ran on those files.
  - **Parse and matching problems (103).**
    - 56 are on GitHub workflow YAML.
    - 33 are on Jinja dashboard templates, which Semgrep reads as plain HTML.
    - 14 are on Helm templates, shell scripts, evaluation code and other files.
  - **One mislabelled error on a core file.** Semgrep reported a "syntax error" on the 2,884-line
    bundle import and export module. The message underneath is a Windows `Permission denied` on
    one of semgrep-core's own temporary files. The file parses fine. The hand review read its
    archive handling instead. See "Notes on the tool".
- **Python dependencies.** pip-audit resolved the declared version floors in `pyproject.toml`. The
  repository also ships `uv.lock`, which pip-audit does not read. Trivy read it, and the
  dependency rows below come from that lockfile.

## Top findings

### 1. One finding, reported privately

- **Tool:** manual review. No rule in the four tools covers it.
- **Confidence:** high. It was reproduced on the published release, with controls that came back
  negative where they should. One browser-side step was not run in a browser.
- **Status:** drafted on 2026-11-30 for the security address in OceanBase's organisation
  `SECURITY.md`.
- **Detail:** withheld, including the part of the project it is in, until a fix ships. This page
  will be updated then.

## Why the rest were dismissed

| Reason | Findings |
| --- | ---: |
| `test-or-fixture-path` | 840 |
| `not-reachable` | 133 |
| `dependency-currency` | 120 |
| `sql-identifier-fp` | 78 |
| `domain-noun-collision` | 56 |
| `by-design` | 32 |
| `mitigated-in-app` | 9 |
| `credited-defense` | 5 |
| `confirmed-real` (manual review) | 1 |

**Recorded transcripts (797 of the 853 Gitleaks hits).** 770 are in recorded end-to-end agent
transcripts under `e2e/integration-guidance/results`, which are full of the agents' own talk
about tokens and keys. The rest are test fixtures and an evaluation dataset. Another 56 are SHA-256 digests
in a validation document, idempotency keys in the docs, and a minified UI bundle.

**SQL identifiers (78).** Four Semgrep rules fire on SQLAlchemy `text()` statements assembled
from fixed fragments and table names. Every value goes through a named bind parameter. This is the
most frequent false positive in the series.

**A Mustache rule on Rust (67).** An HTML-escaping rule fired 67 times on one Mustache template.
That template generates Rust code for the desktop app's API client; it produces no HTML.

**Dependencies (120 rows).**
- The server lockfile pins Pillow 12.3.0 (43 advisories). Pillow decodes images only in the opt-in
  knowledge-base plugin, so the advisories matter only where that plugin is loaded. The private
  report includes a one-line narrowing for that call.
- authlib (8) is used only as an outbound OAuth2 client, so the JWS verification paths in its
  advisories are never called.
- The agent-host plugin lockfiles (58) pin older MCP SDK, hono, undici and fast-uri releases.
- The frontend and docs-site lockfiles (23) are build toolchain only.

**The rest.**
- Dashboard forms flagged for a missing Django CSRF token. The dashboard is Jinja, not Django, and
  its session cookie is `SameSite=Strict`.
- Maintainer screenshot scripts that drive Playwright.
- Python 3.6 and 3.7 compatibility rules on a project that requires 3.11.
- Tag-pinned actions, and a release workflow whose only inputs come from maintainers.

## Patterns observed

**Authorization that agrees with itself.** Multi-user mode has four layers:
- an access rule declared on every route;
- checks inside handlers;
- checks in the domain services;
- hooks inside the review flow.

The slice that traced around 150 operations found no Scope bypass. Repository lookups filter on
the Scope. MCP tools go through the same routes as their HTTP twins. Token comparison is
constant-time. Revoking a binding authorizes against the stored binding, not one the caller names.
A few low-severity items from the review went into the private report for triage.

**Paths walked one component at a time.** The knowledge-base import and the code-repository reader
open every path component with `O_NOFOLLOW`, accept only regular files, and check that the file
did not change during the read. Git runs with system and global config ignored, hooks pointed at
the null device and fsmonitor off, and only fixed subcommands.

**Rendering that refuses HTML.** The dashboard's Markdown renderer runs with raw HTML off and a
link-scheme allowlist (`http`, `https`, `mailto`). Plugin pages are served with a CSP `sandbox`,
so they keep an opaque origin even when opened directly. Their scripts can load only from the
plugin's own directory.

**Archives read by name.** The bundle importer opens a fixed manifest and records member and
validates the container, rather than extracting. The two `tarfile` calls the tools flagged pass
`filter="data"`.

**Hand review against tool output.** The reported item has no matching rule, and no tool hit falls
inside it. The tools produced 1,273 findings: 840 in tests, fixtures and recordings, 120 for
dependency currency, and 78 for one SQL idiom. The real one came from asking how the project's
parts fit together, which no per-file rule does.

## Notes on the tool

- **A temporary-file error reported as a syntax error.** Semgrep reported a 2,884-line first-party
  module as "Other syntax error". The real cause, a Windows `Permission denied` on a semgrep-core
  temporary file, is visible only in the raw JSON. That error is about the scanner's environment,
  not the target. The coverage manifest should tell the two apart and name the file, as it should
  have for the unparsed route handler in the previous scan.
- **pip-audit and `uv.lock`.** This is the second `uv.lock` project in a week where the coverage
  row correctly says `partial`. Teaching the dependency scan to read `uv.lock` would remove a
  standing gap. Trivy already reads it.

## Disclosure timeline

- 2026-11-30 — scan run, hand review, and local reproduction on release 1.6.0
- 2026-11-30 — private report drafted for OceanBase's security address (GitHub private
  vulnerability reporting is off)
- 2026-11-30 — public post (this page), detail withheld
