"""Run Gitleaks and capture raw JSON output."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

DEFAULT_TIMEOUT_SECONDS = 300

WINGET_GITLEAKS_PATH = (
    Path.home()
    / "AppData"
    / "Local"
    / "Microsoft"
    / "WinGet"
    / "Packages"
    / "Gitleaks.Gitleaks_Microsoft.Winget.Source_8wekyb3d8bbwe"
    / "gitleaks.exe"
)


@dataclass(frozen=True)
class GitleaksResult:
    """Result of a Gitleaks invocation."""

    installed: bool
    raw_report_path: Path
    returncode: int | None = None
    stdout: str = ""
    stderr: str = ""

    @property
    def completed(self) -> bool:
        """Whether Gitleaks was installed and executed."""
        return self.installed and self.returncode is not None


def run_gitleaks(
    repo_path: Path, raw_report_path: Path, timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS
) -> GitleaksResult:
    """Run Gitleaks and write its JSON report.

    Args:
        repo_path: Repository to scan.
        raw_report_path: Where to write the raw JSON report.
        timeout_seconds: Subprocess time limit. On expiry, write an empty report
            and return code 124 so the adapter can report incomplete coverage.
    """
    executable = find_gitleaks_executable()
    if executable is None:
        return GitleaksResult(installed=False, raw_report_path=raw_report_path)

    raw_report_path.parent.mkdir(parents=True, exist_ok=True)
    command = [
        executable,
        "detect",
        "--source",
        str(repo_path),
        "--report-format",
        "json",
        "--report-path",
        str(raw_report_path),
        "--no-git",
    ]
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            shell=False,
            check=False,
            timeout=timeout_seconds,
        )
    except subprocess.TimeoutExpired as exc:
        raw_report_path.write_text("[]", encoding="utf-8")
        return GitleaksResult(
            installed=True,
            raw_report_path=raw_report_path,
            returncode=124,
            stderr=f"Gitleaks timed out after {exc.timeout} seconds.",
        )
    except OSError as exc:
        raw_report_path.write_text("[]", encoding="utf-8")
        return GitleaksResult(
            installed=True,
            raw_report_path=raw_report_path,
            returncode=127,
            stderr=str(exc),
        )

    if not raw_report_path.exists():
        raw_report_path.write_text("[]", encoding="utf-8")

    return GitleaksResult(
        installed=True,
        raw_report_path=raw_report_path,
        returncode=completed.returncode,
        stdout=completed.stdout,
        stderr=completed.stderr,
    )


def find_gitleaks_executable() -> str | None:
    """Find Gitleaks on PATH first, then the Windows WinGet package path."""
    executable = shutil.which("gitleaks")
    if executable:
        return executable
    if WINGET_GITLEAKS_PATH.exists():
        return str(WINGET_GITLEAKS_PATH)
    return None
