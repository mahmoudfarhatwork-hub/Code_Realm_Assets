"""Mandatory quality gates and weighted score calculation."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Mapping
from .models import LicenseStatus


@dataclass(frozen=True, slots=True)
class GateResult:
    name: str
    passed: bool
    detail: str = ""
    mandatory: bool = True


@dataclass(frozen=True, slots=True)
class QualityResult:
    score: float
    gates_passed: bool
    eligible_for_human_review: bool
    failed_gates: tuple[str, ...]
    band: str


def evaluate_quality(scores: Mapping[str, float], weights: Mapping[str, float], gates: list[GateResult],
                     license_status: LicenseStatus, minimum_score_for_review: float = 80.0) -> QualityResult:
    if not weights:
        raise ValueError("quality weights cannot be empty")
    if any(isinstance(weight, bool) or not math.isfinite(float(weight)) or float(weight) < 0
           for weight in weights.values()):
        raise ValueError("quality weights must be finite, non-negative numbers")
    if abs(sum(float(value) for value in weights.values()) - 100.0) > 0.01:
        raise ValueError("quality weights must sum to 100")
    if set(scores) != set(weights):
        raise ValueError("scores must contain exactly the profile dimensions")
    for key, value in scores.items():
        if isinstance(value, bool):
            raise ValueError(f"score out of range for {key}")
        numeric = float(value)
        if not math.isfinite(numeric) or not 0 <= numeric <= 100:
            raise ValueError(f"score out of range for {key}")
    if (isinstance(minimum_score_for_review, bool)
            or not math.isfinite(float(minimum_score_for_review))
            or not 0 <= minimum_score_for_review <= 100):
        raise ValueError("minimum_score_for_review must be between 0 and 100")
    if not isinstance(license_status, LicenseStatus):
        raise ValueError("license_status must be a LicenseStatus")
    if not isinstance(gates, list) or any(not isinstance(gate, GateResult) for gate in gates):
        raise ValueError("gates must be a list of GateResult values")

    score = round(sum(float(scores[k]) * float(weights[k]) for k in weights) / 100.0, 2)
    failed = tuple(g.name for g in gates if g.mandatory and not g.passed)
    license_ok = license_status in (LicenseStatus.VERIFIED, LicenseStatus.ORIGINAL)
    gates_ok = not failed and license_ok
    band = ("excellent" if score >= 95 else "very_strong" if score >= 90 else
            "good" if score >= 80 else "needs_improvement" if score >= 70 else "not_acceptable")
    if not license_ok:
        failed = (*failed, "license_status")
    return QualityResult(score, gates_ok, gates_ok and score >= minimum_score_for_review, failed, band)
