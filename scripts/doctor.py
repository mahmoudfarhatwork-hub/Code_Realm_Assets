"""Report local environment availability without modifying the machine."""
from __future__ import annotations

import importlib.util
import json
import platform
import shutil
import sys

report = {
    "python": sys.version,
    "platform": platform.platform(),
    "blender": shutil.which("blender"),
    "godot": shutil.which("godot") or shutil.which("godot4"),
    "pytest_installed": importlib.util.find_spec("pytest") is not None,
    "trimesh_installed": importlib.util.find_spec("trimesh") is not None,
    "pillow_installed": importlib.util.find_spec("PIL") is not None,
}
print(json.dumps(report, indent=2))
