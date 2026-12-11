"""Run a scanner with a deadline that includes inherited output streams."""

from __future__ import annotations

import os
import signal
import subprocess
from contextlib import suppress


def run_scanner_process(
    command: list[str], *, timeout: int, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    """Capture scanner output and terminate its process tree on timeout."""
    if os.name == "nt":
        try:
            from scanner.tools.windows_job import run_in_job
        except ImportError as exc:
            raise OSError(f"Windows scanner jobs require pywin32: {exc}") from exc
        return run_in_job(command, timeout, env)

    process = subprocess.Popen(
        command,
        shell=False,
        start_new_session=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    try:
        stdout, stderr = process.communicate(timeout=timeout)
    except BaseException:
        with suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)
        # No second drain: an escaped process could still own a pipe.
        process.stdout.close()
        process.stderr.close()
        with suppress(subprocess.TimeoutExpired):
            process.wait(timeout=1)
        raise
    return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)
