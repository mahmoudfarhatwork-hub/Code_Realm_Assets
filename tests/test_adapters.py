import subprocess

import pytest

from factory.adapters.base import AdapterCapabilities, assert_adapter_eligible
from factory.adapters.blender import run_blender


class _Adapter:
    def __init__(self, capabilities):
        self.capabilities = capabilities


def test_adapter_is_blocked_until_license_is_reviewed():
    adapter = _Adapter(AdapterCapabilities("demo", "1.0", False, ("prop",)))
    with pytest.raises(PermissionError):
        assert_adapter_eligible(adapter)


def test_adapter_requires_well_formed_capabilities():
    adapter = _Adapter(AdapterCapabilities("", "1.0", False, ("prop",), True, True))
    with pytest.raises(ValueError):
        assert_adapter_eligible(adapter)


def test_blender_runs_with_autoexec_disabled(tmp_path, monkeypatch):
    script = tmp_path / "worker.py"
    script.write_text("# test\n", encoding="utf-8")
    called = {}

    def fake_run(command, **kwargs):
        called["command"] = command
        called["kwargs"] = kwargs
        return subprocess.CompletedProcess(command, 0, "ok", "")

    monkeypatch.setattr("factory.adapters.blender.find_blender", lambda explicit=None: "/bin/blender")
    monkeypatch.setattr("factory.adapters.blender.subprocess.run", fake_run)
    result = run_blender(script, executable="/bin/blender")
    assert result.returncode == 0
    assert "--disable-autoexec" in called["command"]
    assert called["kwargs"]["check"] is True
