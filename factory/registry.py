"""Small local JSON registry. Revisions are append-only and approval is explicit."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from .models import AssetManifest, AssetStatus


_ASSET_STATUS_TRANSITIONS = {
    AssetStatus.GENERATED: {AssetStatus.PASSED, AssetStatus.FAILED},
    AssetStatus.PASSED: {AssetStatus.REVIEW_REQUIRED, AssetStatus.FAILED},
    AssetStatus.REVIEW_REQUIRED: {AssetStatus.APPROVED, AssetStatus.REJECTED},
    AssetStatus.REVISED: {AssetStatus.PASSED, AssetStatus.FAILED},
    AssetStatus.FAILED: set(),
    AssetStatus.APPROVED: set(),
    AssetStatus.REJECTED: set(),
}


class AssetRegistry:
    """A local single-writer JSON registry; do not share it between workers."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def _read(self) -> dict[str, Any]:
        if not self.path.exists():
            return {"schema_version": 1, "assets": {}}
        with self.path.open("r", encoding="utf-8") as stream:
            data = json.load(stream)
        if (not isinstance(data, dict) or data.get("schema_version") != 1
                or not isinstance(data.get("assets"), dict)):
            raise ValueError("unsupported or corrupt registry")
        return data

    def _write(self, data: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(self.path.suffix + ".tmp")
        with temp.open("w", encoding="utf-8", newline="\n") as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, self.path)

    def add_revision(self, manifest: AssetManifest) -> None:
        manifest.validate()
        data = self._read()
        revisions = data["assets"].setdefault(manifest.asset_id, [])
        if not isinstance(revisions, list):
            raise ValueError(f"corrupt revision list for asset: {manifest.asset_id}")
        if any(item["manifest"]["revision"] == manifest.revision for item in revisions):
            raise ValueError(f"revision already exists: {manifest.asset_id}@{manifest.revision}")
        if revisions and manifest.revision <= max(item["manifest"]["revision"] for item in revisions):
            raise ValueError("new revision number must be greater than every existing revision")
        now = datetime.now(timezone.utc).isoformat()
        revisions.append({
            "manifest": manifest.to_dict(),
            "status": AssetStatus.GENERATED.value,
            "registered_at": now,
            "history": [{"status": AssetStatus.GENERATED.value, "note": "revision registered", "at": now}],
        })
        revisions.sort(key=lambda item: item["manifest"]["revision"])
        self._write(data)

    def get_revision(self, asset_id: str, revision: int) -> dict[str, Any]:
        for item in self._read()["assets"].get(asset_id, []):
            if item["manifest"]["revision"] == revision:
                return item
        raise KeyError(f"asset revision not found: {asset_id}@{revision}")

    def update_status(self, asset_id: str, revision: int, status: AssetStatus, note: str = "") -> None:
        if not isinstance(status, AssetStatus):
            status = AssetStatus(status)
        if not isinstance(note, str):
            raise ValueError("review note must be a string")
        if status in {AssetStatus.APPROVED, AssetStatus.REJECTED} and not note.strip():
            raise ValueError("human approval/rejection requires a non-empty review note")
        data = self._read()
        revisions = data["assets"].get(asset_id, [])
        for item in revisions:
            if item["manifest"]["revision"] == revision:
                current = AssetStatus(item["status"])
                if status not in _ASSET_STATUS_TRANSITIONS[current]:
                    raise ValueError(f"invalid asset status transition: {current.value} -> {status.value}")
                item["status"] = status.value
                item.setdefault("history", []).append({
                    "status": status.value,
                    "note": note,
                    "at": datetime.now(timezone.utc).isoformat(),
                })
                self._write(data)
                return
        raise KeyError(f"asset revision not found: {asset_id}@{revision}")

    def list_assets(self) -> dict[str, Any]:
        return self._read()["assets"]
