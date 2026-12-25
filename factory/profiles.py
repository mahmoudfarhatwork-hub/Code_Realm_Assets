"""Load and validate asset-kind-specific quality profiles."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from .models import AssetKind


def load_quality_profile(kind: AssetKind | str, profiles_dir: str | Path = "config/quality_profiles") -> dict[str, Any]:
    asset_kind = AssetKind(kind)
    path = Path(profiles_dir) / f"{asset_kind.value}.json"
    with path.open("r", encoding="utf-8") as stream:
        profile = json.load(stream)
    if not isinstance(profile, dict) or profile.get("kind") != asset_kind.value:
        raise ValueError(f"quality profile kind does not match: {path}")
    weights = profile.get("weights")
    if not isinstance(weights, dict) or not weights:
        raise ValueError(f"quality profile has no weights: {path}")
    if any(not isinstance(key, str) or not isinstance(value, (int, float)) or isinstance(value, bool)
           or not math.isfinite(float(value)) or value < 0 for key, value in weights.items()):
        raise ValueError(f"quality profile contains invalid weights: {path}")
    if abs(sum(weights.values()) - 100.0) > 0.01:
        raise ValueError(f"quality profile weights must sum to 100: {path}")
    return profile
