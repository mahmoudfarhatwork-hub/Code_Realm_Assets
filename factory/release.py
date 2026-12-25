"""Build a portable package containing only the latest approved asset revisions."""
from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
import zipfile
from datetime import datetime, timezone
from typing import Any

from .hashing import sha256_file
from .manifest import resolve_repo_file
from .models import AssetManifest, AssetStatus, LicenseStatus
from .registry import AssetRegistry


def build_approved_package(repo_root: str | Path, output_path: str | Path,
                           registry_path: str | Path = "registry/assets.json") -> dict[str, Any]:
    root = Path(repo_root).resolve()
    registry_file = resolve_repo_file(root, str(registry_path))
    registry = AssetRegistry(registry_file)
    latest_approved: list[tuple[AssetManifest, Path, str]] = []

    for asset_id, revisions in registry.list_assets().items():
        if not revisions:
            continue
        latest = max(revisions, key=lambda item: int(item["manifest"]["revision"]))
        if latest["status"] != AssetStatus.APPROVED.value:
            continue
        manifest = AssetManifest.from_dict(latest["manifest"])
        manifest.validate(release_ready=True)
        if manifest.license.status not in {LicenseStatus.VERIFIED, LicenseStatus.ORIGINAL}:
            raise ValueError(f"license blocks release: {asset_id}@{manifest.revision}")
        asset_file = resolve_repo_file(root, manifest.primary_file)
        if not asset_file.is_file():
            raise FileNotFoundError(f"approved asset file missing: {manifest.primary_file}")
        digest = sha256_file(asset_file)
        if digest != manifest.content_sha256:
            raise ValueError(f"approved asset hash mismatch: {asset_id}@{manifest.revision}")
        latest_approved.append((manifest, asset_file, digest))

    if not latest_approved:
        raise ValueError("no latest approved revisions are available for packaging")

    output = Path(output_path)
    if not output.is_absolute():
        output = resolve_repo_file(root, output.as_posix())
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(output)

    index = {
        "package": "Code Realm approved asset batch",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "asset_count": len(latest_approved),
        "assets": [],
    }
    checksums: list[str] = []
    fd, temp_name = tempfile.mkstemp(prefix=f".{output.name}.", suffix=".tmp", dir=output.parent)
    os.close(fd)
    temp_path = Path(temp_name)
    try:
        with zipfile.ZipFile(temp_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for manifest, asset_file, digest in latest_approved:
                asset_entry = f"assets/{manifest.kind.value}/{manifest.asset_id}/r{manifest.revision:04d}/{asset_file.name}"
                manifest_entry = f"manifests/{manifest.asset_id}/r{manifest.revision:04d}.json"
                archive.write(asset_file, asset_entry)
                archive.writestr(manifest_entry, json.dumps(manifest.to_dict(), ensure_ascii=False, indent=2) + "\n")
                checksums.append(f"{digest}  {asset_entry}")
                index["assets"].append({
                    "asset_id": manifest.asset_id,
                    "revision": manifest.revision,
                    "kind": manifest.kind.value,
                    "asset_path": asset_entry,
                    "manifest_path": manifest_entry,
                    "sha256": digest,
                    "license": manifest.license.name,
                    "license_status": manifest.license.status.value,
                })
            archive.writestr("release-index.json", json.dumps(index, ensure_ascii=False, indent=2) + "\n")
            archive.writestr("SHA256SUMS.txt", "\n".join(checksums) + "\n")
        # Refuse to replace an existing immutable package.
        os.link(temp_path, output)
        temp_path.unlink()
    finally:
        temp_path.unlink(missing_ok=True)

    return {
        "output": str(output),
        "asset_count": len(latest_approved),
        "assets": [f"{manifest.asset_id}@{manifest.revision}" for manifest, _, _ in latest_approved],
        "sha256": sha256_file(output),
        "bytes": output.stat().st_size,
    }
