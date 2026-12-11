"""Exercise scanner deadlines with real local processes and inherited output streams."""

import importlib
import json
import sqlite3
import sys
import time
from contextlib import closing
from pathlib import Path

import pytest

from scanner.tools.process_tree import run_scanner_process


@pytest.mark.parametrize(
    ("tool", "subcommand", "empty_report"),
    [
        ("semgrep", "scan", {"results": []}),
        ("gitleaks", "detect", []),
        ("trivy", "fs", {"Results": []}),
    ],
)
def test_timeout_terminates_descendant(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    tool: str,
    subcommand: str,
    empty_report: object,
) -> None:
    runner = importlib.import_module(f"scanner.tools.{tool}_runner")
    monkeypatch.setattr(runner, f"find_{tool}_executable", lambda: sys._base_executable)
    monkeypatch.chdir(tmp_path)
    report = tmp_path / "raw.json"
    report.write_text("partial", encoding="utf-8")

    lock = tmp_path / "child.sqlite"
    ready = tmp_path / "child.ready"
    child = (
        "import sqlite3, time\n"
        "from pathlib import Path\n"
        f"db = sqlite3.connect({str(lock)!r})\n"
        "db.execute('BEGIN EXCLUSIVE')\n"
        f"Path({str(ready)!r}).touch()\n"
        "time.sleep(6)\n"
    )
    # Python reads the scanner's normal subcommand as a local script. Its
    # child inherits stdout/stderr and holds a lock until the process exits.
    (tmp_path / subcommand).write_text(
        "import subprocess, sys, time\n"
        f"subprocess.Popen([sys.executable, '-c', {child!r}], stdout=sys.stdout, stderr=sys.stderr)\n"
        "time.sleep(6)\n",
        encoding="utf-8",
    )
    started = time.monotonic()
    result = getattr(runner, f"run_{tool}")(tmp_path, report, timeout_seconds=1)
    elapsed = time.monotonic() - started

    assert result.returncode == 124, result.stderr
    assert ready.exists(), "the descendant must start before the timeout"
    assert elapsed < 3, f"1s timeout returned after {elapsed:.2f}s"
    assert json.loads(report.read_text(encoding="utf-8")) == empty_report
    with closing(sqlite3.connect(lock, timeout=1)) as connection:
        connection.execute("BEGIN EXCLUSIVE")


def test_process_preserves_scanner_output_and_exit_code() -> None:
    script = (
        "import sys; "
        "sys.stdout.buffer.write(bytes([255, 10])); "
        "sys.stderr.write(sys.argv[1]); "
        "sys.exit(1)"
    )
    command = [sys.executable, "-c", script, "a & b"]
    result = run_scanner_process(command, timeout=5)
    assert result.args == command
    assert result.returncode == 1
    assert result.stdout == "\ufffd\n"
    assert result.stderr == "a & b"


def test_process_reports_start_failure(tmp_path: Path) -> None:
    with pytest.raises(OSError):
        run_scanner_process([str(tmp_path / "absent-scanner")], timeout=5)
