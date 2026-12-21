"""Own, check and reap CI servers before uv's post-job cache cleanup."""

import os
import signal
import subprocess
import sys
import time
from contextlib import ExitStack
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen


def stop_process(process):
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait(timeout=5)


def wait_ready(url, process, timeout=30):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Server exited with code {process.returncode}: {url}")
        try:
            with urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except (URLError, TimeoutError):
            pass
        time.sleep(0.1)
    raise RuntimeError(f"Server not ready after {timeout}s: {url}")


def main():
    logs = Path("test-results/ci")
    logs.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        for name, command, cwd, url in [
            (
                "api",
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "agentcrash.main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "8000",
                ],
                None,
                "http://127.0.0.1:8000/api/health",
            ),
            (
                "ui",
                ["npm", "run", "dev", "--", "--strictPort"],
                "frontend",
                "http://127.0.0.1:5173",
            ),
        ]:
            log = stack.enter_context((logs / f"{name}.log").open("w"))
            process = subprocess.Popen(
                command,
                cwd=cwd,
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
            stack.callback(stop_process, process)
            wait_ready(url, process)
        subprocess.run(["node", "tests/smoke.mjs"], cwd="frontend", check=True)


if __name__ == "__main__":
    main()
