"""About dialog: identity, links, related project.

Displayed from the status-bar button; follows the app theme and the active
language (display-layer :mod:`steadycolor.app.i18n`).
"""

from __future__ import annotations

from typing import Final

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QDialog, QLabel, QPushButton, QVBoxLayout

from .i18n import t
from .version import __version__

__all__ = ["AboutDialog", "show_about"]

GITHUB_URL: Final[str] = "https://github.com/deadman911/resolve-color-setup"
DOWNLOAD_URL: Final[str] = f"{GITHUB_URL}/releases"
STEADY_TAKES_URL: Final[str] = "https://steadytakes.com"


class AboutDialog(QDialog):
    """Standard About window (name, version, purpose, links)."""

    def __init__(self, parent=None) -> None:  # noqa: ANN001 - Qt parent
        super().__init__(parent)
        self.setWindowTitle(t("О программе SteadyColor"))
        self.setMinimumWidth(460)
        self.setModal(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(10)

        title = QLabel("SteadyColor for Resolve")
        title.setProperty("class", "title")
        layout.addWidget(title)

        version = QLabel(f"v{__version__}")
        version.setProperty("class", "meta")
        layout.addWidget(version)

        purpose = QLabel(
            t(
                "Назначение клипам медиапула Input Color Space / Input Gamma "
                "по метаданным видеофайла: Sony, Panasonic, DJI, Blackmagic RAW. "
                "Запись — только через журнал с откатом; медиафайлы не изменяются."
            )
        )
        purpose.setWordWrap(True)
        layout.addWidget(purpose)

        layout.addSpacing(6)
        layout.addWidget(self._link("GitHub", GITHUB_URL))
        layout.addWidget(self._link(t("Скачать релиз"), DOWNLOAD_URL))
        layout.addWidget(self._link(t("Другой проект автора") + " — SteadyTakes", STEADY_TAKES_URL))

        layout.addSpacing(6)
        note = QLabel(
            t("Проверено: macOS 15+ · Apple Silicon · Resolve 19.1+ Studio (RCM v2) · PySide6 6.12")
        )
        note.setProperty("class", "meta")
        note.setWordWrap(True)
        layout.addWidget(note)

        copyright_label = QLabel("© 2026 deadman911")
        copyright_label.setProperty("class", "meta")
        layout.addWidget(copyright_label)

        close = QPushButton(t("Закрыть"))
        close.setObjectName("undoButton")
        close.clicked.connect(self.accept)
        layout.addWidget(close)

    def _link(self, text: str, url: str) -> QLabel:
        label = QLabel(f'<a href="{url}">{text}</a>')
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        label.setOpenExternalLinks(False)
        label.linkActivated.connect(lambda _u, url=url: QDesktopServices.openUrl(QUrl(url)))
        return label


def show_about(parent=None) -> None:  # noqa: ANN001 - Qt parent
    dialog = AboutDialog(parent)
    dialog.exec()  # inherits the QApplication theme applied at startup
