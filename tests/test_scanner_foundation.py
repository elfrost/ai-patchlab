"""Tests for the initial scanner foundation."""

import json
import subprocess
from pathlib import Path

import pytest

from scanner.models import FINDING_FIELDS, SEVERITIES
from scanner.run_scan import main, run_scan
from scanner.tools.gitleaks_runner import GitleaksResult
from scanner.tools.semgrep_runner import SemgrepResult
from scanner.tools.trivy_runner import TrivyResult


def test_run_scan_creates_json_and_markdown_reports(tmp_path: Path, monkeypatch) -> None:
    repo_path = tmp_path / "target-repo"
    repo_path.mkdir()
    reports_dir = tmp_path / "reports"

    for var in (
        "AI_PATCHLAB_AI_REVIEW_ENABLED",
        "AI_PATCHLAB_AI_REVIEW_PROVIDER",
        "AI_PATCHLAB_AI_REVIEW_COMMAND",
        "AI_PATCHLAB_AI_REVIEW_TIMEOUT_SECONDS",
    ):
        monkeypatch.delenv(var, raising=False)

    monkeypatch.setattr(
        "scanner.scanners.gitleaks.run_gitleaks",
        lambda repo_path, raw_report_path: GitleaksResult(
            installed=False,
            raw_report_path=raw_report_path,
        ),
    )
    monkeypatch.setattr(
        "scanner.scanners.semgrep.run_semgrep",
        lambda repo_path, raw_report_path: SemgrepResult(
            installed=False,
            raw_report_path=raw_report_path,
        ),
    )
    monkeypatch.setattr(
        "scanner.scanners.trivy.run_trivy",
        lambda repo_path, raw_report_path: TrivyResult(
            installed=False,
            raw_report_path=raw_report_path,
        ),
    )

    def _fail_subprocess(*args, **kwargs):
        raise AssertionError("AI review must not invoke subprocess when disabled.")

    monkeypatch.setattr(
        "scanner.tools.ai_review_runner.subprocess.run",
        _fail_subprocess,
    )

    report_paths = run_scan(repo_path=repo_path, reports_dir=reports_dir)

    assert report_paths["json"] == reports_dir / "security_report.json"
    assert report_paths["markdown"] == reports_dir / "security_report.md"
    assert report_paths["json"].exists()
    assert report_paths["markdown"].exists()

    report = json.loads(report_paths["json"].read_text(encoding="utf-8"))
    assert set(report["findings_by_severity"]) == set(SEVERITIES)
    assert report["summary"]["info"] == 5

    findings = report["findings_by_severity"]["info"]
    assert {finding["tool"] for finding in findings} == {
        "semgrep",
        "gitleaks",
        "trivy",
        "dependency-scan",
        "ai-security-review",
    }
    ai_review_findings = [
        finding for finding in findings if finding["tool"] == "ai-security-review"
    ]
    assert len(ai_review_findings) == 1
    assert ai_review_findings[0]["id"] == "ai-review-disabled"
    for finding in findings:
        assert set(FINDING_FIELDS).issubset(finding)
        assert "patch_before" in finding
        assert "patch_after" in finding
        assert "remediation_explanation" in finding

    markdown = report_paths["markdown"].read_text(encoding="utf-8")
    assert "# AI PatchLab Security Report" in markdown
    assert "Semgrep is not installed" in markdown


def test_cli_returns_error_for_missing_repo(tmp_path: Path) -> None:
    missing_repo = tmp_path / "missing"

    exit_code = main(["--repo", str(missing_repo), "--reports-dir", str(tmp_path / "reports")])

    assert exit_code == 2


@pytest.mark.parametrize(
    ("timed_out_tool", "tool_title"),
    [("semgrep", "Semgrep"), ("gitleaks", "Gitleaks"), ("trivy", "Trivy")],
)
def test_scan_reports_timeout_and_continues(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    timed_out_tool: str,
    tool_title: str,
) -> None:
    repo_path = tmp_path / "repo"
    repo_path.mkdir()
    (repo_path / "requirements.txt").write_text("sample-package==1.0\n", encoding="utf-8")
    reports_dir = tmp_path / "reports"
    empty_reports = {"semgrep": {"results": []}, "gitleaks": [], "trivy": {"Results": []}}
    monkeypatch.setenv("AI_PATCHLAB_AI_REVIEW_ENABLED", "false")
    for tool in empty_reports:
        monkeypatch.setattr(
            f"scanner.tools.{tool}_runner.find_{tool}_executable", lambda tool=tool: tool
        )
    monkeypatch.setattr(
        "scanner.tools.pip_audit_runner.find_pip_audit_command", lambda: ["pip-audit"]
    )

    tools_run: list[str] = []

    def fake_run(
        command: list[str], *, timeout: int, **kwargs: object
    ) -> subprocess.CompletedProcess[str]:
        tool = command[0]
        tools_run.append(tool)
        output_flag = "--report-path" if tool == "gitleaks" else "--output"
        raw_path = Path(command[command.index(output_flag) + 1])
        if tool == timed_out_tool:
            raw_path.write_text('{"incomplete":', encoding="utf-8")
            raise subprocess.TimeoutExpired(command, timeout)
        raw_path.write_text(json.dumps(empty_reports.get(tool, [])), encoding="utf-8")
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    for tool in empty_reports:
        monkeypatch.setattr(f"scanner.tools.{tool}_runner.run_scanner_process", fake_run)
    monkeypatch.setattr(subprocess, "run", fake_run)

    report_paths = run_scan(repo_path, reports_dir, min_severity="medium")

    assert tools_run == ["semgrep", "gitleaks", "trivy", "pip-audit"]
    raw_path = reports_dir / "raw" / f"{timed_out_tool}.json"
    assert json.loads(raw_path.read_text(encoding="utf-8")) == empty_reports[timed_out_tool]

    report = json.loads(report_paths["json"].read_text(encoding="utf-8"))
    coverage = json.loads(report_paths["coverage"].read_text(encoding="utf-8"))
    assert report["coverage"] == {key: coverage[key] for key in report["coverage"]}
    assert coverage["complete"] is False
    assert coverage["incomplete_tool_count"] == 1
    row = next(row for row in coverage["tools"] if row["tool"] == timed_out_tool)
    finding_id = f"{timed_out_tool}-scan-error"
    title = f"{tool_title} scan timed out"
    assert row == {
        "tool": timed_out_tool,
        "status": "error",
        "detail": title,
        "meta_finding_ids": [finding_id],
    }
    infos = report["findings_by_severity"]["info"]
    finding = next(finding for finding in infos if finding["id"] == finding_id)
    assert "timed out after 300 seconds" in finding["description"]

    markdown = report_paths["markdown"].read_text(encoding="utf-8")
    assert "**Incomplete scan.**" in markdown
    assert f"| `{timed_out_tool}` | `error` | {title} |" in markdown
