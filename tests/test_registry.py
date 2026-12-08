"""Family catalog + ``enabled_families`` gating semantics."""

from __future__ import annotations

import struct
from pathlib import Path

from colorsetup.detect import Detection, detect
from colorsetup.detect.registry import FAMILIES, FamilyStatus
from colorsetup.mapping import map_detection


def _box(btype: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", len(payload) + 8) + btype + payload


def test_catalog_tiers_and_status() -> None:
    # Proven on live samples 2026-12-08: Sony, Blackmagic (BRAW slate), DJI,
    # Panasonic (P2 XML).
    for fid in ("sony", "bmd", "dji", "panasonic"):
        info = FAMILIES[fid]
        assert info.tier == 1, fid
        assert info.status is FamilyStatus.READY, fid
    for fid in ("canon", "fujifilm"):
        info = FAMILIES[fid]
        assert info.tier == 2
        assert info.status is FamilyStatus.NEEDS_SAMPLE


def test_detect_default_runs_all_families(make_sony_mp4) -> None:
    det = detect(make_sony_mp4())
    assert det.vendor == "Sony"
    assert det.gamma == "s-log3-cine"


def test_detect_family_enabled(make_sony_mp4) -> None:
    det = detect(make_sony_mp4(), enabled_families=frozenset({"sony"}))
    assert det.detected


def test_detect_family_without_detector(make_sony_mp4) -> None:
    det = detect(make_sony_mp4(), enabled_families=frozenset({"canon"}))
    assert not det.detected
    assert det.skip_reason == "поиск профиля выключен (нет активных семейств)"


def test_detect_no_families(make_sony_mp4) -> None:
    det = detect(make_sony_mp4(), enabled_families=frozenset())
    assert not det.detected
    assert "выключен" in (det.skip_reason or "")


def test_detect_plain_file_names_active_families(tmp_path: Path) -> None:
    path = tmp_path / "plain.mp4"
    path.write_bytes(_box(b"ftyp", b"mp42") + _box(b"mdat", b"\x01" * 8))
    det = detect(path)
    assert not det.detected
    assert "активные семейства:" in (det.skip_reason or "")
    assert "Sony" in (det.skip_reason or "")


def test_map_detection_keeps_custom_reason() -> None:
    det = Detection(None, None, None, None, "причина X")
    assert map_detection(det).skip_reason == "причина X"
