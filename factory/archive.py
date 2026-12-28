"""Immutable, checksum-verified snapshots of local asset-factory data."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile
import zipfile
from typing import Any

from .hashing import sha256_file
from .manifest import resolve_repo_file


_SNAPSHOT_ROOTS = (
    "assets",
    "archive/raw",
    "archive/failed",
    "archive/rejected",
    "archive/revisions",
    "archive/captures",
    "batches",
    "checkpoints",
    "manifests",
    "examples/manifests",
    "queue/jobs",
    "registry",
    "reports",
)


def _collect_snapshot_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for relative_root in _SNAPSHOT_ROOTS:
        base = root / relative_root
        if base.is_symlink():
            raise ValueError(f"snapshot source directory cannot be a symlink: {relative_root}")
        if not base.exists():
            continue
        if not base.is_dir():
            raise ValueError(f"snapshot source must be a directory: {relative_root}")
        for candidate in sorted(base.rglob("*")):
            if candidate.is_symlink():
                raise ValueError(f"snapshot contains a symlink and was refused: {candidate.relative_to(root)}")
            if not candidate.is_file():
                continue
            resolved = candidate.resolve(strict=True)
            try:
                resolved.relative_to(root)
            except ValueError as exc:
                raise ValueError(f"snapshot source escapes repository root: {candidate}") from exc
            files.append(candidate)
    return sorted(files, key=lambda item: item.relative_to(root).as_posix())


def _hash_stream(stream: Any) -> str:
    digest = hashlib.sha256()
    while chunk := stream.read(1024 * 1024):
        digest.update(chunk)
    return digest.hexdigest()


def build_archive_snapshot(
    repo_root: str | Path,
    output_path: str | Path,
    *,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a non-overwriting ZIP snapshot; preserve every source file unchanged.

    Includes approved assets, raw/failed/rejected/revision archives, captures, manifests,
    registry, job records, batch outputs, checkpoints, and reports. The ZIP is verified
    after creation and published atomically. It does not upload or publish the snapshot.
    """
    root = Path(repo_root).resolve(strict=True)
    output = resolve_repo_file(root, Path(output_path).as_posix())
    try:
        output_relative = output.relative_to(root).as_posix()
    except ValueError as exc:
        raise ValueError("snapshot output must stay inside the repository root") from exc
    if not output_relative.startswith("archive/packages/") or output.suffix.lower() != ".zip":
        raise ValueError("snapshot output must be a .zip under archive/packages/")
    if output.exists():
        raise FileExistsError(output)
    if metadata is not None and not isinstance(metadata, dict):
        raise ValueError("snapshot metadata must be an object")
    try:
        json.dumps(metadata or {}, ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"snapshot metadata must be JSON-safe: {exc}") from exc

    files = _collect_snapshot_files(root)
    if not files:
        raise ValueError("there is no asset-factory data to archive")

    entries: list[dict[str, Any]] = []
    for source in files:
        before = source.stat()
        digest = sha256_file(source)
        after = source.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise IOError(f"snapshot source changed while hashing: {source.relative_to(root)}")
        entries.append({
            "path": source.relative_to(root).as_posix(),
            "bytes": after.st_size,
            "sha256": digest,
        })

    index = {
        "format": "Code Realm Asset Factory archive snapshot",
        "schema_version": 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "repository_roots": list(_SNAPSHOT_ROOTS),
        "file_count": len(entries),
        "files": entries,
        "metadata": metadata or {},
        "notes": [
            "Every file listed is preserved byte-for-byte and verified after packaging.",
            "Failed and rejected assets are intentionally included.",
            "This is a snapshot file only; remote upload and retention are separate operations.",
        ],
    }
    checksums = "".join(f"{item['sha256']}  {item['path']}\n" for item in entries)

    output.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=f".{output.name}.", suffix=".tmp", dir=output.parent)
    os.close(fd)
    temporary = Path(temporary_name)
    try:
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as bundle:
            for source, item in zip(files, entries, strict=True):
                bundle.write(source, item["path"])
                if sha256_file(source) != item["sha256"]:
                    raise IOError(f"snapshot source changed during packaging: {item['path']}")
            bundle.writestr("ARCHIVE-INDEX.json", json.dumps(index, ensure_ascii=False, indent=2) + "\n")
            bundle.writestr("SHA256SUMS.txt", checksums)

        with zipfile.ZipFile(temporary, "r") as bundle:
            broken_member = bundle.testzip()
            if broken_member is not None:
                raise IOError(f"snapshot ZIP integrity check failed at {broken_member}")
            for item in entries:
                with bundle.open(item["path"], "r") as stream:
                    actual = _hash_stream(stream)
                if actual != item["sha256"]:
                    raise IOError(f"snapshot verification failed: {item['path']}")

        os.link(temporary, output)
        temporary.unlink()
    finally:
        temporary.unlink(missing_ok=True)

    return {
        "output": output_relative,
        "file_count": len(entries),
        "bytes": output.stat().st_size,
        "sha256": sha256_file(output),
        "includes_failed_and_rejected": True,
    }
