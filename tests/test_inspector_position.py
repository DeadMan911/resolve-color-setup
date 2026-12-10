"""Inspector panel placement: pure geometry + a real offscreen window.

Covers the positioning bug fixed in ``inspector.compute_position``: the
panel used to open far away from the window because the already-global
frame geometry was mapped to global a second time and the screen was
picked by the window's top-right corner (wrong display in multi-monitor
setups).
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QPoint, QRect, QSize
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication
from test_gui_window import _button, _make_window

from steadycolor.app.inspector import PANEL_GAP, Y_SLACK, compute_position

PANEL = QSize(384, 501)  # real inspector size on the 1100x680 window
SCREEN = QRect(0, 0, 1920, 1080)


def test_centered_window_opens_flush_right(qapp: QApplication) -> None:
    frame = QRect(410, 200, 1100, 680)  # 1100px window centred on a 1920px screen
    pos = compute_position(frame, PANEL, 500, SCREEN)
    # right of the frame, PANEL_GAP of empty space, centre on the row Y
    assert pos == QPoint(frame.right() + 1 + PANEL_GAP, 500 - PANEL.height() // 2)


def test_window_at_right_edge_flips_left(qapp: QApplication) -> None:
    frame = QRect(1400, 100, 500, 400)  # no room on the right any more
    pos = compute_position(frame, PANEL, None, SCREEN)
    # left side, same gap; no anchor row -> panel centred on the window
    assert pos.x() + PANEL.width() + PANEL_GAP == frame.left()
    assert pos.y() == frame.center().y() - PANEL.height() // 2


def test_window_at_left_edge_opens_right(qapp: QApplication) -> None:
    frame = QRect(0, 100, 1100, 680)  # pinned to the left edge of the screen
    pos = compute_position(frame, PANEL, 400, SCREEN)
    assert pos == QPoint(frame.right() + 1 + PANEL_GAP, 400 - PANEL.height() // 2)


def test_anchor_above_window_clamps_to_window_top(qapp: QApplication) -> None:
    frame = QRect(410, 200, 1100, 680)
    pos = compute_position(frame, PANEL, 50, SCREEN)  # row Y above the window
    assert pos.y() == frame.top() - Y_SLACK
    assert pos.x() == frame.right() + 1 + PANEL_GAP


def test_anchor_below_window_clamps_to_window_bottom(qapp: QApplication) -> None:
    frame = QRect(410, 200, 1100, 680)
    pos = compute_position(frame, PANEL, 5000, SCREEN)  # row Y below the window
    # the clamp is against the *window* range, not the screen
    assert pos.y() + PANEL.height() - 1 == frame.bottom() + Y_SLACK


def test_second_monitor_keeps_its_own_coordinates(qapp: QApplication) -> None:
    # a display to the right of the primary one: global X starts at 1440;
    # the panel must stay in that screen's space, hugging the window.
    second = QRect(1440, 0, 1920, 1080)
    frame = QRect(1500, 200, 1100, 680)
    pos = compute_position(frame, PANEL, 500, second)
    assert pos == QPoint(frame.right() + 1 + PANEL_GAP, 500 - PANEL.height() // 2)


def test_window_wider_than_screen_keeps_panel_on_screen(qapp: QApplication) -> None:
    # offscreen capture reality: 800px screen, 1100px window -> neither
    # side fits; the safety clamp pins the panel to the screen edge.
    tiny = QRect(0, 0, 800, 800)
    frame = QRect(90, 60, 1100, 680)
    pos = compute_position(frame, PANEL, 300, tiny)
    assert pos.x() == tiny.left()
    assert tiny.left() <= pos.x() and pos.x() + PANEL.width() - 1 <= tiny.right()
    assert pos.y() == frame.top() - Y_SLACK


def test_position_near_hugs_real_window_frame(qapp: QApplication, tmp_path: Path) -> None:
    """Integration: select a row in the real window — the panel lands
    exactly where the pure geometry says, flush with the window frame."""
    window, _clip, _project = _make_window(tmp_path)
    window.resize(1100, 680)
    window.show()
    for _ in range(3):
        qapp.processEvents()
    _button(window, "scanButton").click()
    window._table.selectRow(0)
    for _ in range(3):
        qapp.processEvents()

    inspector = window._inspector
    assert inspector is not None
    frame = window.frameGeometry()
    panel = inspector.frameGeometry()
    screen_obj = QGuiApplication.screenAt(frame.center()) or QGuiApplication.primaryScreen()
    assert screen_obj is not None
    screen = screen_obj.availableGeometry()

    # exact match with the pure geometry, same inputs position_near() used
    item = window._table.item(0, 0)
    assert item is not None
    rect = window._table.visualItemRect(item)
    row_y = window._table.viewport().mapToGlobal(rect.topLeft()).y()
    assert inspector.pos() == compute_position(frame, panel.size(), row_y, screen)

    # readable invariants — horizontal: flush right / flush left / on-screen
    if frame.right() + 1 + PANEL_GAP + panel.width() <= screen.right() + 1:
        assert panel.left() == frame.right() + 1 + PANEL_GAP
    elif frame.left() - PANEL_GAP - panel.width() >= screen.left():
        assert panel.left() + panel.width() + PANEL_GAP == frame.left()
    else:  # window wider than the offscreen screen: stay on-screen
        assert screen.left() <= panel.left() <= panel.right() <= screen.right()
    # vertical: inside the window's own range ± Y_SLACK, never the screen's
    assert frame.top() - Y_SLACK <= panel.top()
    assert panel.bottom() <= frame.bottom() + Y_SLACK
    window.close()
