from pathlib import Path
import json
import subprocess
import zipfile

import pytest

from factory.batch import run_cpu_batch


def _copy_manifests(source_root: Path, target_root: Path) -> list[str]:
    names = ["demo_rock.json", "cpu_bush.json", "cpu_crate.json"]
    destination = target_root / "examples" / "manifests"
    destination.mkdir(parents=True)
    for name in names:
        (destination / name).write_bytes((source_root / "examples" / "manifests" / name).read_bytes())
    return [f"examples/manifests/{name}" for name in names]


def test_batch_continues_after_a_generator_failure_and_archives_everything(tmp_path):
    source_root = Path(__file__).parents[1]
    manifests = _copy_manifests(source_root, tmp_path)
    calls = []

    def fake_run(command, **kwargs):
        calls.append(command)
        failed = any("cpu_bush.json" in str(part) for part in command)
        return subprocess.CompletedProcess(
            command, 2 if failed else 0,
            stdout="generation stdout",
            stderr="simulated failure" if failed else "",
        )

    result = run_cpu_batch(
        tmp_path, manifests, "/fake/blender",
        batch_id="batch-continue-001", capture=False, command_runner=fake_run,
    )

    assert len(calls) == 3
    assert result["passed_count"] == 2
    assert result["failed_count"] == 1
    assert result["success"] is False
    assert result["archive_snapshot"] is not None
    report_path = tmp_path / result["report_file"]
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert [item["status"] for item in report["results"]] == ["passed", "failed", "passed"]
    assert report["continue_after_failure"] is True
    assert report["archive_snapshot_requested"] is True
    with zipfile.ZipFile(tmp_path / result["archive_snapshot"]["output"]) as archive:
        assert result["report_file"] in archive.namelist()
        assert "examples/manifests/cpu_bush.json" in archive.namelist()


def test_batch_records_invalid_manifest_and_still_runs_later_assets(tmp_path):
    source_root = Path(__file__).parents[1]
    manifests = _copy_manifests(source_root, tmp_path)
    invalid = tmp_path / "examples" / "manifests" / "invalid.json"
    invalid.write_text('{"asset_id":"invalid"}', encoding="utf-8")
    calls = []

    def fake_run(command, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")

    order = [manifests[0], "examples/manifests/invalid.json", manifests[1]]
    result = run_cpu_batch(
        tmp_path, order, "/fake/blender",
        batch_id="batch-invalid-001", capture=False, command_runner=fake_run,
    )

    assert len(calls) == 2
    assert result["passed_count"] == 2
    assert result["failed_count"] == 1
    report = json.loads((tmp_path / result["report_file"]).read_text(encoding="utf-8"))
    assert report["results"][1]["status"] == "failed"
    assert report["results"][1]["error"]


def test_batch_does_not_overwrite_an_existing_report(tmp_path):
    source_root = Path(__file__).parents[1]
    manifests = _copy_manifests(source_root, tmp_path)
    report = tmp_path / "reports" / "batches" / "batch-fixed-001.json"
    report.parent.mkdir(parents=True)
    report.write_text("existing", encoding="utf-8")

    with pytest.raises(FileExistsError):
        run_cpu_batch(
            tmp_path, manifests[:1], "/fake/blender",
            batch_id="batch-fixed-001", capture=False,
            command_runner=lambda command, **kwargs: subprocess.CompletedProcess(command, 0, "", ""),
        )
