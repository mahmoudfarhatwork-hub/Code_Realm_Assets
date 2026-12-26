"""Validated domain models for assets and immutable revisions."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import StrEnum
import json
import re
from typing import Any
from urllib.parse import urlsplit


class AssetKind(StrEnum):
    CHARACTER = "character"
    CREATURE = "creature"
    ENVIRONMENT = "environment"
    BUILDING = "building"
    VEGETATION = "vegetation"
    PROP = "prop"
    MATERIAL = "material"
    ANIMATION = "animation"
    VFX = "vfx"
    AUDIO = "audio"


class AssetStatus(StrEnum):
    GENERATED = "generated"
    FAILED = "failed"
    PASSED = "passed"
    REVIEW_REQUIRED = "review_required"
    APPROVED = "approved"
    REJECTED = "rejected"
    REVISED = "revised"


class LicenseStatus(StrEnum):
    VERIFIED = "verified"
    UNCLEAR = "unclear"
    INCOMPATIBLE = "incompatible"
    ORIGINAL = "original"


_ASSET_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{2,79}$")
_SHA256 = re.compile(r"^[a-f0-9]{64}$")
_ASSET_FIELDS = {
    "asset_id", "name", "kind", "revision", "primary_file", "source_name", "source_url",
    "generator_name", "generator_version", "license", "content_sha256", "parent_asset_id",
    "tags", "intended_use", "godot_target", "metadata",
}
_LICENSE_FIELDS = {
    "name", "status", "source_url", "author", "evidence", "commercial_use",
    "redistribution", "modifications",
}


def validate_asset_id(value: str) -> None:
    if not isinstance(value, str) or not _ASSET_ID.fullmatch(value):
        raise ValueError("asset_id must be 3-80 lowercase letters, digits, dots, underscores or hyphens")


def _validate_reference(value: str, field_name: str) -> None:
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"{field_name} is required and must not contain surrounding whitespace")
    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https", "internal"}:
        raise ValueError(f"{field_name} must use https, http, or internal://")
    if parsed.scheme in {"http", "https"} and not parsed.netloc:
        raise ValueError(f"{field_name} must include a host")
    if parsed.scheme == "internal" and not parsed.netloc:
        raise ValueError(f"{field_name} internal reference must include an identifier")


def validate_relative_file_path(value: str, field_name: str = "primary_file") -> None:
    """Require repository-style POSIX paths and reject traversal/drive/UNC paths."""
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError(f"{field_name} must be a non-empty repository-relative path")
    if "\\" in value or value.startswith("/") or value.startswith("~") or ":" in value:
        raise ValueError(f"{field_name} must be a POSIX-style relative path")
    parts = value.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        raise ValueError(f"{field_name} cannot contain empty, '.' or '..' path components")


@dataclass(frozen=True, slots=True)
class LicenseRecord:
    name: str
    status: LicenseStatus
    source_url: str
    author: str = ""
    evidence: str = ""
    commercial_use: bool | None = None
    redistribution: bool | None = None
    modifications: bool | None = None

    def validate(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("license.name is required")
        _validate_reference(self.source_url, "license.source_url")
        if not isinstance(self.status, LicenseStatus):
            raise ValueError("license.status is invalid")
        for field_name in ("author", "evidence"):
            if not isinstance(getattr(self, field_name), str):
                raise ValueError(f"license.{field_name} must be a string")
        for field_name in ("commercial_use", "redistribution", "modifications"):
            value = getattr(self, field_name)
            if value is not None and not isinstance(value, bool):
                raise ValueError(f"license.{field_name} must be true, false, or null")
        if self.status == LicenseStatus.VERIFIED:
            if not self.evidence.strip():
                raise ValueError("verified license requires evidence")
            unresolved = [name for name in ("commercial_use", "redistribution", "modifications")
                          if getattr(self, name) is not True]
            if unresolved:
                raise ValueError(
                    "verified license must explicitly permit commercial use, redistribution, and "
                    f"modifications; unresolved: {', '.join(unresolved)}"
                )
        if self.status == LicenseStatus.ORIGINAL and not self.evidence.strip():
            raise ValueError("original content requires authorship/provenance evidence")


@dataclass(frozen=True, slots=True)
class AssetManifest:
    asset_id: str
    name: str
    kind: AssetKind
    revision: int
    primary_file: str
    source_name: str
    source_url: str
    generator_name: str
    generator_version: str
    license: LicenseRecord
    content_sha256: str = ""
    parent_asset_id: str = ""
    tags: tuple[str, ...] = field(default_factory=tuple)
    intended_use: str = ""
    godot_target: str = "4.8"
    metadata: dict[str, Any] = field(default_factory=dict)

    def validate(self, *, release_ready: bool = False) -> None:
        validate_asset_id(self.asset_id)
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("name is required")
        if not isinstance(self.kind, AssetKind):
            raise ValueError("kind is invalid")
        if not isinstance(self.license, LicenseRecord):
            raise ValueError("license must be a LicenseRecord")
        if not isinstance(self.intended_use, str):
            raise ValueError("intended_use must be a string")
        if isinstance(self.revision, bool) or not isinstance(self.revision, int) or self.revision < 1:
            raise ValueError("revision must be an integer >= 1")
        validate_relative_file_path(self.primary_file)
        for field_name in ("source_name", "generator_name", "generator_version", "godot_target"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} is required")
        _validate_reference(self.source_url, "source_url")
        if not isinstance(self.parent_asset_id, str):
            raise ValueError("parent_asset_id must be a string")
        if self.parent_asset_id:
            validate_asset_id(self.parent_asset_id)
            if self.parent_asset_id == self.asset_id:
                raise ValueError("parent_asset_id cannot reference the same asset")
        if not isinstance(self.content_sha256, str):
            raise ValueError("content_sha256 must be a string")
        if self.content_sha256 and not _SHA256.fullmatch(self.content_sha256):
            raise ValueError("content_sha256 must be a lowercase SHA-256 hex digest")
        if release_ready and not self.content_sha256:
            raise ValueError("release-ready manifest requires content_sha256")
        if not isinstance(self.tags, tuple) or any(not isinstance(tag, str) or not tag.strip() for tag in self.tags):
            raise ValueError("tags must be a tuple of non-empty strings")
        if len(set(self.tags)) != len(self.tags):
            raise ValueError("tags cannot contain duplicates")
        if not isinstance(self.metadata, dict):
            raise ValueError("metadata must be an object")
        try:
            json.dumps(self.metadata, ensure_ascii=False, allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"metadata must contain JSON-safe values: {exc}") from exc
        self.license.validate()

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["kind"] = self.kind.value
        data["license"]["status"] = self.license.status.value
        data["tags"] = list(self.tags)
        return data

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "AssetManifest":
        if not isinstance(raw, dict):
            raise ValueError("manifest root must be a JSON object")
        unknown = set(raw) - _ASSET_FIELDS
        if unknown:
            raise ValueError(f"unknown manifest fields: {', '.join(sorted(unknown))}")
        missing = _ASSET_FIELDS.intersection({
            "asset_id", "name", "kind", "revision", "primary_file", "source_name", "source_url",
            "generator_name", "generator_version", "license",
        }) - set(raw)
        if missing:
            raise ValueError(f"missing manifest fields: {', '.join(sorted(missing))}")
        lic = raw["license"]
        if not isinstance(lic, dict):
            raise ValueError("license must be an object")
        unknown_license = set(lic) - _LICENSE_FIELDS
        if unknown_license:
            raise ValueError(f"unknown license fields: {', '.join(sorted(unknown_license))}")
        try:
            license_record = LicenseRecord(**(lic | {"status": LicenseStatus(lic["status"])}))
            tags = raw.get("tags", [])
            if not isinstance(tags, list):
                raise ValueError("tags must be an array")
            manifest = cls(
                asset_id=raw["asset_id"], name=raw["name"], kind=AssetKind(raw["kind"]),
                revision=raw["revision"], primary_file=raw["primary_file"],
                source_name=raw["source_name"], source_url=raw["source_url"],
                generator_name=raw["generator_name"], generator_version=raw["generator_version"],
                license=license_record, content_sha256=raw.get("content_sha256", ""),
                parent_asset_id=raw.get("parent_asset_id", ""), tags=tuple(tags),
                intended_use=raw.get("intended_use", ""), godot_target=raw.get("godot_target", "4.8"),
                metadata=raw.get("metadata", {}),
            )
        except (KeyError, TypeError) as exc:
            raise ValueError(f"invalid manifest structure: {exc}") from exc
        manifest.validate()
        return manifest
