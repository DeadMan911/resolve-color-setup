"""ColorSetup main window: options card + media-pool preview + actions.

Visual contract: docs/ARCHITECTURE.md §4, mockup v3
(``docs/mockups/settings_mockup_v3_*.png``).  All Resolve work happens in a
worker thread; the window never touches the pool directly except through
:mod:`colorsetup.app.service`.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QCloseEvent, QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QStackedLayout,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..cli import LedgerStore, default_ledger_dir
from ..compat import check_environment
from ..detect.registry import FAMILIES, FamilyInfo, FamilyStatus
from ..plan import ALREADY_CORRECT, ALREADY_SET, AutocolorRow
from ..pool_write import PROJECT_ICS, ExecutionReport, PoolSession
from . import service
from .settings import GuiSettings
from .theme import SUCCESS, TEXT_FAINT, TEXT_MUTED
from .workers import FunctionWorker

__all__ = ["MainWindow"]

TABLE_HEADERS = ("Клип", "Текущий ICS", "Гамма · Гамут", "План / Причина")


class _Card(QFrame):
    """Card frame that owns its vertical layout (typed access for callers)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("card")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(16, 16, 16, 16)
        self.body.setSpacing(8)


def _card() -> _Card:
    return _Card()


def _label(text: str, name: str, align: Qt.AlignmentFlag | None = None) -> QLabel:
    label = QLabel(text)
    label.setObjectName(name)
    if align is not None:
        label.setAlignment(align)
    return label


def _indent(widget: QWidget, left: int) -> QWidget:
    holder = QWidget()
    layout = QHBoxLayout(holder)
    layout.setContentsMargins(left, 0, 0, 0)
    layout.setSpacing(0)
    layout.addWidget(widget)
    return holder


def _divider() -> QFrame:
    line = QFrame()
    line.setObjectName("divider")
    line.setFixedHeight(1)
    return line


_READY_HINTS = {
    "sony": "готов · NRT XML",
    "bmd": "BRAW · Resolve ставит сам",
    "dji": "готов · mp4 keys/djmd",
    "panasonic": "готов · P2 XML (V-Log)",
}


def _family_hint(family_id: str, info: FamilyInfo) -> str:
    if info.status is FamilyStatus.READY:
        return _READY_HINTS.get(family_id, "готов")
    return f"нужен живой образец (T{info.tier})"


def _row_summary(rows: list[AutocolorRow]) -> str:
    planned = sum(1 for row in rows if row.planned)
    already = sum(1 for row in rows if row.skip_reason in (ALREADY_SET, ALREADY_CORRECT))
    skipped = len(rows) - planned - already
    return f"{len(rows)} клипов: {planned} к записи · {already} без изменений · {skipped} skip"


class MainWindow(QWidget):
    """One-page window; ``run_async=False`` executes jobs inline (tests)."""

    def __init__(
        self,
        *,
        session_factory: Callable[[], PoolSession] | None = None,
        ledger: LedgerStore | None = None,
        settings: GuiSettings | None = None,
        settings_store: QSettings | None = None,
        run_async: bool = True,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._session_factory = session_factory or PoolSession.connect
        self._ledger = ledger or LedgerStore(default_ledger_dir())
        self._settings_store = settings_store
        self._settings = settings or GuiSettings.load(settings_store)
        self._run_async = run_async
        self._session: PoolSession | None = None
        self._rows: list[AutocolorRow] = []
        self._worker: FunctionWorker | None = None
        self._busy = False
        self._compat_warnings = check_environment()

        self._build_ui()
        self._apply_settings()
        self._connect_signals()
        self._update_controls()
        self._set_status(self._idle_status())

    # ---- construction ----------------------------------------------------
    def _build_ui(self) -> None:
        self.setWindowTitle("ColorSetup for Resolve")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_topbar())

        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(16, 16, 16, 8)
        body_layout.setSpacing(16)
        body_layout.addWidget(self._build_options_card())
        body_layout.addWidget(self._build_preview_card(), 1)
        root.addWidget(body, 1)
        root.addWidget(self._build_statusbar())

    def _build_topbar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("topbar")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(16, 10, 16, 10)
        layout.setSpacing(12)
        layout.addWidget(_label("ColorSetup for Resolve", "title"))
        self._project_label = _label("Медиапул", "breadcrumb")
        layout.addWidget(self._project_label)
        layout.addStretch(1)
        self._chip = _label("Resolve не подключён", "chip")
        layout.addWidget(self._chip)
        return bar

    def _build_options_card(self) -> _Card:
        card = _card()
        card.setFixedWidth(320)
        layout = card.body
        layout.addWidget(_label("ОПЦИИ", "cardTitle"))

        self._master = QCheckBox("Применять ICS / IG")
        self._master.setObjectName("masterEnable")
        layout.addWidget(self._master)

        self._only_empty = QCheckBox("Только пустые поля")
        self._only_empty.setObjectName("onlyEmpty")
        layout.addWidget(_indent(self._only_empty, 22))
        correction_note = _label(
            "Без галочки: неверные значения исправляются по метаданным (Rec.709 → ICS камеры).",
            "meta",
        )
        correction_note.setWordWrap(True)
        layout.addWidget(_indent(correction_note, 22))

        self._dry_run = QCheckBox("Dry-run отчёт (только превью)")
        self._dry_run.setObjectName("dryRun")
        layout.addWidget(_indent(self._dry_run, 22))

        layout.addWidget(_divider())
        layout.addWidget(_label("СЕМЕЙСТВА КАМЕР", "sectionHeader"))

        self._family_boxes: dict[str, QCheckBox] = {}
        for family_id, info in FAMILIES.items():
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(8)
            box = QCheckBox(info.label)
            box.setObjectName(f"family_{family_id}")
            row_layout.addWidget(box)
            row_layout.addStretch(1)
            hint = _label(
                _family_hint(family_id, info),
                "meta",
                align=Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
            )
            row_layout.addWidget(hint)
            layout.addWidget(row)
            self._family_boxes[family_id] = box

        family_note = _label(
            "Семейство можно включить, только когда его детектор подтверждён живым образцом.", "meta"
        )
        family_note.setWordWrap(True)
        layout.addWidget(family_note)
        layout.addStretch(1)
        return card

    def _build_preview_card(self) -> _Card:
        card = _card()
        layout = card.body
        layout.addWidget(_label("ПРЕВЬЮ МЕДИАПУЛА", "cardTitle"))

        self._stack = QStackedLayout()
        empty = _label(
            "Отсканируйте медиапул — здесь появится превью:\n"
            "клип · текущий ICS · детект · план или причина skip",
            "emptyState",
            align=Qt.AlignmentFlag.AlignCenter,
        )
        self._stack.addWidget(empty)
        self._stack.addWidget(self._build_table())
        self._stack.setCurrentIndex(0)
        layout.addLayout(self._stack)
        return card

    def _build_table(self) -> QTableWidget:
        table = QTableWidget(0, len(TABLE_HEADERS))
        table.setObjectName("previewTable")
        table.setHorizontalHeaderLabels(list(TABLE_HEADERS))
        table.verticalHeader().setVisible(False)
        table.setAlternatingRowColors(True)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        header = table.horizontalHeader()
        # Equal share for all columns: long clip names and skip reasons are
        # elided here and shown in full in the item tooltip.
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        header.setStretchLastSection(False)
        self._table = table
        return table

    def _build_statusbar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("statusBar")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(16, 10, 16, 10)
        layout.setSpacing(8)
        self._status = _label("", "statusText")
        layout.addWidget(self._status)
        layout.addStretch(1)

        self._scan_button = QPushButton("Сканировать")
        self._scan_button.setObjectName("scanButton")
        self._apply_button = QPushButton("Применить")
        self._apply_button.setObjectName("applyButton")
        self._undo_button = QPushButton("Откатить")
        self._undo_button.setObjectName("undoButton")
        for button in (self._scan_button, self._apply_button, self._undo_button):
            layout.addWidget(button)
        return bar

    # ---- settings --------------------------------------------------------
    def _apply_settings(self) -> None:
        self._master.setChecked(self._settings.apply_enabled)
        self._only_empty.setChecked(self._settings.only_empty)
        self._dry_run.setChecked(self._settings.dry_run)
        for family_id, box in self._family_boxes.items():
            box.setChecked(self._settings.families.get(family_id, False))

    def _connect_signals(self) -> None:
        self._master.toggled.connect(self._on_toggle)
        self._only_empty.toggled.connect(self._on_toggle)
        self._dry_run.toggled.connect(self._on_toggle)
        for box in self._family_boxes.values():
            box.toggled.connect(self._on_toggle)
        self._scan_button.clicked.connect(self._on_scan)
        self._apply_button.clicked.connect(self._on_apply)
        self._undo_button.clicked.connect(self._on_undo)

    def _on_toggle(self) -> None:
        self._persist_settings()
        self._update_controls()

    def _persist_settings(self) -> None:
        self._settings.apply_enabled = self._master.isChecked()
        self._settings.only_empty = self._only_empty.isChecked()
        self._settings.dry_run = self._dry_run.isChecked()
        for family_id, box in self._family_boxes.items():
            ready = FAMILIES[family_id].status is FamilyStatus.READY
            self._settings.families[family_id] = ready and box.isChecked()
        self._settings.save(self._settings_store)

    # ---- actions ---------------------------------------------------------
    def _on_scan(self) -> None:
        only_empty = self._settings.only_empty
        families = self._settings.enabled_families()
        self._set_busy(True, "Сканирование медиапула…")

        def job() -> tuple[PoolSession, list[AutocolorRow]]:
            session = self._session or self._session_factory()
            return session, service.scan_pool(session, only_empty=only_empty, enabled_families=families)

        self._start_worker(job, self._scan_done, self._worker_failed)

    def _on_apply(self) -> None:
        if not self._master.isChecked() or not self._rows:
            return
        apply = not self._settings.dry_run
        only_empty = self._settings.only_empty
        families = self._settings.enabled_families()
        self._set_busy(True, "Применение…" if apply else "Dry-run отчёт…")

        def job() -> tuple[PoolSession, ExecutionReport, list[AutocolorRow]]:
            session = self._session or self._session_factory()
            report, _planned = service.write_pool(
                session, only_empty=only_empty, enabled_families=families, apply=apply
            )
            if apply and report.ok and report.ledger:
                self._ledger.save(report.ledger_dicts())
            rows = service.scan_pool(session, only_empty=only_empty, enabled_families=families)
            return session, report, rows

        self._start_worker(job, self._apply_done, self._worker_failed)

    def _on_undo(self) -> None:
        ledger_rows = self._ledger.load()
        if not ledger_rows:
            self._set_status("Журнал записей пуст — откатывать нечего")
            return
        only_empty = self._settings.only_empty
        families = self._settings.enabled_families()
        self._set_busy(True, "Откат по журналу…")

        def job() -> tuple[PoolSession, ExecutionReport, list[AutocolorRow]]:
            from ..pool_write import revert_ledger

            session = self._session or self._session_factory()
            report = revert_ledger(session, ledger_rows)
            rows = service.scan_pool(session, only_empty=only_empty, enabled_families=families)
            return session, report, rows

        self._start_worker(job, self._apply_done, self._worker_failed)

    # ---- worker plumbing --------------------------------------------------
    def _start_worker(self, job, on_done, on_error) -> None:
        if not self._run_async:
            try:
                result = job()
            except Exception as exc:  # noqa: BLE001
                self._finish(on_error, str(exc))
            else:
                self._finish(on_done, result)
            return

        worker = FunctionWorker(job, self)
        self._worker = worker
        worker.done.connect(lambda result: self._finish(on_done, result))
        worker.failed.connect(lambda message: self._finish(on_error, message))
        worker.finished.connect(self._worker_finished)
        worker.start()

    def _finish(self, callback, payload) -> None:
        self._set_busy(False)
        callback(payload)

    def _worker_finished(self) -> None:
        worker, self._worker = self._worker, None
        if worker is not None:
            worker.deleteLater()

    def _worker_failed(self, message: str) -> None:
        self._set_status(f"Ошибка: {message}")

    # ---- results ----------------------------------------------------------
    def _scan_done(self, result: tuple[PoolSession, list[AutocolorRow]]) -> None:
        session, rows = result
        self._session = session
        self._rows = rows
        self._fill_table(rows)
        self._update_context(session)
        self._set_status(f"{_row_summary(rows)} · dry-run: записи не было")
        self._update_controls()

    def _apply_done(self, result: tuple[PoolSession, ExecutionReport, list[AutocolorRow]]) -> None:
        session, report, rows = result
        self._session = session
        self._rows = rows
        self._fill_table(rows)
        self._update_context(session)
        if report.guard_error:
            self._set_status(f"GUARD: {report.guard_error}")
        elif report.errors:
            self._set_status(f"{report.summary()} · {report.errors[0]}")
        else:
            note = ""
            if any(row.before == PROJECT_ICS for row in report.ledger):
                note = " · откат не вернёт «Project» (Resolve его не пишет)"
            self._set_status(f"{report.summary()} · {_row_summary(rows)}{note}")
        self._update_controls()

    # ---- rendering --------------------------------------------------------
    def _fill_table(self, rows: list[AutocolorRow]) -> None:
        self._table.setRowCount(len(rows))
        for index, row in enumerate(rows):
            detect = "—"
            if row.vendor:
                detect = f"{row.vendor} · {row.detected_gamma or '—'} / {row.detected_primaries or '—'}"
            cells = (row.clip, row.current or "(пусто)", detect, row.planned or row.skip_reason or "—")
            for column, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setToolTip(text)
                if column == 3 and row.planned:
                    item.setForeground(QColor(SUCCESS))
                elif column == 1 and not row.current:
                    item.setForeground(QColor(TEXT_FAINT))
                else:
                    item.setForeground(QColor(TEXT_MUTED))
                self._table.setItem(index, column, item)
        self._stack.setCurrentIndex(1 if rows else 0)

    def _update_context(self, session: PoolSession) -> None:
        project = session.project
        name_getter = getattr(project, "GetName", None)
        project_name = ""
        if callable(name_getter):
            try:
                project_name = str(name_getter() or "")
            except Exception:  # noqa: BLE001 - mock/absent project
                project_name = ""
        self._project_label.setText(project_name or "Медиапул")

        chip = "Resolve подключён"
        try:
            settings = project.GetSettings() if project is not None else {}
            guard_ok = (
                str(settings.get("colorScienceMode", "")) == "davinciYRGBColorManagedv2"
                and str(settings.get("isAutoColorManage", "0")) == "0"
            )
            chip = "RCM v2 · Studio" if guard_ok else "режим не RCM v2"
        except Exception:  # noqa: BLE001 - mock project without GetSettings
            pass
        self._chip.setText(chip)

    def _idle_status(self) -> str:
        base = (
            "Готово · мастер-галочка выключена: запись ICS/IG не выполняется "
            "· «Сканировать» даёт только dry-run превью"
        )
        return base

    def _set_status(self, text: str) -> None:
        tooltip = "\n".join(self._compat_warnings)
        self._status.setText(text)
        self._status.setToolTip(tooltip)
        self._chip.setToolTip(tooltip)

    def _set_busy(self, busy: bool, text: str | None = None) -> None:
        self._busy = busy
        if text is not None:
            self._set_status(text)
        self._update_controls()

    def _update_controls(self) -> None:
        busy = self._busy
        master = self._master.isChecked()
        has_plan = self._has_plan()
        self._only_empty.setEnabled(master and not busy)
        self._dry_run.setEnabled(master and not busy)
        self._scan_button.setEnabled(not busy)
        self._apply_button.setEnabled(master and has_plan and not busy)
        self._undo_button.setEnabled(not busy and self._ledger_has_rows())
        self._set_accent(self._scan_button, not has_plan)
        self._set_accent(self._apply_button, has_plan and master)
        for family_id, box in self._family_boxes.items():
            ready = FAMILIES[family_id].status is FamilyStatus.READY
            box.setEnabled(ready and not busy)

    def _has_plan(self) -> bool:
        return any(row.planned for row in self._rows)

    def _ledger_has_rows(self) -> bool:
        try:
            return bool(self._ledger.load())
        except Exception:  # noqa: BLE001 - unreadable ledger is "nothing to undo"
            return False

    @staticmethod
    def _set_accent(button: QPushButton, accent: bool) -> None:
        if bool(button.property("accent")) == accent:
            return
        button.setProperty("accent", accent)
        button.style().unpolish(button)
        button.style().polish(button)

    # ---- Qt ---------------------------------------------------------------
    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 - Qt API
        worker = self._worker
        if worker is not None and worker.isRunning():
            worker.wait(2000)
        super().closeEvent(event)
