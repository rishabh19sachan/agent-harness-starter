"""04 Execution environment & sandboxing.

docker mode : throwaway container, no network, read-only rootfs, CPU/mem caps,
              only the workspace mounted. Use this for anything real.
local mode  : subprocess in the workspace dir with a scrubbed env + timeout.
              Convenience only - NOT isolation.
"""
import shutil
import subprocess
from pathlib import Path


class Sandbox:
    def __init__(self, workspace: Path, mode="auto", image="python:3.12-slim", timeout=30):
        self.ws = Path(workspace).resolve()
        self.image = image
        self.timeout = timeout
        if mode == "auto":
            mode = "docker" if shutil.which("docker") and self._docker_ok() else "local"
        self.mode = mode

    @staticmethod
    def _docker_ok():
        try:
            return subprocess.run(["docker", "info"], capture_output=True, timeout=5).returncode == 0
        except Exception:
            return False

    def run(self, cmd: str) -> str:
        if self.mode == "docker":
            argv = ["docker", "run", "--rm", "--network", "none", "--read-only",
                    "--tmpfs", "/tmp", "--cpus", "1", "--memory", "512m",
                    "--pids-limit", "128", "--user", "1000:1000",
                    "-v", f"{self.ws}:/work", "-w", "/work", self.image, "sh", "-c", cmd]
            env = None
            cwd = None
        else:
            argv = ["sh", "-c", cmd]
            env = {"PATH": "/usr/bin:/bin:/usr/local/bin", "HOME": str(self.ws)}
            cwd = self.ws
        try:
            r = subprocess.run(argv, capture_output=True, text=True,
                               timeout=self.timeout, cwd=cwd, env=env)
            out = (r.stdout + r.stderr).strip()
            return f"exit={r.returncode}\n{out[-4000:]}"
        except subprocess.TimeoutExpired:
            return f"exit=124\nTIMEOUT after {self.timeout}s"
