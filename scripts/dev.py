"""Run both local development services and stop them together."""

import subprocess
import sys
import time

processes = []
try:
    processes.append(
        subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "agentcrash.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                "8000",
            ]
        )
    )
    processes.append(subprocess.Popen(["npm", "run", "dev"], cwd="frontend"))
    while all(p.poll() is None for p in processes):
        time.sleep(0.2)
except KeyboardInterrupt:
    pass
finally:
    for process in processes:
        process.terminate()
    for process in processes:
        process.wait()
