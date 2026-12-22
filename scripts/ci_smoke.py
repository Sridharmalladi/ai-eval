"""Own, check and reap CI servers before uv's post-job cache cleanup."""

import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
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


def ensure_port_free(port):
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            probe.bind(("127.0.0.1", port))
        except OSError as exc:
            raise RuntimeError(
                f"Port {port} is already in use. Stop make dev before running browser acceptance."
            ) from exc


def main():
    for port in [18080, 8000, 5173]:
        ensure_port_free(port)
    logs = Path("test-results/ci")
    logs.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        temporary = stack.enter_context(
            tempfile.TemporaryDirectory(prefix="ai-eval-ci-")
        )
        env = {
            **os.environ,
            "DATABASE_URL": f"sqlite:///{temporary}/acceptance.db",
            "LIVE_API_ENABLED": "false",
            "OPENROUTER_API_KEY": "",
            "LIVE_MODEL_ALLOWLIST": "",
            "OPENROUTER_BASE_URL": "http://127.0.0.1:18080/api/v1",
        }
        for name, command, cwd, url in [
            (
                "provider-fixture",
                [sys.executable, "backend/tests/mock_provider.py"],
                None,
                "http://127.0.0.1:18080/health",
            ),
            (
                "api",
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "ai_eval.main:app",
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
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
            stack.callback(stop_process, process)
            wait_ready(url, process)
        subprocess.run(["node", "tests/smoke.mjs"], cwd="frontend", env=env, check=True)
        output = Path("frontend/test-results/cli-evaluation.json")
        cli_log = stack.enter_context((logs / "cli.log").open("w"))
        subprocess.run(
            [
                sys.executable,
                "-c",
                "from ai_eval.cli import main; main()",
                "evaluate",
                "--question",
                "What is the total cost?",
                "--models",
                "mock/clear",
                "--judge",
                "mock/judge",
                "--budget-usd",
                "0.25",
                "--approve",
                "--wait-seconds",
                "30",
                "--output",
                str(output),
            ],
            env=env,
            stdout=cli_log,
            stderr=subprocess.STDOUT,
            check=True,
        )
        result = json.loads(output.read_text())
        if (
            result["status"] != "completed"
            or result["answers"][0]["grade"]["aggregate"]["assessed"] != 5
        ):
            raise RuntimeError("CLI did not complete automatic rubric evaluation")
        print(
            "PASS: CLI generates and evaluates an answer through the same backend, using local HTTP fixtures only"
        )


if __name__ == "__main__":
    main()
