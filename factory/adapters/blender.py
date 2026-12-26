"""Run a Blender Python script in background mode without shell interpolation."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def find_blender(explicit: str | None = None) -> str:
    executable = explicit or shutil.which("blender")
    if not executable:
        raise FileNotFoundError("Blender executable not found; install the configured LTS version")
    return executable


def run_blender(script: str | Path, *, blend_file: str | Path | None = None,
                executable: str | None = None, extra_args: list[str] | None = None,
                timeout: int = 900) -> subprocess.CompletedProcess[str]:
    if isinstance(timeout, bool) or not isinstance(timeout, int) or timeout < 1:
        raise ValueError("timeout must be a positive integer number of seconds")
    if extra_args is not None and any(not isinstance(arg, str) for arg in extra_args):
        raise ValueError("extra_args must be a list of strings")
    script_path = Path(script).resolve()
    if not script_path.is_file():
        raise FileNotFoundError(script_path)
    command = [find_blender(executable), "--background", "--disable-autoexec"]
    if blend_file:
        blend_path = Path(blend_file).resolve()
        if not blend_path.is_file():
            raise FileNotFoundError(blend_path)
        command.append(str(blend_path))
    command.extend(["--python", str(script_path), "--"])
    command.extend(extra_args or [])
    return subprocess.run(command, check=True, capture_output=True, text=True, timeout=timeout)
