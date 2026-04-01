import json
import subprocess
from pathlib import Path


class BridgeError(Exception):
    """Raised when a PowerShell bridge call fails."""
    pass


class Bridge:
    def __init__(self, script_path: str | None = None):
        if script_path:
            self.script_path = script_path
        else:
            self.script_path = str(
                Path(__file__).parent.parent.parent / "scripts" / "bridge.ps1"
            )

    def run(self, action: str, **kwargs) -> dict | list:
        """Call bridge.ps1 with the given action and keyword params. Returns parsed JSON."""
        cmd = [
            "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            self.script_path,
            "-Action",
            action,
        ]
        for key, value in kwargs.items():
            cmd.append(f"-{key}")
            cmd.append(str(value))

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=False,
                timeout=30,
            )
        except subprocess.TimeoutExpired:
            raise BridgeError(f"Bridge call '{action}' timed out after 30 seconds")

        stdout = result.stdout.decode("utf-8", errors="replace").strip()
        stderr = result.stderr.decode("utf-8", errors="replace").strip()

        if result.returncode != 0:
            if stdout:
                try:
                    data = json.loads(stdout)
                    if isinstance(data, dict) and "error" in data:
                        raise BridgeError(data["error"])
                except json.JSONDecodeError:
                    pass
            raise BridgeError(stderr or stdout or f"Bridge call '{action}' failed with code {result.returncode}")

        if not stdout:
            return {}

        try:
            return json.loads(stdout)
        except json.JSONDecodeError as e:
            raise BridgeError(f"Failed to parse bridge output: {e}\nOutput: {stdout[:200]}")
