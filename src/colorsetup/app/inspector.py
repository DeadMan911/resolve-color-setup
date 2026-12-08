"""Floating metadata inspector for the selected video file.

A non-modal ``Qt.Tool`` panel (draggable, stays with the app, no taskbar
entry — like the SteadyTakes file-info popup).  Shows what an editor needs to
decide about colour handling, grouped as: file, format, camera, colour state,
detection.  Read-only; a button copies everything as text.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..detect.capture_meta import capture_metadata, codec_details, container_brand
from ..plan import AutocolorRow
from .i18n import t
from .theme import SURFACE, TEXT, TEXT_FAINT

__all__ = ["MetadataInspector", "PANEL_GAP", "Y_SLACK", "compute_position"]

#: Horizontal gap between the anchor window frame and the panel (px).
PANEL_GAP = 12
#: How far the panel may reach beyond the window's vertical range (px).
Y_SLACK = 8


def compute_position(
    window_frame_global: QRect,
    panel_size: QSize,
    anchor_y: int | None,
    screen: QRect,
) -> QPoint:
    """Pure placement geometry for the inspector panel.

    X — flush right of the window frame with a ``PANEL_GAP`` gap; flip to
    the left (same gap) when the panel would overflow ``screen`` (the
    screen the window lives on); a final clamp keeps the panel on that
    screen when neither side fits (tiny screens).
    Y — the panel's centre follows ``anchor_y`` (global Y of the selected
    row), clamped to the window's own vertical range ± ``Y_SLACK`` — never
    to the screen — so the panel always hugs the window; a window shorter
    than the panel gets the panel centred on itself instead.

    ``window_frame_global`` must already be in global coordinates
    (``frameGeometry()`` of a top-level window); no ``mapToGlobal`` —
    that double-offset is what used to throw the panel far away.
    """
    width, height = panel_size.width(), panel_size.height()
    x = window_frame_global.right() + 1 + PANEL_GAP
    if x + width > screen.right() + 1:
        x = window_frame_global.left() - PANEL_GAP - width
    x = max(screen.left(), min(x, screen.right() + 1 - width))

    if anchor_y is None:
        anchor_y = window_frame_global.center().y()
    y = anchor_y - height // 2
    top_limit = window_frame_global.top() - Y_SLACK
    bottom_limit = window_frame_global.bottom() + Y_SLACK - height + 1
    if top_limit <= bottom_limit:
        y = min(max(y, top_limit), bottom_limit)
    else:  # window shorter than the panel: centre the panel on the window
        y = window_frame_global.center().y() - height // 2
    return QPoint(x, y)


_GAMMA_NAMES: dict[str, str] = {
    "s-log3-cine": "S-Log3.Cine",
    "s-log3": "S-Log3",
    "s-log2": "S-Log2",
    "v-log": "V-Log",
    "d-log": "D-Log",
    "d-log-m": "D-Log M",
    "d-log2": "D-Log2",
    "d-cinelike": "D-Cinelike",
    "hlg": "HLG",
    "pq": "PQ",
    "rec709": "Rec.709",
}
_GAMUT_NAMES: dict[str, str] = {
    "s-gamut3-cine": "S-Gamut3.Cine",
    "s-gamut3": "S-Gamut3",
    "s-gamut": "S-Gamut",
    "v-gamut": "V-Gamut",
    "d-gamut": "D-Gamut",
    "d-gamut2": "D-Gamut2",
    "bt2020": "BT.2020",
    "blackmagic-design": "Blackmagic Design",
}
_FORMAT_KEYS: tuple[tuple[str, str], ...] = (
    ("Video Codec", "Кодек"),
    ("Resolution", "Разрешение"),
    ("FPS", "FPS"),
    ("Duration", "Длительность"),
    ("Frames", "Кадров"),
    ("Data Level", "Data Level"),
)
_CAPTURE_KEYS: tuple[tuple[str, str], ...] = (("Camera Aperture", "Апертура"),)
_CAMERA_KEYS: tuple[tuple[str, str], ...] = (
    ("Camera Manufacturer", "Производитель"),
    ("Camera Type", "Модель"),
    ("Camera Firmware", "Прошивка"),
    ("Camera Serial #", "Серийный №"),
)


def pretty_token(token: str | None) -> str | None:
    if not token:
        return None
    return _GAMMA_NAMES.get(token) or _GAMUT_NAMES.get(token) or token


class MetadataInspector(QDialog):
    """Read-only floating panel; call :meth:`show_row` per selected row."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Tool)
        self.setWindowTitle(t("Метаданные файла"))
        self.setMinimumWidth(360)
        self.setMaximumWidth(430)
        # Tool windows on macOS can come up with the native light background;
        # pin the app theme explicitly.
        self.setStyleSheet(
            f"QDialog {{ background: {SURFACE}; color: {TEXT}; }}"
            f"QLabel {{ color: {TEXT}; }}"
            f"QLabel.meta {{ color: {TEXT_FAINT}; }}"
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 12)
        root.setSpacing(8)

        self._title = QLabel("")
        self._title.setProperty("class", "title")
        root.addWidget(self._title)

        self._body = QWidget()
        self._body_layout = QVBoxLayout(self._body)
        self._body_layout.setContentsMargins(0, 0, 0, 0)
        self._body_layout.setSpacing(6)
        root.addWidget(self._body, 1)

        footer = QHBoxLayout()
        footer.addStretch(1)
        copy = QPushButton(t("Копировать всё"))
        copy.setObjectName("undoButton")
        copy.clicked.connect(self._copy_all)
        footer.addWidget(copy)
        close = QPushButton(t("Закрыть"))
        close.setObjectName("undoButton")
        close.clicked.connect(self.close)
        footer.addWidget(close)
        root.addLayout(footer)

        self._sections: list[tuple[str, list[tuple[str, str]]]] = []
        self._plain_text = ""

    # ---- content ----------------------------------------------------------
    def show_row(self, row: AutocolorRow, clip: object | None, path: str) -> None:
        """Populate for a selected table row (clip handle optional)."""

        self._title.setText(row.clip)
        profile = " / ".join(
            x for x in (pretty_token(row.detected_gamma), pretty_token(row.detected_primaries)) if x
        )

        sections: list[tuple[str, list[tuple[str, str]]]] = []

        capture = capture_metadata(path) if path else {}
        capture_rows = [(t(k), v) for k, v in capture.items()]
        prop = _getter(clip)
        if prop is not None:
            for label, value in _pick(prop, _CAPTURE_KEYS):
                capture_rows.append((label, value))
        if capture_rows:
            sections.append((t("СЪЁМКА"), capture_rows))

        format_rows = _pick(prop, _FORMAT_KEYS) if prop is not None else []
        if path:
            details = codec_details(path)
            if details:
                # one row: "10 бит 4:2:0" — depth and chroma belong together
                combined = " ".join(t(v) for v in details.values())
                format_rows.append((t("Битность"), combined))
            container = container_brand(path)
            if container:
                format_rows.append((t("Контейнер"), container))
            bitrate = _avg_bitrate(prop, path)
            if bitrate:
                format_rows.append((t("Битрейт (сред.)"), bitrate))
        if format_rows:
            sections.append((t("ФОРМАТ"), format_rows))
            camera = _pick(prop, _CAMERA_KEYS)
            if camera:
                sections.append((t("КАМЕРА"), camera))

        colour = [
            (t("Текущий ICS"), row.current or t("(не задан)")),
            (t("Определено из файла"), profile or "—"),
        ]
        if row.planned:
            colour.append((t("Действие"), f"{t('записать')} → {row.planned}"))
        elif row.skip_reason:
            colour.append((t("Пропуск"), t(row.skip_reason)))
        sections.append((t("ЦВЕТ"), colour))

        self._sections = sections
        self._rebuild()
        self.adjustSize()

    def _rebuild(self) -> None:
        while self._body_layout.count():
            item = self._body_layout.takeAt(0)
            widget = item.widget() if item is not None else None
            if widget is not None:
                widget.deleteLater()
        parts: list[str] = [self._title.text()]
        for heading, rows in self._sections:
            self._body_layout.addWidget(_section_header(heading))
            parts.append(heading)
            for key, value in rows:
                self._body_layout.addWidget(_pair(key, value))
                parts.append(f"  {key}: {value}")
        self._plain_text = "\n".join(parts)

    def _copy_all(self) -> None:
        QGuiApplication.clipboard().setText(self._plain_text)

    def position_near(self, anchor: QWidget, anchor_y: int | None = None) -> None:
        """Place the panel flush against the anchor window's frame (pure
        geometry in :func:`compute_position`); draggable anywhere after.

        The screen is picked by the window *centre* — never by an edge —
        so multi-display setups cannot mix coordinate spaces, and the
        vertical clamp uses the window's own range, not the screen's.
        Position is set once per selection; user drags are not undone.
        """
        frame = anchor.window().frameGeometry()  # already global for a window
        screen_obj = QGuiApplication.screenAt(frame.center()) or QGuiApplication.primaryScreen()
        screen = screen_obj.availableGeometry() if screen_obj is not None else frame
        self.move(compute_position(frame, self.frameGeometry().size(), anchor_y, screen))


def _avg_bitrate(prop, path: str) -> str | None:  # noqa: ANN001 - getter
    if prop is None:
        return None
    try:
        frames = int(prop("Frames") or 0)
        fps = float(prop("FPS") or 0)
        size = Path(path).stat().st_size
    except (ValueError, TypeError, OSError):
        return None
    if frames <= 0 or fps <= 0:
        return None
    seconds = frames / fps
    mbps = size * 8 / seconds / 1_000_000
    if mbps < 0.1:
        return None
    return f"≈ {mbps:.0f} {t('Мбит/с')}"


def _getter(clip: object | None):
    if clip is None:
        return None
    get = getattr(clip, "get_property", None)
    if not callable(get):
        return None
    return get


def _pick(get, keys) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    for key, label in keys:
        try:
            value = get(key)
        except Exception:  # noqa: BLE001 - mock/absent properties
            value = ""
        if value:
            rows.append((t(label), str(value)))
    return rows


def _section_header(text: str) -> QLabel:
    label = QLabel(text)
    label.setProperty("class", "sectionHeader")
    return label


def _pair(key: str, value: str) -> QWidget:
    row = QWidget()
    layout = QHBoxLayout(row)
    layout.setContentsMargins(12, 0, 0, 0)
    layout.setSpacing(8)
    key_label = QLabel(key)
    key_label.setProperty("class", "meta")
    key_label.setMinimumWidth(110)
    layout.addWidget(key_label)
    value_label = QLabel(value)
    value_label.setProperty("class", "value")
    value_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    value_label.setWordWrap(True)
    layout.addWidget(value_label, 1)
    return row


def _stamp(mtime: float) -> str:
    return datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
