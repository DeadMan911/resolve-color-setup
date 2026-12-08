"""Offscreen renders of the proposed ColorSetup v0.1 GUI (mockup v3).

Design artifact only: no live Resolve, no writes.  Visual contract is
docs/ARCHITECTURE.md §4 (Paseo dark, one page: options card + preview table
+ status bar), extended with a camera-family registry group (owner request
2026-12-08).  Rendered with QT_QPA_PLATFORM=offscreen and saved to
docs/mockups/settings_mockup_v3_<state>.png.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QColor  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedLayout,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from colorsetup.app.theme import SUCCESS, TEXT_FAINT, TEXT_MUTED, apply_theme  # noqa: E402

WINDOW_SIZE = (1100, 680)

# (label, checked, enabled, hint) — mirrors the planned detect/registry.py:
# sony=READY; bmd=T1 in development; the rest=T2 blocked on a live sample.
FAMILIES: list[tuple[str, bool, bool, str]] = [
    ("Sony", True, True, "готов · NRT XML"),
    ("Blackmagic", False, False, "colr — в разработке (T1)"),
    ("DJI", False, False, "нужен живой образец (T2)"),
    ("Canon", False, False, "нужен живой образец (T2)"),
    ("Panasonic", False, False, "нужен живой образец (T2)"),
    ("Fujifilm", False, False, "нужен живой образец (T2)"),
]

TABLE_HEADERS = ["Клип", "Текущий ICS", "Гамма · Гамут", "План / Причина"]

# (clip, current, detect, outcome, kind) for the scanned state.
SCAN_ROWS: list[tuple[str, str, str, str, str]] = [
    (
        "A007C003_260101_R1EC.mp4",
        "",
        "Sony · s-log3-cine / s-gamut3-cine",
        "S-Gamut3.Cine/S-Log3",
        "plan",
    ),
    (
        "A007C004_260101_R1EC.mp4",
        "S-Gamut3.Cine/S-Log3",
        "Sony · s-log3-cine / s-gamut3-cine",
        "уже выставлено",
        "skip",
    ),
    (
        "A007C009_260101_R1EC.mp4",
        "",
        "Sony · rec709 / rec709",
        "стандартный профиль — не трогаем",
        "skip",
    ),
    (
        "DJI_0412.MP4",
        "",
        "DJI · —",
        "семейство «DJI» выключено",
        "skip",
    ),
    (
        "C0001.MXF",
        "",
        "—",
        "профиль не обнаружен в файле",
        "skip",
    ),
]

IDLE_STATUS = (
    "Готово · мастер-галочка выключена: запись ICS/IG не выполняется "
    "· «Сканировать» даёт только dry-run превью"
)
SCANNED_STATUS = "5 клипов: 1 к записи · 1 уже выставлено · 3 skip · dry-run: записи не было"


def _card() -> QFrame:
    card = QFrame()
    card.setObjectName("card")
    card.setLayout(QVBoxLayout())
    card.layout().setContentsMargins(16, 16, 16, 16)
    card.layout().setSpacing(8)
    return card


def _label(text: str, name: str, align: Qt.AlignmentFlag | None = None) -> QLabel:
    lab = QLabel(text)
    lab.setObjectName(name)
    if align is not None:
        lab.setAlignment(align)
    return lab


def _check(text: str, *, checked: bool, enabled: bool) -> QCheckBox:
    box = QCheckBox(text)
    box.setChecked(checked)
    box.setEnabled(enabled)
    box.style().unpolish(box)
    box.style().polish(box)
    return box


def _indent(widget: QWidget, left: int) -> QWidget:
    """Wrap a widget in a transparent holder that adds a left margin."""
    holder = QWidget()
    holder.setLayout(QHBoxLayout())
    holder.layout().setContentsMargins(left, 0, 0, 0)
    holder.layout().setSpacing(0)
    holder.layout().addWidget(widget)
    return holder


def _options_card(state: str) -> QFrame:
    card = _card()
    card.setFixedWidth(320)
    lay = card.layout()
    lay.addWidget(_label("ОПЦИИ", "cardTitle"))

    master = _check("Применять ICS / IG", checked=state == "scanned", enabled=True)
    master.setObjectName("masterEnable")
    lay.addWidget(master)

    sub_enabled = state == "scanned"
    for text, checked in (
        ("Только пустые поля", True),
        ("Dry-run отчёт (только превью)", True),
    ):
        box = _check(text, checked=checked, enabled=sub_enabled)
        lay.addWidget(_indent(box, 22))

    lay.addWidget(_divider())
    lay.addWidget(_label("СЕМЕЙСТВА КАМЕР", "sectionHeader"))
    for label, checked, enabled, hint in FAMILIES:
        row = QWidget()
        row.setLayout(QHBoxLayout())
        row.layout().setContentsMargins(0, 0, 0, 0)
        row.layout().setSpacing(8)
        box = _check(label, checked=checked, enabled=enabled)
        row.layout().addWidget(box)
        row.layout().addStretch(1)
        row.layout().addWidget(_label(hint, "meta"))
        lay.addWidget(row)
    lay.addWidget(
        _label(
            "Семейство можно включить, только когда его детектор подтверждён живым образцом.",
            "meta",
        )
    )
    lay.addStretch(1)
    return card


def _divider() -> QFrame:
    line = QFrame()
    line.setObjectName("divider")
    line.setFixedHeight(1)
    return line


def _table() -> QTableWidget:
    table = QTableWidget(len(SCAN_ROWS), len(TABLE_HEADERS))
    table.setHorizontalHeaderLabels(TABLE_HEADERS)
    table.verticalHeader().setVisible(False)
    table.setAlternatingRowColors(True)
    table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    table.setColumnWidth(0, 250)
    table.setColumnWidth(1, 190)
    table.setColumnWidth(2, 260)
    table.setColumnWidth(3, 250)

    colors = {
        "clip": TEXT_MUTED,
        "current": TEXT_MUTED,
        "detect": TEXT_MUTED,
        "plan": SUCCESS,
        "skip": TEXT_FAINT,
    }
    for r, (clip, current, detect, outcome, kind) in enumerate(SCAN_ROWS):
        cells = (clip, current or "(пусто)", detect, outcome)
        for c, text in enumerate(cells):
            item = QTableWidgetItem(text)
            item.setForeground(QColor(colors["skip" if kind == "skip" and c == 3 else "clip"]))
            if c == 3:
                item.setForeground(QColor(colors[kind]))
            elif c == 1 and not current:
                item.setForeground(QColor(colors["skip"]))
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            table.setItem(r, c, item)
    return table


def _preview_card(state: str) -> QFrame:
    card = _card()
    lay = card.layout()
    lay.addWidget(_label("ПРЕВЬЮ МЕДИАПУЛА", "cardTitle"))
    stack = QStackedLayout()
    empty = _label(
        "Отсканируйте медиапул — здесь появится превью:\nклип · текущий ICS · детект · план или причина skip",
        "emptyState",
        align=Qt.AlignmentFlag.AlignCenter,
    )
    stack.addWidget(empty)
    stack.addWidget(_table())
    stack.setCurrentIndex(0 if state == "idle" else 1)
    lay.addLayout(stack)
    return card


def _topbar(state: str) -> QFrame:
    bar = QFrame()
    bar.setObjectName("topbar")
    bar.setLayout(QHBoxLayout())
    bar.layout().setContentsMargins(16, 10, 16, 10)
    bar.layout().setSpacing(12)
    bar.layout().addWidget(_label("ColorSetup for Resolve", "title"))
    project = "Медиапул · 2026.11.20 (Copy)" if state == "scanned" else "Медиапул"
    bar.layout().addWidget(_label(project, "breadcrumb"))
    bar.layout().addStretch(1)
    bar.layout().addWidget(_label("RCM v2 · Studio", "chip"))
    return bar


def _statusbar(state: str) -> QFrame:
    bar = QFrame()
    bar.setObjectName("statusBar")
    bar.setLayout(QHBoxLayout())
    bar.layout().setContentsMargins(16, 10, 16, 10)
    bar.layout().setSpacing(8)
    bar.layout().addWidget(_label(IDLE_STATUS if state == "idle" else SCANNED_STATUS, "statusText"))
    bar.layout().addStretch(1)

    buttons = []
    if state == "idle":
        buttons = [
            ("Сканировать", {"accent": True, "enabled": True}),
            ("Применить", {"accent": False, "enabled": False}),
            ("Откатить", {"accent": False, "enabled": False}),
        ]
    else:
        buttons = [
            ("Сканировать", {"accent": False, "enabled": True}),
            ("Применить", {"accent": True, "enabled": True}),
            ("Откатить", {"accent": False, "enabled": False}),
        ]
    for text, opts in buttons:
        btn = QPushButton(text)
        btn.setProperty("accent", opts["accent"])
        btn.setEnabled(opts["enabled"])
        bar.layout().addWidget(btn)
    return bar


def make_window(state: str) -> QWidget:
    win = QWidget()
    win.setWindowTitle(f"ColorSetup mockup v3 — {state}")
    root = QVBoxLayout(win)
    root.setContentsMargins(0, 0, 0, 0)
    root.setSpacing(0)
    root.addWidget(_topbar(state))

    body = QWidget()
    body.setLayout(QHBoxLayout())
    body.layout().setContentsMargins(16, 16, 16, 8)
    body.layout().setSpacing(16)
    body.layout().addWidget(_options_card(state))
    body.layout().addWidget(_preview_card(state), 1)
    root.addWidget(body, 1)
    root.addWidget(_statusbar(state))
    return win


def main() -> int:
    app = QApplication(sys.argv)
    apply_theme(app)
    for state in ("idle", "scanned"):
        win = make_window(state)
        win.resize(*WINDOW_SIZE)
        win.show()
        for _ in range(3):
            app.processEvents()
        out = ROOT / "docs" / "mockups" / f"settings_mockup_v3_{state}.png"
        win.grab().save(str(out))
        print(f"saved {out.relative_to(ROOT)}")
        win.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
