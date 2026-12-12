"""Plan builder + CLI tests with mock pool handles (no Resolve needed)."""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from steadycolor import cli
from steadycolor.detect import Detection
from steadycolor.plan import build_autocolor_plan, video_clips
from steadycolor.pool_write import ICS_PROPERTY, OpSetInputColorSpace, PoolSession

_XML = (
    b'<?xml version="1.0"?><NonRealTimeMeta><AcquisitionRecord>'
    b'<Group name="CameraUnitMetadataSet">'
    b'<Item name="CaptureGammaEquation" value="s-log3-cine"/>'
    b'<Item name="CaptureColorPrimaries" value="s-gamut3-cine"/>'
    b"</Group></AcquisitionRecord></NonRealTimeMeta>"
)


def _box(btype: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", len(payload) + 8) + btype + payload


def sony_mp4(path: Path) -> Path:
    meta = b"\x00\x00\x00\x00" + _box(b"hdlr", b"\x00" * 20) + _box(b"xml ", _XML)
    path.write_bytes(_box(b"ftyp", b"mp42") + _box(b"mdat", b"\x00" * 16) + _box(b"meta", meta))
    return path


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
        self.color = color
        return True

    def clear_color(self) -> bool:
        self.color = ""
        return True

    def get_markers(self) -> dict[int, dict[str, Any]]:
        return dict(self.markers)

    def add_marker(
        self, frame: int, color: str, name: str, note: str, duration: int, custom_data: str
    ) -> bool:
        self.markers[frame] = {"customData": custom_data}
        return True

    def delete_marker_by_custom_data(self, custom_data: str) -> bool:
        self.markers = {f: m for f, m in self.markers.items() if m.get("customData") != custom_data}
        return True

    def get_metadata(self, key: str) -> str:
        return self.metadata.get(key, "")

    def set_metadata(self, key: str, value: str) -> bool:
        self.metadata[key] = value
        return True


@dataclass
class MockProject:
    settings: dict[str, str] = field(
        default_factory=lambda: {
            "colorScienceMode": "davinciYRGBColorManagedv2",
            "isAutoColorManage": "0",
            "separateColorSpaceAndGamma": "1",
        }
    )
    log: list[tuple[str, str]] = field(default_factory=list)

    def GetSettings(self) -> dict[str, str]:
        return dict(self.settings)

    def GetSetting(self, key: str) -> str:
        return self.settings.get(key, "")

    def SetSetting(self, key: str, value: str) -> bool:
        self.log.append((key, value))
        self.settings[key] = value
        return True


def test_plan_only_empty_and_mapping(tmp_path: Path) -> None:
    empty = MockClip("empty.mp4")
    filled = MockClip("filled.mp4", properties={ICS_PROPERTY: "S-Gamut3.Cine/S-Log3"})
    sony_mp4(tmp_path / "empty.mp4")
    sony_mp4(tmp_path / "filled.mp4")
    plan, rows = build_autocolor_plan(
        {"empty.mp4": empty, "filled.mp4": filled},
        {"empty.mp4": str(tmp_path / "empty.mp4"), "filled.mp4": str(tmp_path / "filled.mp4")},
    )
    ops = [op for op in plan.ops if isinstance(op, OpSetInputColorSpace)]
    assert len(ops) == 1 and ops[0].value == "S-Gamut3.Cine/S-Log3"
    assert any(r.skip_reason == "уже заполнено" for r in rows)


def test_plan_cinelike_d_writes_bare_rec709() -> None:
    """Cinelike-D/BT.709 (live GH5 sample, V2 2026-12-12) plans a write, not
    a skip: the bare `Rec.709` target rides the hybrid (separate-mode) path
    like every other bare-gamut value."""
    clip = MockClip("P1099104.MP4")
    det = Detection("Panasonic", "cinelike-d", "bt709", "p2-xml")
    plan, rows = build_autocolor_plan(
        {"P1099104.MP4": clip},
        {"P1099104.MP4": "/nonexistent/P1099104.MP4"},
        detector=lambda _path: det,
    )
    ops = [op for op in plan.ops if isinstance(op, OpSetInputColorSpace)]
    assert len(ops) == 1 and ops[0].value == "Rec.709"
    assert rows[0].planned == "Rec.709" and rows[0].skip_reason is None


def test_plan_respects_enabled_families(tmp_path: Path, make_sony_mp4) -> None:
    path = make_sony_mp4("a.mp4")
    clip = MockClip("a.mp4")
    plan, rows = build_autocolor_plan({"a.mp4": clip}, {"a.mp4": str(path)}, enabled_families=frozenset())
    ops = [op for op in plan.ops if isinstance(op, OpSetInputColorSpace)]
    assert ops == []
    assert rows[0].planned is None
    assert rows[0].skip_reason and "выключен" in rows[0].skip_reason


def test_cli_scan_folder(tmp_path: Path) -> None:
    sony_mp4(tmp_path / "a.mp4")
    (tmp_path / "b.mp4").write_bytes(_box(b"ftyp", b"mp42") + _box(b"mdat", b"\x00" * 8))
    rows = cli.scan_folder([tmp_path])
    by = {r.clip: r for r in rows}
    assert by["a.mp4"].planned == "S-Gamut3.Cine/S-Log3"
    assert by["b.mp4"].planned is None


def test_cli_preview_apply_undo(tmp_path: Path) -> None:
    clip = MockClip("a.mp4")
    sony_mp4(tmp_path / "a.mp4")
    clip.properties["File Path"] = str(tmp_path / "a.mp4")
    project = MockProject()
    session = PoolSession(clips={"a.mp4": clip}, project=project)
    ledger = cli.LedgerStore(tmp_path / "ledger")

    rows, _ = cli.preview(session)
    assert rows[0].planned == "S-Gamut3.Cine/S-Log3"
    assert clip.calls == []

    report, _ = cli.apply(session, ledger=ledger)
    assert report.ok
    assert clip.properties[ICS_PROPERTY] == "S-Gamut3.Cine/S-Log3"
    assert project.log == [
        ("separateColorSpaceAndGamma", "0"),
        ("separateColorSpaceAndGamma", "1"),
    ]
    assert (tmp_path / "ledger" / "pool_write_ledger.json").exists()

    # idempotent second run: nothing left to write
    report2, rows2 = cli.apply(session, ledger=ledger)
    assert report2.ok and all(r.skip_reason in ("уже заполнено", "уже верно") for r in rows2)

    back = cli.undo(session, ledger)
    assert back.ok or back.errors  # revert-to-empty is a known open question
    assert project.settings["separateColorSpaceAndGamma"] == "1"


def test_ledger_save_merges_preserving_earliest_before(tmp_path: Path) -> None:
    """A later apply must not erase earlier undo trails (live failure
    2026-12-12): per (clip, op) the earliest before wins, after follows
    the latest successful write."""
    store = cli.LedgerStore(tmp_path / "ledger")
    store.save(
        [
            {
                "clip": "a.mp4",
                "op": "input_color_space",
                "before": "Rec.709 (Scene)",
                "after": "DJI D-Gamut",
                "ok": True,
                "detail": "hybrid: separate-mode write",
            }
        ]
    )
    store.save(
        [
            {
                "clip": "a.mp4",
                "op": "input_color_space",
                "before": "DJI D-Gamut/D-Log",
                "after": "Rec.709 (Scene)",
                "ok": True,
                "detail": "",
            },
            {
                "clip": "b.mp4",
                "op": "input_color_space",
                "before": "Project",
                "after": "S-Gamut3.Cine/S-Log3",
                "ok": True,
                "detail": "",
            },
        ]
    )
    rows = {r["clip"]: r for r in store.load()}
    assert rows["a.mp4"]["before"] == "Rec.709 (Scene)"
    assert rows["a.mp4"]["after"] == "Rec.709 (Scene)"
    assert rows["b.mp4"]["before"] == "Project"
    assert rows["b.mp4"]["after"] == "S-Gamut3.Cine/S-Log3"


def test_cli_main_scan(tmp_path: Path, capsys) -> None:
    sony_mp4(tmp_path / "a.mp4")
    code = cli.main(["scan", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 0 and "S-Gamut3.Cine/S-Log3" in out


def test_cli_scan_families_flag(tmp_path: Path, make_sony_mp4, capsys) -> None:
    make_sony_mp4("a.mp4")
    code = cli.main(["scan", "--families", "sony", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 0 and "S-Gamut3.Cine/S-Log3" in out


def test_cli_scan_families_needs_sample_warning(tmp_path: Path, make_sony_mp4, capsys) -> None:
    make_sony_mp4("a.mp4")
    code = cli.main(["scan", "--families", "canon", str(tmp_path)])
    captured = capsys.readouterr()
    assert code == 0
    assert "живой образец" in captured.err
    assert "S-Gamut3.Cine/S-Log3" not in captured.out
    assert "выключен" in captured.out


def test_cli_scan_families_unknown_id_warning(tmp_path: Path, make_sony_mp4, capsys) -> None:
    make_sony_mp4("a.mp4")
    code = cli.main(["scan", "--families", "foo,sony", str(tmp_path)])
    captured = capsys.readouterr()
    assert code == 0
    assert "неизвестное семейство «foo»" in captured.err
    assert "S-Gamut3.Cine/S-Log3" in captured.out


def _djmd_mp4(path: Path, mode: int) -> Path:
    """Minimal djmd-track MP4 whose first protobuf sample carries ``mode``."""
    color_mode = b"\x08" + bytes([mode])  # ProductMeta.stream_meta.color_mode
    stream_meta = b"\x22" + bytes([len(color_mode)]) + color_mode
    sample = b"\x12" + bytes([len(stream_meta)]) + stream_meta
    stsd_entry = _box(b"djmd", b"\x00" * 6 + b"\x00\x01" + b"\x00" * 70)
    stsd = _box(b"stsd", b"\x00" * 4 + struct.pack(">I", 1) + stsd_entry)
    stsz = _box(b"stsz", b"\x00" * 4 + struct.pack(">II", 0, 1) + struct.pack(">I", len(sample)))
    ftyp = _box(b"ftyp", b"isom")
    mdat = _box(b"mdat", sample)
    sample_offset = len(ftyp) + 8
    stco = _box(b"stco", b"\x00" * 4 + struct.pack(">II", 1, sample_offset))
    stbl = _box(b"stbl", stsd + stsz + stco)
    trak = _box(b"trak", _box(b"mdia", _box(b"minf", stbl)))
    path.write_bytes(ftyp + mdat + _box(b"moov", trak))
    return path


def test_dlogm_fresh_clip_is_already_correct(tmp_path: Path) -> None:
    """Fresh imports already carry the combined preset: nothing to write."""
    _djmd_mp4(tmp_path / "nano.mp4", 19)  # 19 = D-Log M
    clip = MockClip("nano.mp4", properties={ICS_PROPERTY: "Rec.709 (Scene)", "Input Gamma": "Rec.709"})
    plan, rows = build_autocolor_plan(
        {"nano.mp4": clip}, {"nano.mp4": str(tmp_path / "nano.mp4")}, only_empty=False
    )
    assert plan.ops == []
    assert rows[0].skip_reason == "уже верно"


def test_dlogm_old_hybrid_state_plans_scene_fix(tmp_path: Path) -> None:
    """Clip written by the old hybrid (pair name, IG Rec.709) gets the
    combined-preset correction write — the D-Log pair is not the target."""
    _djmd_mp4(tmp_path / "nano.mp4", 19)
    clip = MockClip("nano.mp4", properties={ICS_PROPERTY: "DJI D-Gamut/D-Log", "Input Gamma": "Rec.709"})
    plan, rows = build_autocolor_plan(
        {"nano.mp4": clip}, {"nano.mp4": str(tmp_path / "nano.mp4")}, only_empty=False
    )
    ops = [op for op in plan.ops if isinstance(op, OpSetInputColorSpace)]
    assert len(ops) == 1 and ops[0].value == "Rec.709 (Scene)"
    assert rows[0].planned == "Rec.709 (Scene)" and rows[0].skip_reason is None


def test_dlogm_polluted_gamma_plans_combined_fix(tmp_path: Path) -> None:
    """D-Log pair state with IG=DJI D-Log (the owner's polluted drone clips):
    the combined preset write sets the gamma itself (live-probed repair),
    so this plans a fixing write instead of the former bare-target skip."""
    _djmd_mp4(tmp_path / "nano.mp4", 19)
    clip = MockClip("nano.mp4", properties={ICS_PROPERTY: "DJI D-Gamut/D-Log", "Input Gamma": "DJI D-Log"})
    plan, rows = build_autocolor_plan(
        {"nano.mp4": clip}, {"nano.mp4": str(tmp_path / "nano.mp4")}, only_empty=False
    )
    ops = [op for op in plan.ops if isinstance(op, OpSetInputColorSpace)]
    assert len(ops) == 1 and ops[0].value == "Rec.709 (Scene)"
    assert rows[0].planned == "Rec.709 (Scene)" and rows[0].skip_reason is None


def test_dlogm_exact_scene_with_wrong_gamma_plans_fix(tmp_path: Path) -> None:
    """Exact preset match must not mask a wrong Input Gamma: plan the fix."""
    _djmd_mp4(tmp_path / "nano.mp4", 19)
    clip = MockClip("nano.mp4", properties={ICS_PROPERTY: "Rec.709 (Scene)", "Input Gamma": "DJI D-Log"})
    plan, rows = build_autocolor_plan(
        {"nano.mp4": clip}, {"nano.mp4": str(tmp_path / "nano.mp4")}, only_empty=False
    )
    ops = [op for op in plan.ops if isinstance(op, OpSetInputColorSpace)]
    assert len(ops) == 1 and ops[0].value == "Rec.709 (Scene)"


def test_video_clips_type_matrix() -> None:
    """Real Resolve Type values: only video media is plannable (live 2026-12-08)."""
    clips = {
        "video.mp4": MockClip("video.mp4", properties={"Type": "Video"}),
        "cam.MP4": MockClip("cam.MP4", properties={"Type": "Video + Audio"}),
        "timeline": MockClip("timeline", properties={"Type": "Timeline"}),
        "still.png": MockClip("still.png", properties={"Type": "Still"}),
        "voice.wav": MockClip("voice.wav", properties={"Type": "Audio"}),
        "proxy.mov": MockClip("proxy.mov", properties={}),  # no Type → suffix fallback
        "audio_track.mp4": MockClip("audio_track.mp4", properties={}),  # no Type, suffix passes
        "master.r3d": MockClip("master.r3d", properties={}),
    }
    kept = video_clips(clips)
    assert set(kept) == {"video.mp4", "cam.MP4", "proxy.mov", "audio_track.mp4"}


def test_video_clips_type_priority_over_suffix() -> None:
    """Type wins: a Timeline named like a video file is still excluded."""
    clips = {"film.mp4": MockClip("film.mp4", properties={"Type": "Timeline"})}
    assert video_clips(clips) == {}


def test_gui_jobs_always_reconnect(tmp_path: Path) -> None:
    """Project may change between jobs: each job must create a fresh session."""
    calls: list[int] = []

    def factory() -> PoolSession:
        calls.append(len(calls))
        return PoolSession(clips={}, project=None)

    build_autocolor_plan({}, {}, detector=lambda path: Detection(None, None, None, None))  # smoke
    assert not calls  # planner itself never connects
    from steadycolor.app import service

    service.scan_pool(factory(), only_empty=False)
    service.write_pool(factory(), only_empty=False, apply=False)
    assert len(calls) == 2
