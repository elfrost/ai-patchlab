"""Windows scanner launcher. Join a kill-on-close job before starting the tool."""

from __future__ import annotations

import subprocess
import sys
import uuid
from collections.abc import Iterator
from contextlib import closing, contextmanager, suppress
from pathlib import Path
from tempfile import TemporaryDirectory

import pywintypes
import win32api
import win32job


@contextmanager
def _scanner_job() -> Iterator[str]:
    name = f"Local\\ai-patchlab-{uuid.uuid4()}"
    try:
        with closing(win32job.CreateJobObject(None, name)) as job:
            info_class = win32job.JobObjectExtendedLimitInformation
            limits = win32job.QueryInformationJobObject(job, info_class)
            basic = limits["BasicLimitInformation"]
            basic["LimitFlags"] |= win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            win32job.SetInformationJobObject(job, info_class, limits)
            yield name
    except pywintypes.error as exc:
        raise OSError(str(exc)) from exc


def run_in_job(
    command: list[str], timeout: int, env: dict[str, str] | None
) -> subprocess.CompletedProcess[str]:
    """Capture output from the scanner and its descendants within one job."""
    with TemporaryDirectory() as directory:
        status = Path(directory) / "exit-code"
        process = None
        try:
            with _scanner_job() as name:
                process = subprocess.Popen(
                    [
                        sys.executable,
                        "-I",
                        str(Path(__file__).resolve()),
                        name,
                        str(status),
                        *command,
                    ],
                    shell=False,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    env=env,
                )
                stdout, stderr = process.communicate(timeout=timeout)
        except BaseException:
            if process is not None:
                # The job has closed. A venv redirector can still be outside
                # it, particularly when the deadline expires during startup.
                process.kill()
                with suppress(subprocess.TimeoutExpired):
                    process.wait(timeout=1)
            raise
        # Launcher failures (including import and job assignment errors) must
        # not look like scanner exit 1, which some tools use for findings.
        if process.returncode:
            raise OSError(stderr.strip() or f"Scanner launcher exited with {process.returncode}")
        return subprocess.CompletedProcess(command, int(status.read_text()), stdout, stderr)


def _launch(name: str, status: Path, command: list[str]) -> int:
    try:
        with closing(
            win32job.OpenJobObject(win32job.JOB_OBJECT_ASSIGN_PROCESS, False, name)
        ) as job:
            win32job.AssignProcessToJobObject(job, win32api.GetCurrentProcess())
        # Only the supervisor retains a job handle. All scanner descendants
        # inherit membership, even if the scanner exits before a helper.
        result = subprocess.run(
            command, stdout=sys.stdout, stderr=sys.stderr, shell=False, check=False
        )
        status.write_text(str(result.returncode), encoding="ascii")
        return 0
    except (OSError, pywintypes.error) as exc:
        sys.stderr.write(str(exc))
        return 1


if __name__ == "__main__":
    sys.exit(_launch(sys.argv[1], Path(sys.argv[2]), sys.argv[3:]))
