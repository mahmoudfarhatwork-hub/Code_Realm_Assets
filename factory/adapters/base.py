"""Adapter protocol. Providers must be reviewed before registration/enabling."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True, slots=True)
class AdapterCapabilities:
    name: str
    version: str
    requires_gpu: bool
    supported_kinds: tuple[str, ...]
    license_reviewed: bool = False
    commercial_use_confirmed: bool = False


class GenerationAdapter(Protocol):
    @property
    def capabilities(self) -> AdapterCapabilities: ...

    def generate(self, manifest_path: Path, output_dir: Path, checkpoint_dir: Path) -> Path: ...


def assert_adapter_eligible(adapter: GenerationAdapter) -> None:
    caps = adapter.capabilities
    if (not isinstance(caps.name, str) or not caps.name.strip()
            or not isinstance(caps.version, str) or not caps.version.strip()
            or not isinstance(caps.supported_kinds, tuple) or not caps.supported_kinds
            or any(not isinstance(kind, str) or not kind.strip() for kind in caps.supported_kinds)):
        raise ValueError("adapter must declare valid name, version, and supported asset kinds")
    if not isinstance(caps.requires_gpu, bool):
        raise ValueError("adapter requires_gpu must be a boolean")
    if not isinstance(caps.license_reviewed, bool) or not isinstance(caps.commercial_use_confirmed, bool):
        raise ValueError("adapter license-review declarations must be booleans")
    if not caps.license_reviewed or not caps.commercial_use_confirmed:
        raise PermissionError(f"adapter {caps.name} is blocked until license/commercial-use review")
