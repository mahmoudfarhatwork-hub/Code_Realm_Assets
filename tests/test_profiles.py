from pathlib import Path

import pytest

from factory.models import AssetKind
from factory.profiles import load_quality_profile


@pytest.mark.parametrize("kind", list(AssetKind))
def test_every_asset_kind_has_a_valid_quality_profile(kind):
    profile = load_quality_profile(kind, Path(__file__).parents[1] / "config/quality_profiles")
    assert abs(sum(profile["weights"].values()) - 100) < 0.01


def test_wrong_profile_kind_is_rejected(tmp_path):
    (tmp_path / "prop.json").write_text('{"kind":"audio","weights":{"a":100}}', encoding="utf-8")
    with pytest.raises(ValueError, match="does not match"):
        load_quality_profile(AssetKind.PROP, tmp_path)
