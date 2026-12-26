"""Immutable local archive helpers. Remote providers are intentionally not assumed."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import tempfile
from .hashing import sha256_file
from .manifest import resolve_repo_file
from .models import validate_asset_id


_ALLOWED_BUCKETS = {"raw", "failed", "rejected", "revisions", "captures", "approved-staging"}


def preserve_revision(repo_root: str | Path, source: str | Path, asset_id: str, revision: int,
                      bucket: str = "raw") -> tuple[Path, str]:
    validate_asset_id(asset_id)
    if bucket not in _ALLOWED_BUCKETS:
        raise ValueError("unsupported storage bucket")
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
        raise ValueError("revision must be an integer >= 1")
    root = Path(repo_root).resolve()
    src = Path(source).resolve(strict=True)
    if not src.is_file():
        raise FileNotFoundError(src)
    relative = f"archive/{bucket}/{asset_id}/r{revision:04d}/{src.name}"
    destination = resolve_repo_file(root, relative)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise FileExistsError(destination)

    source_hash_before = sha256_file(src)
    fd, temp_name = tempfile.mkstemp(prefix=f".{src.name}.", suffix=".tmp", dir=destination.parent)
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "wb") as target, src.open("rb") as source_stream:
            shutil.copyfileobj(source_stream, target, length=1024 * 1024)
            target.flush()
            os.fsync(target.fileno())
        source_hash_after = sha256_file(src)
        copied_hash = sha256_file(temp_path)
        if source_hash_before != source_hash_after or source_hash_before != copied_hash:
            raise IOError("source changed during copy or destination hash verification failed")
        # Hard-link publication is atomic and fails rather than replacing an existing revision.
        os.link(temp_path, destination)
        temp_path.unlink()
        return destination, copied_hash
    finally:
        temp_path.unlink(missing_ok=True)
