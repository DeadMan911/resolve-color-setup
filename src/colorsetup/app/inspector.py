"""Floating metadata inspector for the selected video file.

A non-modal ``Qt.Tool`` panel (draggable, stays with the app, no taskbar
entry — like the SteadyTakes file-info popup).  Shows what an editor needs to
decide about colour handling, grouped as: file, format, camera, colour state,
detection.  Read-only; a button copies everything as text.
"""

from __future__ import annotations

import os
from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..plan import AutocolorRow
from .i18n import t
from .theme import SURFACE, TEXT, TEXT_FAINT

__all__ = ["MetadataInspector", "format_size"]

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
_CAMERA_KEYS: tuple[tuple[str, str], ...] = (
    ("Camera Manufacturer", "Производитель"),
    ("Camera Type", "Модель"),
    ("Camera Firmware", "Прошивка"),
    ("Camera Serial #", "Серийный №"),
)


def format_size(size: int) -> str:
    value = float(size)
    for unit in ("Б", "КБ", "МБ", "ГБ", "ТБ"):
        if value < 1024 or unit == "ТБ":
            return f"{value:.0f} {unit}" if unit == "Б" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} ТБ"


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

        self._badge = QLabel("")
        self._badge.setProperty("class", "meta")
        root.addWidget(self._badge)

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
        self._badge.setText(f"{row.vendor} · {profile}" if row.vendor else t("производитель не определён"))

        sections: list[tuple[str, list[tuple[str, str]]]] = []

        file_rows = [(t("Путь"), path or "—")]
        if path:
            try:
                st = os.stat(path)
                file_rows.append((t("Размер"), format_size(st.st_size)))
                file_rows.append((t("Изменён"), _stamp(st.st_mtime)))
            except OSError:
                pass
        sections.append((t("ФАЙЛ"), file_rows))

        prop = _getter(clip)
        if prop is not None:
            sections.append((t("ФОРМАТ"), _pick(prop, _FORMAT_KEYS)))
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
        parts: list[str] = [self._title.text(), self._badge.text()]
        for heading, rows in self._sections:
            self._body_layout.addWidget(_section_header(heading))
            parts.append(heading)
            for key, value in rows:
                self._body_layout.addWidget(_pair(key, value))
                parts.append(f"  {key}: {value}")
        self._plain_text = "\n".join(parts)

    def _copy_all(self) -> None:
        QGuiApplication.clipboard().setText(self._plain_text)

    def position_near(self, anchor: QWidget) -> None:
        """Place the panel to the right of ``anchor`` (user can drag it anywhere)."""
        geo = anchor.frameGeometry()
        top_right = anchor.mapToGlobal(geo.topRight())
        screen = QGuiApplication.screenAt(top_right) or QGuiApplication.primaryScreen()
        available = screen.availableGeometry() if screen else None
        x = top_right.x() + 12
        y = top_right.y() + 12
        if available is not None:
            width, height = self.frameGeometry().width(), self.frameGeometry().height()
            if x + width > available.right():
                x = max(available.left(), top_right.x() - width - 12)
            if y + height > available.bottom():
                y = max(available.top(), available.bottom() - height - 12)
        self.move(x, y)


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
    return rows or [("—", "—")]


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
