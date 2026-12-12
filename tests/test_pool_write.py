"""Tests for the pool write layer: dry-run, ledger, mode-switch, guard, revert."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest

from steadycolor.pool_write import (
    GUARDED_COLOR_SCIENCE,
    ICS_PROPERTY,
    OpAddMarker,
    OpClearColor,
    OpSetColor,
    OpSetInputColorSpace,
    OpSetMetadata,
    PoolSession,
    PoolWriteGuardError,
    build_plan,
    execute_plan,
    revert_ledger,
)


@dataclass
class MockClip:
    name: str
    properties: dict[str, str] = field(default_factory=dict)
    color: str = ""
    metadata: dict[str, str] = field(default_factory=dict)
    markers: dict[int, dict[str, Any]] = field(default_factory=dict)
    calls: list[str] = field(default_factory=list)

    def get_property(self, key: str) -> str:
        return self.properties.get(key, "")

    def set_property(self, key: str, value: str) -> bool:
        self.calls.append(f"set:{key}={value}")
        self.properties[key] = value
        return True

    def get_color(self) -> str:
        return self.color

    def set_color(self, color: str) -> bool:
        self.calls.append(f"color={color}")
        self.color = color
        return True

    def clear_color(self) -> bool:
        self.calls.append("color-clear")
        self.color = ""
        return True

    def get_markers(self) -> dict[int, dict[str, Any]]:
        return dict(self.markers)

    def add_marker(
        self, frame: int, color: str, name: str, note: str, duration: int, custom_data: str
    ) -> bool:
        self.calls.append(f"marker@{frame}:{custom_data}")
        self.markers[frame] = {
            "color": color,
            "name": name,
            "note": note,
            "customData": custom_data,
        }
        return True

    def delete_marker_by_custom_data(self, custom_data: str) -> bool:
        self.calls.append(f"marker-del:{custom_data}")
        self.markers = {f: m for f, m in self.markers.items() if m.get("customData") != custom_data}
        return True

    def get_metadata(self, key: str) -> str:
        return self.metadata.get(key, "")

    def set_metadata(self, key: str, value: str) -> bool:
        self.calls.append(f"meta:{key}={value}")
        self.metadata[key] = value
        return True


@dataclass
class MockProject:
    settings: dict[str, str] = field(
        default_factory=lambda: {
            "colorScienceMode": GUARDED_COLOR_SCIENCE,
            "isAutoColorManage": "0",
            "separateColorSpaceAndGamma": "1",
        }
    )
    setting_log: list[tuple[str, str]] = field(default_factory=list)

    def GetSettings(self) -> dict[str, str]:
        return dict(self.settings)

    def GetSetting(self, key: str) -> str:
        return self.settings.get(key, "")

    def SetSetting(self, key: str, value: str) -> bool:
        self.setting_log.append((key, value))
        self.settings[key] = value
        return True


def _session(*clips: MockClip, project: Any = None) -> PoolSession:
    return PoolSession(clips={c.name: c for c in clips}, project=project)


@dataclass
class FlakySwitchProject(MockProject):
    """SetSetting fails for configured (key, value) pairs — simulates live API refusals."""

    fail_on: set[tuple[str, str]] = field(default_factory=set)

    def SetSetting(self, key: str, value: str) -> bool:
        if (key, value) in self.fail_on:
            self.setting_log.append((key, value))
            return False
        return super().SetSetting(key, value)


@dataclass
class FailingWriteClip(MockClip):
    """set_property always refuses — simulates a rejected ICS write."""

    def set_property(self, key: str, value: str) -> bool:
        self.calls.append(f"set:{key}={value}")
        return False


def _ics_ledger(clip: str, before: str, after: str) -> list[dict[str, Any]]:
    return [
        {"clip": clip, "op": "input_color_space", "before": before, "after": after, "ok": True, "detail": ""}
    ]


def test_dry_run_touches_nothing() -> None:
    clip = MockClip("a.mp4")
    plan = build_plan([OpSetColor("a.mp4", "Green"), OpSetInputColorSpace("a.mp4", "S-Gamut3.Cine/S-Log3")])
    report = execute_plan(_session(clip, project=MockProject()), plan, apply=False)
    assert report.applied is False
    assert clip.calls == []
    assert len(report.ledger) == 2


def test_apply_writes_and_ledger() -> None:
    clip = MockClip("a.mp4", color="")
    project = MockProject()
    plan = build_plan([OpSetColor("a.mp4", "Green"), OpSetMetadata("a.mp4", "Keywords", "ST/Green")])
    report = execute_plan(_session(clip, project=project), plan, apply=True)
    assert report.ok
    assert clip.color == "Green"
    assert clip.metadata["Keywords"] == "ST/Green"
    assert [row.op for row in report.ledger] == ["set_color", "metadata:Keywords"]
    assert project.setting_log == []  # no ICS ops -> no mode switch


def test_ics_ops_use_mode_switch_and_restore() -> None:
    clip = MockClip("a.mp4")
    project = MockProject()
    plan = build_plan([OpSetInputColorSpace("a.mp4", "S-Gamut3.Cine/S-Log3")])
    report = execute_plan(_session(clip, project=project), plan, apply=True)
    assert report.ok
    assert clip.properties["Input Color Space"] == "S-Gamut3.Cine/S-Log3"
    assert project.setting_log == [
        ("separateColorSpaceAndGamma", "0"),
        ("separateColorSpaceAndGamma", "1"),
    ]
    assert project.settings["separateColorSpaceAndGamma"] == "1"


def test_guard_refuses_aces() -> None:
    clip = MockClip("a.mp4")
    project = MockProject()
    project.settings["colorScienceMode"] = "aces"
    plan = build_plan([OpSetColor("a.mp4", "Green")])
    report = execute_plan(_session(clip, project=project), plan, apply=True)
    assert report.guard_error is not None
    assert clip.calls == []
    with pytest.raises(PoolWriteGuardError):
        _session(clip, project=project).assert_guard()


def test_revert_restores_color_and_metadata() -> None:
    clip = MockClip("a.mp4", color="Blue", metadata={"Keywords": "mine"})
    project = MockProject()
    plan = build_plan([OpSetColor("a.mp4", "Green"), OpSetMetadata("a.mp4", "Keywords", "mine; ST/Green")])
    report = execute_plan(_session(clip, project=project), plan, apply=True)
    back = revert_ledger(_session(clip, project=project), report.ledger_dicts())
    assert back.ok
    assert clip.color == "Blue"
    assert clip.metadata["Keywords"] == "mine"


def test_missing_clip_is_error_not_crash() -> None:
    clip = MockClip("a.mp4")
    plan = build_plan([OpSetColor("ghost.mp4", "Green"), OpClearColor("a.mp4")])
    report = execute_plan(_session(clip, project=MockProject()), plan, apply=True)
    assert not report.ok
    assert any("ghost.mp4" in e for e in report.errors)
    assert clip.color == ""


def test_marker_ops_roundtrip() -> None:
    clip = MockClip("a.mp4")
    op = OpAddMarker("a.mp4", 10, "Yellow", "ST unstable", "note", 25, "STPOOL_v1_0")
    report = execute_plan(_session(clip, project=MockProject()), build_plan([op]), apply=True)
    assert report.ok
    assert 10 in clip.markers
    back = revert_ledger(_session(clip, project=MockProject()), report.ledger_dicts())
    assert back.ok
    assert clip.markers == {}


def test_revert_ics_switch_failure_is_loud() -> None:
    """Committee 2026-12-08: a failed mode switch used to revert silently."""
    clip = MockClip("a.mp4", properties={"Input Color Space": "S-Gamut3.Cine/S-Log3"})
    project = FlakySwitchProject()
    project.fail_on.add(("separateColorSpaceAndGamma", "0"))
    report = revert_ledger(
        _session(clip, project=project), _ics_ledger("a.mp4", "S-Gamut3/S-Log3", "S-Gamut3.Cine/S-Log3")
    )
    assert not report.ok
    assert any("переключение режима не удалось" in e for e in report.errors)
    assert clip.calls == []  # the write itself was never attempted
    assert project.settings["separateColorSpaceAndGamma"] == "1"  # nothing to restore


def test_revert_ics_write_failure_is_loud() -> None:
    clip = FailingWriteClip("a.mp4")
    project = MockProject()
    report = revert_ledger(
        _session(clip, project=project), _ics_ledger("a.mp4", "S-Gamut3/S-Log3", "S-Gamut3.Cine/S-Log3")
    )
    assert not report.ok
    assert any("запись не удалась" in e for e in report.errors)
    assert project.settings["separateColorSpaceAndGamma"] == "1"  # switch restored


def test_revert_ics_restore_failure_sets_guard_error() -> None:
    """Committee 2026-12-08: revert ignored a failed mode restore (unlike execute_plan)."""
    clip = MockClip("a.mp4", properties={"Input Color Space": "S-Gamut3.Cine/S-Log3"})
    project = FlakySwitchProject()
    project.fail_on.add(("separateColorSpaceAndGamma", "1"))
    report = revert_ledger(
        _session(clip, project=project), _ics_ledger("a.mp4", "S-Gamut3/S-Log3", "S-Gamut3.Cine/S-Log3")
    )
    assert report.errors == []  # the revert itself succeeded
    assert clip.properties["Input Color Space"] == "S-Gamut3/S-Log3"
    assert report.guard_error is not None and "режиме 0" in report.guard_error
    assert project.settings["separateColorSpaceAndGamma"] == "0"  # stuck, as the warning says


def test_revert_ics_project_default_is_reported_not_attempted() -> None:
    """Resolve 21.2.1 cannot write the inherit-from-project value back (live, 2026-12-08)."""
    clip = MockClip("a.mp4", properties={"Input Color Space": "S-Gamut3.Cine/S-Log3"})
    project = MockProject()
    report = revert_ledger(
        _session(clip, project=project), _ics_ledger("a.mp4", "Project", "S-Gamut3.Cine/S-Log3")
    )
    assert not report.ok
    assert any("«Project»" in e and "вернуть нельзя" in e for e in report.errors)
    assert clip.calls == []  # no doomed write is attempted
    assert project.settings["separateColorSpaceAndGamma"] == "1"
    assert report.ledger[0].detail == "Project не пишется через API"


@dataclass
class ModeRecordingClip(MockClip):
    """Records the project's separate-mode value at each ICS write."""

    project: Any = None  # type: ignore[assignment]

    def set_property(self, key: str, value: str) -> bool:
        mode = self.project.GetSetting("separateColorSpaceAndGamma") if self.project else "?"
        self.calls.append(f"set:{key}={value}@mode{mode}")
        self.properties[key] = value
        return True


def test_hybrid_ics_write_uses_separate_mode() -> None:
    """Bare-gamut ICS (DJI D-Log M hybrid) is accepted only in separate mode."""
    project = MockProject()  # starts at separateColorSpaceAndGamma=1
    clip = ModeRecordingClip(
        "dlogm.mp4", properties={"Input Color Space": "Rec.709 (Scene)"}, project=project
    )
    plan = build_plan([OpSetInputColorSpace("dlogm.mp4", "DJI D-Gamut")])
    report = execute_plan(_session(clip, project=project), plan, apply=True)
    assert report.ok and report.errors == []
    assert clip.calls == ["set:Input Color Space=DJI D-Gamut@mode1"]  # no mode switch needed
    assert project.settings["separateColorSpaceAndGamma"] == "1"
    assert report.ledger[0].detail == "hybrid: separate-mode write"


def test_hybrid_ics_write_switches_mode_from_combined() -> None:
    project = MockProject()
    project.settings["separateColorSpaceAndGamma"] = "0"
    clip = ModeRecordingClip(
        "dlogm.mp4", properties={"Input Color Space": "Rec.709 (Scene)"}, project=project
    )
    plan = build_plan([OpSetInputColorSpace("dlogm.mp4", "DJI D-Gamut")])
    report = execute_plan(_session(clip, project=project), plan, apply=True)
    assert report.ok and report.errors == []
    assert clip.calls == ["set:Input Color Space=DJI D-Gamut@mode1"]
    assert project.settings["separateColorSpaceAndGamma"] == "0"  # restored


def test_pair_ics_write_uses_combined_mode() -> None:
    project = MockProject()
    clip = ModeRecordingClip("a.mp4", properties={"Input Color Space": "Rec.709 (Scene)"}, project=project)
    plan = build_plan([OpSetInputColorSpace("a.mp4", "DJI D-Gamut/D-Log")])
    report = execute_plan(_session(clip, project=project), plan, apply=True)
    assert report.ok and report.errors == []
    assert clip.calls == ["set:Input Color Space=DJI D-Gamut/D-Log@mode0"]
    assert project.settings["separateColorSpaceAndGamma"] == "1"  # restored


def test_hybrid_ics_write_failure_is_loud() -> None:
    clip = FailingWriteClip("dlogm.mp4")
    report = execute_plan(
        _session(clip, project=MockProject()),
        build_plan([OpSetInputColorSpace("dlogm.mp4", "DJI D-Gamut")]),
        apply=True,
    )
    assert not report.ok
    assert any("гибридную запись" in e for e in report.errors)


def test_combined_preset_write_uses_combined_mode() -> None:
    """COMBINED_PRESETS values ride the pair protocol despite having no "/"
    (live probe 2026-12-12: combined "Rec.709 (Scene)" write repairs IG)."""
    project = MockProject()  # separateColorSpaceAndGamma=1
    clip = ModeRecordingClip(
        "dlogm.mp4", properties={"Input Color Space": "DJI D-Gamut/D-Log"}, project=project
    )
    plan = build_plan([OpSetInputColorSpace("dlogm.mp4", "Rec.709 (Scene)")])
    report = execute_plan(_session(clip, project=project), plan, apply=True)
    assert report.ok and report.errors == []
    assert clip.calls == ["set:Input Color Space=Rec.709 (Scene)@mode0"]
    assert project.settings["separateColorSpaceAndGamma"] == "1"  # restored


def test_revert_bare_before_uses_separate_mode() -> None:
    """Reverting to a bare-gamut before-value must write in separate mode,
    not combined (Resolve rejects bare writes in combined mode)."""
    project = MockProject()  # starts separate; no switch expected
    clip = ModeRecordingClip(
        "dlogm.mp4", properties={"Input Color Space": "Rec.709 (Scene)"}, project=project
    )
    report = revert_ledger(
        _session(clip, project=project), _ics_ledger("dlogm.mp4", "DJI D-Gamut", "Rec.709 (Scene)")
    )
    assert report.ok
    assert clip.calls == ["set:Input Color Space=DJI D-Gamut@mode1"]
    assert project.setting_log == []
    assert clip.properties["Input Color Space"] == "DJI D-Gamut"


def test_revert_bare_before_switches_from_combined() -> None:
    project = MockProject()
    project.settings["separateColorSpaceAndGamma"] = "0"
    clip = ModeRecordingClip(
        "dlogm.mp4", properties={"Input Color Space": "Rec.709 (Scene)"}, project=project
    )
    report = revert_ledger(
        _session(clip, project=project), _ics_ledger("dlogm.mp4", "DJI D-Gamut", "Rec.709 (Scene)")
    )
    assert report.ok
    assert clip.calls == ["set:Input Color Space=DJI D-Gamut@mode1"]
    assert project.setting_log == [
        ("separateColorSpaceAndGamma", "1"),
        ("separateColorSpaceAndGamma", "0"),
    ]
    assert project.settings["separateColorSpaceAndGamma"] == "0"  # restored


def test_revert_combined_preset_before_uses_combined_mode() -> None:
    """A "Rec.709 (Scene)" before-value reverts via the combined protocol."""
    project = MockProject()
    clip = ModeRecordingClip(
        "dlogm.mp4", properties={"Input Color Space": "DJI D-Gamut/D-Log"}, project=project
    )
    report = revert_ledger(
        _session(clip, project=project), _ics_ledger("dlogm.mp4", "Rec.709 (Scene)", "DJI D-Gamut/D-Log")
    )
    assert report.ok
    assert clip.calls == ["set:Input Color Space=Rec.709 (Scene)@mode0"]
    assert project.settings["separateColorSpaceAndGamma"] == "1"  # restored


def test_partial_success_reports_has_writes() -> None:
    """One rejected write must not discard the ledger of the successful ones."""
    good = MockClip("good.mp4")
    bad = FailingWriteClip("bad.mp4")
    plan = build_plan(
        [
            OpSetInputColorSpace("good.mp4", "S-Gamut3.Cine/S-Log3"),
            OpSetInputColorSpace("bad.mp4", "S-Gamut3.Cine/S-Log3"),
        ]
    )
    report = execute_plan(_session(good, bad, project=MockProject()), plan, apply=True)
    assert report.ok is False
    assert report.has_writes is True
    assert good.properties[ICS_PROPERTY] == "S-Gamut3.Cine/S-Log3"
    assert ICS_PROPERTY not in bad.properties


def test_revert_refuses_non_guarded_project() -> None:
    clip = MockClip("a.mp4", properties={ICS_PROPERTY: "S-Gamut3.Cine/S-Log3"})
    project = MockProject()
    project.settings["colorScienceMode"] = "aces"
    report = revert_ledger(_session(clip, project=project), _ics_ledger("a.mp4", "", "S-Gamut3.Cine/S-Log3"))
    assert report.applied is False
    assert report.guard_error
    assert clip.calls == []
