"""SteadyColor main window: options card + media-pool preview + actions.

Visual contract: docs/ARCHITECTURE.md §4, mockup v3
(``docs/mockups/settings_mockup_v3_*.png``).  All Resolve work happens in a
worker thread; the window never touches the pool directly except through
:mod:`steadycolor.app.service`.
"""

from __future__ import annotations

from collections.abc import Callable
from threading import Event
from typing import cast

from PySide6.QtCore import QEvent, QModelIndex, QSettings, Qt
from PySide6.QtGui import QCloseEvent, QColor
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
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
from . import about as about_mod
from . import service
from .donate import DonateDialog
from .i18n import LANGUAGES, files_word, set_language, t
from .inspector import MetadataInspector
from .integrity import integrity_status
from .settings import GuiSettings
from .theme import SUCCESS, TEXT_FAINT, TEXT_MUTED
from .workers import FunctionWorker

__all__ = ["MainWindow"]

TABLE_HEADERS = ("Файл", "ICS", "Профиль", "Действие / причина")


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


_READY_HINTS.update({"colr": "контейнер · ISO 23001-8"})


def _family_hint(family_id: str, info: FamilyInfo) -> str:
    if info.status is FamilyStatus.READY:
        return t(_READY_HINTS.get(family_id, "готов"))
    return t("нужен образец (T{info.tier})").format(info=info)


def _row_summary(rows: list[AutocolorRow]) -> str:
    planned = sum(1 for row in rows if row.planned)
    already = sum(1 for row in rows if row.skip_reason in (ALREADY_SET, ALREADY_CORRECT))
    skipped = len(rows) - planned - already
    word = files_word(len(rows))
    return (
        f"{len(rows)} {word}: {planned} {t('к записи')} · {already} "
        f"{t('без изменений')} · {skipped} {t('пропуск')}"
    )


_DONATE_HOLDER: list[DonateDialog] = []  # keeps non-modal donate dialogs alive after close


def _application() -> QApplication | None:
    """The running QApplication with widget-level typing (D33)."""
    instance = QApplication.instance()
    return cast("QApplication", instance) if instance is not None else None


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
        self._cancel_event: Event | None = None
        self._donate_asked = False
        self._donate_dialog: DonateDialog | None = None
        # D33: intercept Cmd+Q / Quit so the donation offer can appear before
        # the app actually exits (a plain closeEvent never fires there).
        app_instance = QApplication.instance()
        if app_instance is not None:
            app_instance.installEventFilter(self)
        self._inspector: MetadataInspector | None = None
        self._busy = False
        self._compat_warnings = check_environment()
        self._integrity_ok, self._integrity_note = integrity_status()
        set_language(self._settings.language)

        self._build_ui()
        self._apply_settings()
        self._connect_signals()
        self._apply_texts()
        self._update_controls()
        if self._integrity_ok:
            self._set_status(self._idle_status())
        else:
            self._set_status(t("ВНИМАНИЕ: подпись приложения нарушена — запись заблокирована."))

    # ---- construction ----------------------------------------------------
    def _build_ui(self) -> None:
        self.setWindowTitle("SteadyColor for Resolve")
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
        self._title = _label("SteadyColor for Resolve", "title")
        layout.addWidget(self._title)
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
        self._options_title = _label("ПАРАМЕТРЫ", "cardTitle")
        layout.addWidget(self._options_title)

        self._master = QCheckBox("Применять ICS / IG")
        self._master.setObjectName("masterEnable")
        layout.addWidget(self._master)

        self._only_empty = QCheckBox("Заполнять только пустые")
        self._only_empty.setObjectName("onlyEmpty")
        layout.addWidget(_indent(self._only_empty, 22))
        self._correction_note = _label(
            "Выкл.: неверные исправляются по метаданным (Rec.709 → ICS камеры).",
            "meta",
        )
        self._correction_note.setWordWrap(True)
        layout.addWidget(_indent(self._correction_note, 22))

        self._dry_run = QCheckBox("Без записи (только отчёт)")
        self._dry_run.setObjectName("dryRun")
        layout.addWidget(_indent(self._dry_run, 22))

        layout.addWidget(_divider())
        self._families_title = _label("ИСТОЧНИКИ ПРОФИЛЯ", "sectionHeader")
        layout.addWidget(self._families_title)

        self._family_boxes: dict[str, QCheckBox] = {}
        self._family_hints: dict[str, QLabel] = {}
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
            self._family_hints[family_id] = hint

        self._family_note = _label("Доступен после подтверждения на реальном файле.", "meta")
        self._family_note.setWordWrap(True)
        layout.addWidget(self._family_note)
        layout.addStretch(1)

        layout.addWidget(_divider())
        lang_row = QWidget()
        lang_layout = QHBoxLayout(lang_row)
        lang_layout.setContentsMargins(0, 0, 0, 0)
        lang_layout.setSpacing(8)
        self._language_label = _label("Язык интерфейса", "meta")
        lang_layout.addWidget(self._language_label)
        lang_layout.addStretch(1)
        self._language = QComboBox()
        self._language.setObjectName("languageCombo")
        self._language_codes: list[str] = []
        for code, name in LANGUAGES:
            self._language_codes.append(code)
            self._language.addItem(t(name))
        try:
            index = self._language_codes.index(self._settings.language)
        except ValueError:
            index = 0
        self._language.setCurrentIndex(index)
        lang_layout.addWidget(self._language)
        layout.addWidget(lang_row)
        return card

    def _build_preview_card(self) -> _Card:
        card = _card()
        layout = card.body
        self._preview_title = _label("ВИДЕОФАЙЛЫ", "cardTitle")
        layout.addWidget(self._preview_title)

        self._stack = QStackedLayout()
        self._empty_state = _label(
            "Нажмите «Сканировать»\nфайл · ICS · профиль · действие / причина",
            "emptyState",
            align=Qt.AlignmentFlag.AlignCenter,
        )
        self._stack.addWidget(self._empty_state)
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
        self._about_button = QPushButton(t("О программе"))
        self._about_button.setObjectName("aboutButton")
        self._about_button.clicked.connect(lambda: about_mod.show_about(self))
        layout.addWidget(self._about_button)
        self._status = _label("", "statusText")
        layout.addWidget(self._status)
        layout.addStretch(1)

        self._scan_button = QPushButton(t("Сканировать"))
        self._scan_button.setObjectName("scanButton")
        self._apply_button = QPushButton(t("Применить"))
        self._apply_button.setObjectName("applyButton")
        self._undo_button = QPushButton(t("Откатить"))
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
        self._table.currentCellChanged.connect(self._on_row_selected)
        self._scan_button.clicked.connect(self._on_scan)
        self._apply_button.clicked.connect(self._on_apply)
        self._undo_button.clicked.connect(self._on_undo)
        self._language.currentIndexChanged.connect(self._on_language_changed)

    def _on_language_changed(self) -> None:
        index = self._language.currentIndex()
        codes = getattr(self, "_language_codes", ["system", "ru", "en"])
        lang = codes[index] if 0 <= index < len(codes) else "system"
        if lang == self._settings.language:
            return
        self._settings.language = lang
        self._settings.save(self._settings_store)
        set_language(lang)
        self._apply_texts()

    def _apply_texts(self) -> None:
        """Retranslate every static text for the active language."""
        self._options_title.setText(t("ПАРАМЕТРЫ"))
        self._preview_title.setText(t("ВИДЕОФАЙЛЫ"))
        self._families_title.setText(t("ИСТОЧНИКИ ПРОФИЛЯ"))
        self._master.setText(t("Применять ICS / IG"))
        self._only_empty.setText(t("Заполнять только пустые"))
        self._dry_run.setText(t("Без записи (только отчёт)"))
        self._correction_note.setText(t("Выкл.: неверные исправляются по метаданным (Rec.709 → ICS камеры)."))
        self._family_note.setText(t("Доступен после подтверждения на реальном файле."))
        self._language_label.setText(t("Язык интерфейса"))
        for i, (_code, name) in enumerate(LANGUAGES):
            if i < self._language.count():
                self._language.setItemText(i, t(name))
        self._empty_state.setText(t("Нажмите «Сканировать»\nфайл · ICS · профиль · действие / причина"))
        self._table.setHorizontalHeaderLabels([t(h) for h in TABLE_HEADERS])
        self._scan_button.setText(t("Сканировать"))
        self._apply_button.setText(t("Применить"))
        self._undo_button.setText(t("Откатить"))
        for family_id, hint in self._family_hints.items():
            hint.setText(_family_hint(family_id, FAMILIES[family_id]))
        if self._project_label.text() in ("Медиапул", "Media pool"):
            self._project_label.setText(t("Медиапул"))
        for state in ("Resolve не подключён", "Resolve подключён", "режим не RCM v2"):
            if self._chip.text() in (state, t(state)):
                self._chip.setText(t(state))
                break
        if self._rows:
            self._fill_table(self._rows)  # re-render existing rows in the new language
        self._set_status(self._idle_status())

    def _on_row_selected(self, row_index: int, _col: int, _prev_row: int, _prev_col: int) -> None:
        if row_index < 0 or row_index >= len(self._rows):
            return
        row = self._rows[row_index]
        if self._inspector is None:
            self._inspector = MetadataInspector(self)  # one reusable panel
        session = self._session
        clip = session.clips.get(row.clip) if session else None
        path = ""
        if clip is not None:
            try:
                path = str(clip.get_property("File Path") or "")
            except Exception:  # noqa: BLE001 - mock/absent properties
                path = ""
        self._inspector.show_row(row, clip, path)
        item = self._table.item(row_index, 0)
        rect = self._table.visualItemRect(item) if item is not None else self._table.visualRect(QModelIndex())
        row_global_y = self._table.viewport().mapToGlobal(rect.topLeft()).y()
        self._inspector.position_near(self, row_global_y)
        self._inspector.show()
        self._inspector.raise_()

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
        self._set_busy(True, t("Сканирование…"))

        def job() -> tuple[PoolSession, list[AutocolorRow]]:
            # Always reconnect: the operator may have switched projects in
            # Resolve since the last scan; a cached session would show stale
            # clips and "no file path" rows.
            session = self._session_factory()
            return session, service.scan_pool(
                session, only_empty=only_empty, enabled_families=families, cancel_event=self._cancel_event
            )

        self._start_worker(job, self._scan_done, self._worker_failed)

    def _on_apply(self) -> None:
        if not self._master.isChecked() or not self._rows:
            return
        apply = not self._settings.dry_run
        only_empty = self._settings.only_empty
        families = self._settings.enabled_families()
        self._set_busy(True, t("Запись…") if apply else t("Отчёт…"))

        def job() -> tuple[PoolSession, ExecutionReport, list[AutocolorRow]]:
            session = self._session_factory()  # fresh: project may have changed
            report, _planned = service.write_pool(
                session,
                only_empty=only_empty,
                enabled_families=families,
                apply=apply,
                cancel_event=self._cancel_event,
            )
            if apply and report.has_writes:
                self._ledger.save(report.ledger_dicts())
            rows = service.scan_pool(
                session, only_empty=only_empty, enabled_families=families, cancel_event=self._cancel_event
            )
            return session, report, rows

        self._start_worker(job, self._apply_done, self._worker_failed)

    def _on_undo(self) -> None:
        try:
            ledger_rows = self._ledger.load()
        except (OSError, ValueError, AttributeError) as exc:
            self._set_status(t("Журнал записей повреждён: {error}").format(error=exc))
            return
        if not ledger_rows:
            self._set_status(t("Журнал пуст — откатывать нечего"))
            return
        only_empty = self._settings.only_empty
        families = self._settings.enabled_families()
        self._set_busy(True, t("Откат по журналу…"))

        def job() -> tuple[PoolSession, ExecutionReport, list[AutocolorRow]]:
            from ..pool_write import revert_ledger

            session = self._session_factory()  # fresh: project may have changed
            report = revert_ledger(session, ledger_rows, cancel_event=self._cancel_event)
            rows = service.scan_pool(
                session, only_empty=only_empty, enabled_families=families, cancel_event=self._cancel_event
            )
            return session, report, rows

        self._start_worker(job, self._apply_done, self._worker_failed)

    # ---- worker plumbing --------------------------------------------------
    def _start_worker(self, job, on_done, on_error) -> None:
        self._cancel_event = Event()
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

    def _stop_worker(self) -> None:
        """Cooperatively cancel the running job and wait for it to finish.

        Destroying a window whose QThread (parented to it) still runs aborts
        the process ("QThread: Destroyed while thread is still running");
        jobs check the cancel event between clips/ops, so wait() returns as
        soon as the current file/Resolve call completes.
        """
        worker = self._worker
        if worker is None or not worker.isRunning():
            return
        if self._cancel_event is not None:
            self._cancel_event.set()
        worker.requestInterruption()
        worker.wait()

    def _finish(self, callback, payload) -> None:
        self._set_busy(False)
        callback(payload)

    def _worker_finished(self) -> None:
        worker, self._worker = self._worker, None
        if worker is not None:
            worker.deleteLater()

    def _worker_failed(self, message: str) -> None:
        self._set_status(t("Ошибка: {message}").format(message=t(message)))

    # ---- results ----------------------------------------------------------
    def _scan_done(self, result: tuple[PoolSession, list[AutocolorRow]]) -> None:
        session, rows = result
        self._session = session
        self._rows = rows
        self._fill_table(rows)
        self._update_context(session)
        self._set_status(f"{_row_summary(rows)} · {t('отчёт: без записи')}")
        self._update_controls()

    def _apply_done(self, result: tuple[PoolSession, ExecutionReport, list[AutocolorRow]]) -> None:
        session, report, rows = result
        self._session = session
        self._rows = rows
        self._fill_table(rows)
        self._update_context(session)
        if report.guard_error:
            self._set_status(f"GUARD: {t(report.guard_error)}")
        elif report.errors:
            self._set_status(f"{t(report.summary())} · {t(report.errors[0])}")
        else:
            note = ""
            if any(row.before == PROJECT_ICS for row in report.ledger):
                note = t(" · откат не вернёт «Project» (Resolve его не пишет)")
            self._set_status(f"{t(report.summary())} · {_row_summary(rows)}{note}")
        self._update_controls()

    # ---- rendering --------------------------------------------------------
    def _fill_table(self, rows: list[AutocolorRow]) -> None:
        self._table.setRowCount(len(rows))
        for index, row in enumerate(rows):
            detect = "—"
            if row.vendor:
                detect = f"{row.vendor} · {row.detected_gamma or '—'} / {row.detected_primaries or '—'}"
            cells = (row.clip, row.current or t("(пусто)"), detect, t(row.planned or row.skip_reason or "—"))
            for column, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setToolTip(t(text))
                if column == 3 and row.planned:
                    item.setForeground(QColor(SUCCESS))
                elif column == 1 and not row.current:
                    item.setForeground(QColor(TEXT_FAINT))
                else:
                    item.setForeground(QColor(TEXT_MUTED))
                self._table.setItem(index, column, item)
        self._stack.setCurrentIndex(1 if rows else 0)
        self._rows = rows

    def _update_context(self, session: PoolSession) -> None:
        project = session.project
        name_getter = getattr(project, "GetName", None)
        project_name = ""
        if callable(name_getter):
            try:
                project_name = str(name_getter() or "")
            except Exception:  # noqa: BLE001 - mock/absent project
                project_name = ""
        self._project_label.setText(project_name or t("Медиапул"))

        chip = t("Resolve подключён")
        try:
            settings = project.GetSettings() if project is not None else {}
            guard_ok = (
                str(settings.get("colorScienceMode", "")) == "davinciYRGBColorManagedv2"
                and str(settings.get("isAutoColorManage", "0")) == "0"
            )
            chip = "RCM v2 · Studio" if guard_ok else t("режим не RCM v2")
        except Exception:  # noqa: BLE001 - mock project without GetSettings
            pass
        self._chip.setText(chip)

    def _idle_status(self) -> str:
        if not self._integrity_ok:
            note = f" ({self._integrity_note})" if self._integrity_note else ""
            return t("ВНИМАНИЕ: подпись приложения нарушена — запись заблокирована.") + note
        if not self._settings.apply_enabled:
            return t("Готово · запись отключена · «Сканировать» — только отчёт")
        if self._settings.dry_run:
            return t("Готово · запись включена · «Применить» — отчёт без записи")
        return t("Готово · запись включена · «Применить» пишет ICS/IG (с журналом)")

    def _set_status(self, text: str) -> None:
        tooltip = "\n".join(t(warning) for warning in self._compat_warnings)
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
        self._apply_button.setEnabled(master and has_plan and not busy and self._integrity_ok)
        self._undo_button.setEnabled(not busy and self._ledger_has_rows() and self._integrity_ok)
        self._language.setEnabled(not busy)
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

    # ---- donation offer on exit (D21 port, hardened like SteadyCard D33) --

    def _should_offer_donate(self) -> bool:
        return not self._settings.donate_thanked and not self._donate_asked

    def _offer_donate(self) -> None:
        """Show the non-modal offer (no parent: survives the main window).

        In the real app (main() sets quitOnLastWindowClosed(False)) the app
        quits only when the offer itself is closed — otherwise closing the
        main window on Cmd+Q kills the offer before it can be read.
        """
        self._donate_asked = True

        def _mark_donated() -> None:
            self._settings.donate_thanked = True
            self._settings.save(self._settings_store)

        dialog = DonateDialog(on_already=_mark_donated)
        app = _application()
        if app is not None and not app.quitOnLastWindowClosed():
            dialog.finished.connect(app.quit)
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()
        _DONATE_HOLDER.append(dialog)
        self._donate_dialog = dialog

    def eventFilter(self, watched: object, event: QEvent) -> bool:  # noqa: ARG002 - Qt signature
        # Cmd+Q / app quit never delivers a window closeEvent first — swallow
        # the first Quit, show the offer, and let its «finished» quit for real.
        if event.type() == QEvent.Type.Quit:
            if self._worker is not None and self._worker.isRunning():
                self._stop_worker()
            if self._should_offer_donate():
                self._offer_donate()
                return True
        return super().eventFilter(watched, event)  # type: ignore[arg-type]

    # ---- Qt ---------------------------------------------------------------
    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 - Qt API
        self._stop_worker()
        offered = self._should_offer_donate()
        if offered:
            self._offer_donate()
        super().closeEvent(event)
        app = _application()
        if not offered and app is not None and not app.quitOnLastWindowClosed():
            app.quit()
