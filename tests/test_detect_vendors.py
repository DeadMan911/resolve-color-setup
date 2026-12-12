"""Vendor detectors on synthetic containers (Panasonic P2, DJI, BRAW).

Fixtures mirror the real samples probed on 2026-12-08: the byte layouts come
from live GH7 / Osmo Pocket 3 / Pocket 4P / BRAW files, shrunk to a few KB.
"""

from __future__ import annotations

import struct
from pathlib import Path

from steadycolor.detect import detect
from steadycolor.detect.bmd import BmdRawDetector
from steadycolor.detect.colr import ColrDetector
from steadycolor.detect.dji import DjiDetector
from steadycolor.detect.panasonic import PanasonicP2Detector
from steadycolor.mapping import map_detection

_P2_XML = b"""<?xml version="1.0" encoding="UTF-8"?>
<ClipMain xmlns="urn:schemas-Professional-Plug-in:Semi-Pro:ClipMetadata:v1.0">
  <ClipContent><ClipMetadata><Device><Manufacturer>Panasonic</Manufacturer>
  <ModelName>DC-GH7</ModelName></Device></ClipMetadata></ClipContent>
  <UserArea><AcquisitionMetadata
      xmlns="urn:schemas-Professional-Plug-in:P2:CameraMetadata:v1.2">
    <CameraUnitMetadata>
      <Gamma><CaptureGamma>V-Log</CaptureGamma></Gamma>
      <Gamut><CaptureGamut>V-Gamut</CaptureGamut></Gamut>
    </CameraUnitMetadata>
  </AcquisitionMetadata></UserArea>
</ClipMain>"""


def _box(btype: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", len(payload) + 8) + btype + payload


def _hdlr() -> bytes:
    return _box(b"hdlr", b"\x00" * 8 + b"mdta" + b"\x00" * 12)


def _keys(names: list[str]) -> bytes:
    body = b"".join(struct.pack(">I", 8 + len(name)) + b"mdta" + name.encode() for name in names)
    return _box(b"keys", b"\x00" * 4 + struct.pack(">I", len(names)) + body)


def _ilst(values: list[str]) -> bytes:
    items = []
    for index, value in enumerate(values, start=1):
        data = _box(b"data", struct.pack(">II", 1, 0) + value.encode("latin-1"))
        items.append(struct.pack(">I", len(data) + 8) + struct.pack(">I", index) + data)
    return _box(b"ilst", b"".join(items))


def _quicktime_meta(names: list[str], values: list[str]) -> bytes:
    # QuickTime flavour: no version/flags field in front of the children.
    return _box(b"meta", _hdlr() + _keys(names) + _ilst(values))


# ---- Panasonic ------------------------------------------------------------


def test_panasonic_p2_xml(tmp_path: Path) -> None:
    meta = _box(b"meta", b"\x00" * 4 + _hdlr() + _box(b"xml ", _P2_XML))
    path = tmp_path / "P1020239.MP4"
    path.write_bytes(_box(b"ftyp", b"mp42") + _box(b"mdat", b"\x00" * 32) + meta)

    det = detect(path, enabled_families=frozenset({"panasonic"}))
    assert det.vendor == "Panasonic"
    assert (det.gamma, det.primaries, det.source) == ("v-log", "v-gamut", "p2-xml")


def test_panasonic_ignores_sony_xml(tmp_path: Path) -> None:
    sony = b'<NonRealTimeMeta><Item name="CaptureGammaEquation" value="s-log3-cine"/></NonRealTimeMeta>'
    meta = _box(b"meta", b"\x00" * 4 + _hdlr() + _box(b"xml ", sony))
    path = tmp_path / "sony.mp4"
    path.write_bytes(_box(b"ftyp", b"mp42") + meta)

    assert PanasonicP2Detector().detect(path).detected is False


# ---- DJI ------------------------------------------------------------------


def test_dji_metadata_keys(tmp_path: Path) -> None:
    names = [
        "com.dji.camera.CameraModel",
        "com.dji.camera.CameraSerialNumber",
        "com.dji.camera.ColorGammaSxS",
    ]
    values = ["PP-041", "ANHXP7B002CM9X2", "D-Log"]
    moov = _box(b"moov", _quicktime_meta(names, values))
    path = tmp_path / "DJI_0007_D.MP4"
    path.write_bytes(_box(b"ftyp", b"isom") + _box(b"mdat", b"\x00" * 32) + moov)

    det = detect(path, enabled_families=frozenset({"dji"}))
    assert (det.vendor, det.gamma, det.primaries, det.source) == ("DJI", "d-log", "d-gamut", "dji-meta")


def _djmd_sample(mode: int) -> bytes:
    color_mode = b"\x08" + bytes([mode])  # field 1 varint
    stream_meta = b"\x22" + bytes([len(color_mode)]) + color_mode  # field 4
    return b"\x12" + bytes([len(stream_meta)]) + stream_meta  # ProductMeta field 2


# ---- DJI drone djmd layouts (Mavic 3 Pro / O4P, live samples 2026-12-12) ----


def _pb(field: int, payload: bytes) -> bytes:
    """Protobuf wire bytes for a length-delimited field (fixture scale)."""
    return bytes([(field << 3) | 2, len(payload)]) + payload


def _mavic3pro_sample() -> bytes:
    """Drone schema dvtm_wm261: enum inside stream(2).unit(2).mode(3)."""
    cam_id = b"\x10\x01\x18\x01" + _pb(4, b"Hasselblad L2D-20c") + b"\x2d\x00\x00\x00\x48"
    unit = _pb(1, cam_id) + _pb(2, _pb(1, b"WM261 AC Ver.03") + _pb(2, b"00.04.88.53"))
    unit += _pb(3, b"\x08\x13")  # colour_mode = 19 (D-Log M)
    stream = _pb(1, b"\x1a\x05video") + _pb(2, unit) + _pb(3, b"\x08\x80\x1e\x10\xf0\x10")
    product = _pb(1, b"dvtm_wm261.proto") + _pb(10, b"DJI Mavic3Pro")
    return _pb(1, _pb(1, product)) + _pb(2, stream) + _pb(3, b"\x10\x2a")


def _o4p_sample() -> bytes:
    """Drone schema dvtm_O4P: mode(4) after the lens serial + a bogus
    Osmo-path varint (1) at stream field 4 — regression for the false
    D-Cinelike the Osmo-only parser used to report on live O4P files."""
    cam_id = b"\x10\x01\x18\x01" + _pb(4, b"DJI FC8885") + b"\x2d\x00\x00\x00\x48"
    unit = _pb(1, cam_id) + _pb(2, _pb(1, b" AC Ver.0") + _pb(2, b"10.00.14.46"))
    unit += _pb(3, b"6PRQMAS1B103BU")  # lens serial
    unit += _pb(4, b"\x08\x13")  # colour_mode = 19 (D-Log M)
    unit += b"\x2d\x00\x00\x80\xbf"  # fixed32
    stream = _pb(1, b"\x1a\x05video") + _pb(2, unit) + _pb(3, b"\x08\x80\x1e\x10\xf0\x10")
    stream += _pb(4, b"\x08\x01")  # unrelated varint exactly at the Osmo path
    product = _pb(1, b"dvtm_O4P.proto") + _pb(10, b"DJI O4P")
    return _pb(1, _pb(1, product)) + _pb(2, stream) + _pb(3, b"\x10\x2a")


def _mavic3_no_mode_sample() -> bytes:
    """Mavic 3 (dvtm_wm260): the live unit descriptor carries no colour field."""
    cam_id = b"\x10\x01\x18\x01" + _pb(4, b"Hasselblad L2D-20c") + b"\x2d\x00\x00\x00\x48"
    unit = _pb(1, cam_id) + _pb(2, _pb(1, b"WM260 AC Ver.07") + _pb(2, b"10.00.30.79"))
    stream = _pb(1, b"\x1a\x05video") + _pb(2, unit) + _pb(3, b"\x08\x80\x1e\x10\xf0\x10")
    product = _pb(1, b"dvtm_wm260.proto") + _pb(10, b"DJI Mavic3")
    return _pb(1, _pb(1, product)) + _pb(2, stream) + _pb(3, b"\x10\x2a")


def test_dji_djmd_mavic3pro_unit_layout(tmp_path: Path) -> None:
    path = tmp_path / "DJI_20250921092600_0001_D_AIR.MOV"
    path.write_bytes(_djmd_mp4(_mavic3pro_sample()))

    det = DjiDetector().detect(path)
    assert (det.gamma, det.primaries, det.source) == ("d-log-m", "d-gamut", "dji-djmd")
    assert map_detection(det).target == "Rec.709 (Scene)"


def test_dji_djmd_o4p_unit_layout_ignores_osmo_path(tmp_path: Path) -> None:
    path = tmp_path / "DJI_20250811194757_0004_D.MP4"
    path.write_bytes(_djmd_mp4(_o4p_sample()))

    det = DjiDetector().detect(path)
    # The bogus stream field 4 (value 1) must never win over the unit mode 19.
    assert (det.gamma, det.primaries) == ("d-log-m", "d-gamut")


def test_dji_djmd_mavic3_without_mode_is_undetected(tmp_path: Path) -> None:
    path = tmp_path / "DJI_0901.MOV"
    path.write_bytes(_djmd_mp4(_mavic3_no_mode_sample()))

    assert DjiDetector().detect(path).detected is False


# ---- Sony Cine4 / Panasonic Cinelike-D: detected, never written --------


_CINE4_XML = (
    b'<?xml version="1.0"?><NonRealTimeMeta><AcquisitionRecord>'
    b'<Group name="CameraUnitMetadataSet">'
    b'<Item name="CaptureGammaEquation" value="ex-cine4"/>'
    b'<Item name="CaptureColorPrimaries" value="s-gamut3-cine"/>'
    b"</Group></AcquisitionRecord></NonRealTimeMeta>"
)


def test_sony_cine4_detected_and_skipped(tmp_path: Path) -> None:
    """Live a7S III / a7 IV Cine4 files (2026-12-12): NRT reports the pair,
    Resolve has no exact ICS match for a Cine4 curve with wide primaries —
    the skip reason names both facts instead of a vague "no ICS string"."""
    from steadycolor.detect.sony import SonyNrtDetector

    meta = _box(b"meta", b"\x00\x00\x00\x00" + _box(b"xml ", _CINE4_XML))
    path = tmp_path / "A6912.MP4"
    path.write_bytes(_box(b"ftyp", b"mp42") + _box(b"mdat", b"\x00" * 16) + meta)

    det = SonyNrtDetector().detect(path)
    assert (det.gamma, det.primaries) == ("ex-cine4", "s-gamut3-cine")
    res = map_detection(det)
    assert res.target is None
    reason = res.skip_reason or ""
    assert "Cine4" in reason and "не S-Log" in reason and "S-Gamut3.Cine" in reason
    assert "S-Log3" in reason


_P2_NATURAL_XML = b"""<?xml version="1.0" encoding="UTF-8" standalone="no" ?>
<ClipMain xmlns="urn:schemas-Professional-Plug-in:Semi-Pro:ClipMetadata:v1.0">
  <ClipContent><ClipMetadata><Device><Manufacturer>Panasonic</Manufacturer>
  <ModelName>DC-GH5</ModelName></Device></ClipMetadata></ClipContent>
  <UserArea><AcquisitionMetadata
      xmlns="urn:schemas-Professional-Plug-in:P2:CameraMetadata:v1.2">
    <CameraUnitMetadata>
      <Gamma><CaptureGamma>CINELIKE_D</CaptureGamma></Gamma>
      <Gamut><CaptureGamut>BT.709</CaptureGamut></Gamut>
    </CameraUnitMetadata>
  </AcquisitionMetadata></UserArea>
</ClipMain>"""


def test_panasonic_gh5_natural_cinelike_d_maps_to_rec709(tmp_path: Path) -> None:
    """Live GH5 "Natural" sample (2026-12-12): P2 XML reports Cinelike_D on
    BT.709 — a film-like, non-log gamma per the GH5 manual — which maps to
    the bare Rec.709 color space (live write-probe-proven bare-gamut target)."""
    meta = _box(b"meta", b"\x00\x00\x00\x00" + _box(b"xml ", _P2_NATURAL_XML))
    path = tmp_path / "P1099104.MP4"
    path.write_bytes(_box(b"ftyp", b"mp42") + _box(b"mdat", b"\x00" * 32) + meta)

    det = detect(path, enabled_families=frozenset({"panasonic"}))
    assert (det.vendor, det.gamma, det.primaries) == ("Panasonic", "cinelike-d", "bt709")
    res = map_detection(det)
    assert res.target == "Rec.709" and res.skip_reason is None


def _djmd_mp4(sample: bytes) -> bytes:
    stsd_entry = _box(b"djmd", b"\x00" * 6 + b"\x00\x01" + b"\x00" * 70)
    stsd = _box(b"stsd", b"\x00" * 4 + struct.pack(">I", 1) + stsd_entry)
    stsz = _box(b"stsz", b"\x00" * 4 + struct.pack(">II", 0, 1) + struct.pack(">I", len(sample)))
    stco = _box(b"stco", b"\x00" * 4 + struct.pack(">II", 1, 0))  # patched below
    stbl = _box(b"stbl", stsd + stsz + stco)
    trak = _box(b"trak", _box(b"mdia", _box(b"minf", stbl)))
    ftyp = _box(b"ftyp", b"isom")
    mdat = _box(b"mdat", sample)
    sample_offset = len(ftyp) + 8  # mdat header precedes the payload
    stco = _box(b"stco", b"\x00" * 4 + struct.pack(">II", 1, sample_offset))
    stbl = _box(b"stbl", stsd + stsz + stco)
    trak = _box(b"trak", _box(b"mdia", _box(b"minf", stbl)))
    return ftyp + mdat + _box(b"moov", trak)


def test_dji_djmd_protobuf_color_mode(tmp_path: Path) -> None:
    path = tmp_path / "pocket3.MP4"
    path.write_bytes(_djmd_mp4(_djmd_sample(19)))  # 19 = D-Log M

    det = DjiDetector().detect(path)
    assert (det.gamma, det.primaries, det.source) == ("d-log-m", "d-gamut", "dji-djmd")


def test_dji_truncated_stsz_table_is_ignored(tmp_path: Path) -> None:
    sample = _djmd_sample(19)
    stsd_entry = _box(b"djmd", b"\x00" * 6 + b"\x00\x01" + b"\x00" * 70)
    stsd = _box(b"stsd", b"\x00" * 4 + struct.pack(">I", 1) + stsd_entry)
    # Declares 3 samples but carries only 2 bytes of the size table.
    stsz = _box(b"stsz", b"\x00" * 4 + struct.pack(">II", 0, 3) + b"\x00\x00")
    ftyp = _box(b"ftyp", b"isom")
    mdat = _box(b"mdat", sample)
    stco = _box(b"stco", b"\x00" * 4 + struct.pack(">II", 1, len(ftyp) + 8))
    stbl = _box(b"stbl", stsd + stsz + stco)
    trak = _box(b"trak", _box(b"mdia", _box(b"minf", stbl)))
    path = tmp_path / "truncated.MP4"
    path.write_bytes(ftyp + mdat + _box(b"moov", trak))

    assert DjiDetector().detect(path).detected is False
    assert detect(path, enabled_families=frozenset({"dji"})).detected is False


def test_dji_plain_mp4_is_not_detected(tmp_path: Path) -> None:
    path = tmp_path / "plain.mp4"
    path.write_bytes(_box(b"ftyp", b"isom") + _box(b"mdat", b"\x01" * 16))
    assert DjiDetector().detect(path).detected is False


# ---- Blackmagic RAW -------------------------------------------------------


def _braw(names: list[str], values: list[str]) -> bytes:
    meta = _quicktime_meta(names, values)
    return _box(b"wide", b"") + _box(b"mdat", b"\x00" * 4096) + _box(b"moov", meta)


def test_braw_slate_detected(tmp_path: Path) -> None:
    path = tmp_path / "A047_08271058_C001.braw"
    path.write_bytes(
        _braw(
            ["camera_type", "viewing_bmdgen", "viewing_gamma", "viewing_gamut", "manufacturer"],
            [
                "Blackmagic Pocket Cinema Camera 4K",
                "\x00\x05",
                "Blackmagic Design Film",
                "Blackmagic Design",
                "Blackmagic Design",
            ],
        )
    )

    det = BmdRawDetector().detect(path)
    assert det.vendor == "Blackmagic"
    assert det.gamma == "bmd-film-gen5"
    assert det.primaries == "blackmagic-design"
    assert det.note == "Blackmagic Design Film Gen 5"


def test_braw_mp4_without_slate_is_not_detected(tmp_path: Path) -> None:
    path = tmp_path / "clip.mp4"
    path.write_bytes(_box(b"ftyp", b"isom") + _box(b"mdat", b"\x00" * 16))
    assert BmdRawDetector().detect(path).detected is False


# ---- colr/CICP (spec-derived, no live sample — mappings never write) ------


def _mov(colr: bytes | None) -> bytes:
    avc1 = _box(b"avc1", b"\x00" * 78 + (colr if colr else b""))
    stsd = _box(b"stsd", b"\x00" * 4 + struct.pack(">I", 1) + avc1)
    stbl = _box(b"stbl", stsd)
    trak = _box(b"trak", _box(b"mdia", _box(b"minf", stbl)))
    return _box(b"ftyp", b"qt  ") + _box(b"mdat", b"\x00" * 16) + _box(b"moov", trak)


def test_colr_standard_rec709_is_detected_and_left_alone(tmp_path: Path) -> None:
    path = tmp_path / "ninja.mov"
    path.write_bytes(_mov(_box(b"colr", b"nclc" + struct.pack(">HHH", 1, 1, 1) + b"\x00\x00")))
    det = ColrDetector().detect(path)
    assert (det.vendor, det.gamma, det.primaries, det.source) == ("colr/CICP", "rec709", "rec709", "colr")
    res = map_detection(det)
    assert res.target is None and "стандартный" in (res.skip_reason or "")


def test_colr_bt2020_hlg_skips_with_explicit_reason(tmp_path: Path) -> None:
    path = tmp_path / "iphone.mov"
    path.write_bytes(_mov(_box(b"colr", b"nclx" + struct.pack(">HHH", 9, 18, 0) + b"\x01")))
    det = ColrDetector().detect(path)
    assert (det.gamma, det.primaries) == ("hlg", "bt2020")
    res = map_detection(det)
    assert res.target is None and "HLG" in (res.skip_reason or "")


def test_colr_pq_skips_unverified(tmp_path: Path) -> None:
    path = tmp_path / "pq.mov"
    path.write_bytes(_mov(_box(b"colr", b"nclx" + struct.pack(">HHH", 9, 16, 0) + b"\x01")))
    res = map_detection(ColrDetector().detect(path))
    assert res.target is None and "colr/CICP" in (res.skip_reason or "")


def test_mov_without_colr_is_ignored(tmp_path: Path) -> None:
    path = tmp_path / "plain.mov"
    path.write_bytes(_mov(None))
    assert ColrDetector().detect(path).detected is False


def test_unknown_colr_codes_are_not_guessed(tmp_path: Path) -> None:
    path = tmp_path / "weird.mov"
    path.write_bytes(_mov(_box(b"colr", b"nclx" + struct.pack(">HHH", 11, 22, 0) + b"\x01")))
    assert ColrDetector().detect(path).detected is False


def test_codec_details_hvcc_bit_depth_and_chroma(tmp_path: Path) -> None:
    """ISO 14496-15 config record: chromaFormat=1 (4:2:0), depth 10 (live-verified)."""
    # ISO 14496-15 HEVCDecoderConfigurationRecord: profile_idc=34 (Main10),
    # level 150, chromaFormat=1 (4:2:0), bitDepthLumaMinus8=2 (10 bits).
    hvc_body = (
        bytes([0x01, 0x22])
        + b"\x20\x00\x00\x00"  # profile compatibility
        + b"\x00" * 6  # constraint flags
        + bytes([0x96])  # level 150
        + b"\xf0\x00"  # min spatial segmentation
        + b"\xfc"  # parallelism type
        + bytes([0xFD])  # chromaFormat = 1 → 4:2:0
        + bytes([0xFA])  # bitDepthLumaMinus8 = 2 → 10 bits
        + bytes([0xFA])  # bitDepthChromaMinus8 = 2
        + b"\x00\x00"  # avg frame rate
        + b"\x0f\x03"  # flags + numOfArrays
    )
    hvc = _box(b"hvcC", hvc_body)
    hvc1 = _box(b"hvc1", b"\x00" * 78 + hvc)
    stsd = _box(b"stsd", b"\x00" * 4 + struct.pack(">I", 1) + hvc1)
    stbl = _box(b"stbl", stsd)
    mdia = _box(b"mdia", _box(b"hdlr", b"\x00" * 8 + b"vide" + b"\x00" * 12) + _box(b"minf", stbl))
    trak = _box(b"trak", mdia)
    path = tmp_path / "dji.mov"
    path.write_bytes(_box(b"ftyp", b"isom") + _box(b"mdat", b"\x00" * 16) + _box(b"moov", trak))

    from steadycolor.detect.capture_meta import codec_details, container_brand

    assert codec_details(path) == {"Битность": "10 бит", "Субдискретизация": "4:2:0"}
    assert container_brand(path) == "MP4"


def test_codec_details_ignores_audio_tracks(tmp_path: Path) -> None:
    """An audio-only mov (hdlr soun) yields nothing — no hvcC guessing."""
    mp4a = _box(b"mp4a", b"\x00" * 78 + _box(b"hvcC", bytes(24)))
    stsd = _box(b"stsd", b"\x00" * 4 + struct.pack(">I", 1) + mp4a)
    stbl = _box(b"stbl", stsd)
    mdia = _box(b"mdia", _box(b"minf", _box(b"hdlr", b"\x00" * 8 + b"soun" + b"\x00" * 12) + stbl))
    trak = _box(b"trak", mdia)
    path = tmp_path / "audio.mov"
    path.write_bytes(_box(b"ftyp", b"isom") + _box(b"moov", trak))

    from steadycolor.detect.capture_meta import codec_details

    assert codec_details(path) == {}


def test_vendor_detection_wins_over_generic_colr(tmp_path: Path) -> None:
    """P1 regression (qwen4-max gate): a file carrying BOTH DJI keys and a
    Rec.709 colr tag must resolve via the vendor detector, not the generic
    one — colr is registered last and must not mask proven vendors."""
    names = ["com.dji.camera.CameraModel", "com.dji.camera.ColorGammaSxS"]
    values = ["PP-041", "D-Log"]
    key_entries = b"".join(struct.pack(">I", 8 + len(n)) + b"mdta" + n.encode() for n in names)
    keys = _box(b"keys", b"\x00" * 4 + struct.pack(">I", len(names)) + key_entries)
    items = b""
    for index, value in enumerate(values, start=1):
        data = _box(b"data", struct.pack(">II", 1, 0) + value.encode())
        items += struct.pack(">I", len(data) + 8) + struct.pack(">I", index) + data
    ilst = _box(b"ilst", items)
    meta = _box(b"meta", _box(b"hdlr", b"\x00" * 8 + b"mdta" + b"\x00" * 12) + keys + ilst)

    colr = _box(b"colr", b"nclc" + struct.pack(">HHH", 1, 1, 1) + b"\x00\x00")
    hvc1 = _box(b"hvc1", b"\x00" * 78 + colr)
    stsd = _box(b"stsd", b"\x00" * 4 + struct.pack(">I", 1) + hvc1)
    stbl = _box(b"stbl", stsd)
    mdia = _box(b"mdia", _box(b"hdlr", b"\x00" * 8 + b"vide" + b"\x00" * 12) + _box(b"minf", stbl))
    video_trak = _box(b"trak", mdia)

    path = tmp_path / "both.mov"
    moov = _box(b"moov", video_trak + _box(b"udta", meta))
    path.write_bytes(_box(b"ftyp", b"isom") + _box(b"mdat", b"\x00" * 16) + moov)

    det = detect(path, enabled_families=frozenset({"dji", "colr"}))
    assert (det.vendor, det.gamma, det.primaries) == ("DJI", "d-log", "d-gamut"), (
        "generic colr must not mask proven vendor detections"
    )
