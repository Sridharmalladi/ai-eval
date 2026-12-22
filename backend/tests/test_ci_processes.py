"""Regression: CI must reap servers before setup-uv post-job cleanup."""

import runpy
import subprocess
import sys
from pathlib import Path


def test_ci_reaps_background_server():
    helpers = runpy.run_path(str(Path("scripts/ci_smoke.py")))
    process = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True,
    )
    try:
        helpers["stop_process"](process)
        assert process.poll() is not None
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()


def test_ci_readiness_rejects_dead_server():
    helpers = runpy.run_path(str(Path("scripts/ci_smoke.py")))
    process = subprocess.Popen([sys.executable, "-c", "pass"])
    process.wait()
    import pytest

    with pytest.raises(RuntimeError, match="exited"):
        helpers["wait_ready"]("http://127.0.0.1:1", process, timeout=0.1)


def test_ci_refuses_to_use_a_port_owned_by_an_existing_app():
    import socket

    import pytest

    helpers = runpy.run_path(str(Path("scripts/ci_smoke.py")))
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        with pytest.raises(RuntimeError, match="already in use"):
            helpers["ensure_port_free"](listener.getsockname()[1])
