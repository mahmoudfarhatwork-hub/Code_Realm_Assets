import pytest
from factory.storage import preserve_revision


def test_preserve_revision_copies_and_hashes(tmp_path):
    src = tmp_path / "outside.bin"
    src.write_bytes(b"asset-data")
    dest, digest = preserve_revision(tmp_path / "repo", src, "test-asset", 1)
    assert dest.is_file()
    assert dest.read_bytes() == b"asset-data"
    assert len(digest) == 64


def test_existing_revision_is_not_overwritten(tmp_path):
    src = tmp_path / "outside.bin"
    src.write_bytes(b"asset-data")
    preserve_revision(tmp_path / "repo", src, "test-asset", 1)
    with pytest.raises(FileExistsError):
        preserve_revision(tmp_path / "repo", src, "test-asset", 1)
