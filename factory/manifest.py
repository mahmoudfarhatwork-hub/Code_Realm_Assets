"""JSON manifest loading and safe repository-relative path resolution."""
from __future__ import annotations

import json
from pathlib import Path
from .models import AssetManifest, validate_relative_file_path


def load_manifest(path: str | Path) -> AssetManifest:
    manifest_path = Path(path)
    with manifest_path.open("r", encoding="utf-8") as stream:
        raw = json.load(stream)
    return AssetManifest.from_dict(raw)


def resolve_repo_file(repo_root: str | Path, relative_path: str) -> Path:
    """Resolve a repository-relative POSIX path and block traversal and symlink escape."""
    validate_relative_file_path(relative_path, "repository path")
    root = Path(repo_root).resolve()
    candidate = (root / Path(*relative_path.split("/"))).resolve(strict=False)
    if candidate == root or root not in candidate.parents:
        raise ValueError("path escapes repository root")
    return candidate
