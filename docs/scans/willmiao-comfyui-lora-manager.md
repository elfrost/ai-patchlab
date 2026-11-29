---
layout: default
title: "willmiao/ComfyUI-Lora-Manager: security scan"
description: "Security scan of willmiao/ComfyUI-Lora-Manager: 101 findings at medium+, 6 real (1 High proposed, 5 Medium) found by hand review and reported privately to the maintainer, detail withheld. Local-first curated review: Semgrep, Gitleaks, Trivy, pip-audit."
date: 2026-11-29
---

# willmiao/ComfyUI-Lora-Manager — security scan

**Repository:** [willmiao/ComfyUI-Lora-Manager](https://github.com/willmiao/ComfyUI-Lora-Manager)
**Commit scanned:** `11a7286` (`main`)
**Scan date:** 2026-11-29
**Disclosure status:** six findings, one of them proposed as High, are being reported privately to
the maintainer in a single report. The repository has no `SECURITY.md`, and GitHub private
vulnerability reporting is switched off, so the report goes to the maintainer's published email
address. A public issue would disclose the findings. This page does not describe them, or the
parts of the project they are in, until a fix ships.

## Summary

| Severity | Count |
| --- | ---: |
| Critical | 0 |
| High | 53 |
| Medium | 48 |
| Low | 0 |
| Info | 2 |

**Total findings:** 101 at `--min-severity medium`, plus 2 info rows that are coverage meta
findings. Six are real after curation, and all six were found by reading the code. Two of the
tool findings point at code inside the reported class; the other 99 were dismissed.

ComfyUI-Lora-Manager (1.6k★, GPL-3.0) is a model manager for ComfyUI. It indexes LoRA, checkpoint
and embedding files, pulls their metadata and previews from Civitai and other model sites,
downloads new models, builds "recipes" from generated images, and adds widgets to the ComfyUI
editor. It runs inside ComfyUI as a custom node, or on its own through `standalone.py`. One
maintainer writes most of the code; pull requests were merged from 9 people and issues closed
from 42 in the 60 days before the scan. The repository holds about 520 Python files (239,000
lines including tests), plus a plain-JavaScript web UI and a Vue widget bundle.

**Scope of this write-up.** Every tool finding was checked at its call site or by family. The hand
review ran as three parallel slices, and all three completed. Together they covered the HTTP
routes, the web UI, and the download and outbound paths. Each reported item was traced in the
source. For each one, the function that carries it was run locally on inert data, with a marker
and a control where that applied. One multi-step path was verified link by link and was not run
end to end in a browser. The report says so. Read the result as "the tools' 101 findings are
accounted for, plus six findings from hand review", not as a full audit.

## Scan coverage

| Tool | Status | Detail |
| --- | --- | --- |
| `semgrep` | `partial` | Semgrep did not cover every file it was pointed at |
| `gitleaks` | `ran` | Ran without reporting a coverage problem. |
| `trivy` | `ran` | Ran without reporting a coverage problem. |
| `dependency-scan` | `ran` | Ran without reporting a coverage problem. |
| `ai-security-review` | `not_run` | AI security review is disabled |

**Coverage complete:** no. Here is what that means.

- **Semgrep errors.** Semgrep reported 13 errors.
  - **A core route file went unscanned.** Semgrep could not parse one of the route-handler
    modules, a valid 3,533-line Python file, so no rule ran on it. The hand review read its main
    handlers, but not all of its import code.
  - **Rule timeouts (4).** One rule timed out on a service module. Three rules timed
    out on the built Vue bundle, which is generated code.
  - **HTML templates (8).** Jinja templates that Semgrep reads as plain HTML: 3 syntax errors and 5
    partial parses.
- **Python dependencies.** `requirements.txt` lists names without versions. pip-audit resolved
  them to the versions a fresh install would get on the scan day and found no advisories. That
  describes a new install today, not an older one.
- **What Trivy read.** The lockfile of the Vue widget build. All 12 advisories at medium+ are in
  that file. See below.

## Top findings

### 1. Six findings, reported privately

- **Tool:** manual review. Two tool hits sit inside the same class; no rule in the four tools
  covers the rest.
- **Confidence:** high for each item on its own. One item depends on several steps; each step was
  confirmed in the code or by running it, but the full path was not run in a browser.
- **Status:** drafted on 2026-11-29 for the maintainer's published address
- **Detail:** withheld, including the parts of the project they are in, until a fix ships. This
  page will be updated then.

## Why the rest were dismissed

| Reason | Findings |
| --- | ---: |
| `sql-identifier-fp` | 39 |
| `by-design` | 31 |
| `not-reachable` | 21 |
| `credited-defense` | 5 |
| `domain-noun-collision` | 3 |
| `confirmed-real` (tool hits inside the reported class) | 2 |
| `confirmed-real` (manual review) | 6 |

**SQLite identifiers (39).** Two Semgrep rules fire on the same statements: table, column and
index names, or a `WHERE` built from fixed fragments, inside an f-string. Every value goes
through bound parameters. This is the most frequent false positive in the series.

**WebSocket scheme (18).** The UI picks `wss://` when the page is served over HTTPS and `ws://`
otherwise, to the same host. That is the right behaviour, and the rule fires on the `ws://`
branch.

**CI (13).** Actions pinned by tag rather than by commit, which is supply-chain hardening.

**npm advisories (12).** All are in the Vue widgets' build lockfile. `postcss`, `nanoid` and
`source-map-js` come in through the Vite toolchain. `vue-i18n` is declared but never imported,
and the shipped bundle contains no `vue-i18n`, `intlify`, `srcdoc` or server-renderer code.

**The rest.**
- Six prototype-pollution hits walk the app's own locale keys and local folder names.
- Four "direct Jinja" hits use environments created with `autoescape=True`.
- Two dynamic regexes come from the local user's own input.
- A Gitleaks hit is an alias string in a Danbooru tag dataset.
- A "credential in log" hit prints the exception, not the key.
- `locals().get(...)` fills an error message.
- A benchmark script sits outside the shipped node.

## Patterns observed

**Credentials scoped to their destination.** The Civitai API key is attached only to URLs that
start with Civitai's own download path. Automatic `.netrc` credentials are turned off. When aria2
does the download, the app resolves the redirect itself and hands aria2 only the final signed URL,
without the key.

**A subprocess with nothing to inject into.** aria2 starts from a fixed argument list. File names
and folders reach it over its loopback RPC interface, behind a random per-run secret, so no
download name can become a command-line option.

**Self-update with a hardcoded source.** The update routes take the owner, repository and GitHub
API URLs from constants. A request can choose only between the nightly and release channels, and
nothing request-controlled reaches `git` or `pip`.

**Hand review against tool output.** All six items are places where one code path skips a check
that a sibling path in the same project applies. The tools flagged two sinks in that class among
101 findings. The other five were found by comparing sibling handlers with each other, and no
per-file rule makes that comparison.

## Notes on the tool

- **A parse failure on a core file should be named.** The coverage block says Semgrep was
  `partial`. It does not say that one of the files it skipped is a 3,500-line route handler. That
  is the second scan in a row (after amd/gaia) where a first-party Python file got no rules at all,
  and you only find out by reading the raw JSON. The coverage manifest should list unparsed
  first-party source files by name, ahead of the template and bundle noise.
- **"ran" on an unpinned manifest.** pip-audit gave a clean result for a `requirements.txt` with no
  version pins, by resolving the latest releases. The coverage row should say so, so that "no
  advisories" is not read as a statement about installs that already exist.

## Disclosure timeline

- 2026-11-29 — scan run and hand review
- 2026-11-29 — private report drafted for the maintainer's published email address (GitHub private
  vulnerability reporting is off)
- 2026-11-29 — public post (this page), detail withheld
