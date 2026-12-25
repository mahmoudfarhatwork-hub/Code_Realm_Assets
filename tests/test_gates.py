import pytest
from factory.gates import GateResult, evaluate_quality
from factory.models import LicenseStatus


def test_high_score_does_not_override_failed_mandatory_gate():
    weights = {"geometry": 50, "license": 50}
    scores = {"geometry": 100, "license": 100}
    result = evaluate_quality(scores, weights, [GateResult("godot_import", False)], LicenseStatus.ORIGINAL)
    assert result.score == 100
    assert not result.eligible_for_human_review
    assert result.failed_gates == ("godot_import",)


def test_unclear_license_blocks_even_when_other_gates_pass():
    result = evaluate_quality({"geometry": 90}, {"geometry": 100}, [], LicenseStatus.UNCLEAR)
    assert not result.gates_passed
    assert "license_status" in result.failed_gates


def test_weights_must_sum_to_100():
    with pytest.raises(ValueError):
        evaluate_quality({"x": 1}, {"x": 99}, [], LicenseStatus.ORIGINAL)


def test_score_below_review_threshold_is_not_eligible():
    result = evaluate_quality({"geometry": 79}, {"geometry": 100}, [], LicenseStatus.ORIGINAL)
    assert result.gates_passed
    assert not result.eligible_for_human_review


def test_boolean_weight_and_threshold_are_rejected():
    with pytest.raises(ValueError, match="weights"):
        evaluate_quality({"geometry": 100}, {"geometry": True}, [], LicenseStatus.ORIGINAL)
    with pytest.raises(ValueError, match="minimum_score_for_review"):
        evaluate_quality({"geometry": 100}, {"geometry": 100}, [], LicenseStatus.ORIGINAL, True)
