"""Bridge platform path dispatch (macOS defaults, Windows-ready)."""

from __future__ import annotations

import os
import sys

from steadycolor import bridge


def test_default_paths_macos(monkeypatch) -> None:
    monkeypatch.setattr(sys, "platform", "darwin")
    api, modules, lib = bridge._default_paths()
    assert api.endswith("Developer/Scripting")
    assert modules.endswith("Developer/Scripting/Modules")
    assert lib.endswith("fusionscript.so")


def test_default_paths_windows(monkeypatch) -> None:
    monkeypatch.setattr(sys, "platform", "win32")
    api, modules, lib = bridge._default_paths()
    assert "ProgramData" in api and "Blackmagic Design" in api
    assert modules.endswith("Developer/Scripting/Modules")
    assert lib.endswith("fusionscript.dll")


def test_env_overrides_take_precedence(monkeypatch) -> None:
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setenv("RESOLVE_SCRIPT_API", "/custom/api")
    snapshot = list(sys.path)
    try:
        bridge._ensure_script_paths()
    finally:
        sys.path[:] = snapshot
    assert os.environ["RESOLVE_SCRIPT_API"] == "/custom/api"
