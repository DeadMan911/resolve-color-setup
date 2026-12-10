"""Persisted GUI settings (QSettings): options, families, dry-run defaults.

Master switch is OFF by default: the tool must never write to the media pool
unless the operator explicitly enables it.  ``only_empty`` is OFF by default
because Resolve fills ``Input Color Space`` with ``Rec.709 (Scene)`` for log
footage while importing — corrections are the point of the tool, and the
master switch plus dry-run keep them explicit.  A family can be enabled only
when its detector is ``READY`` — ``NEEDS_SAMPLE`` families stay off even if a
stale setting says otherwise.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from PySide6.QtCore import QSettings

from ..detect.registry import FAMILIES, FamilyStatus

__all__ = ["GuiSettings", "default_families", "make_settings"]

ORGANIZATION = "SteadyColor"
APPLICATION = "SteadyColor"
# Pre-rename (≤0.2.4, "ColorSetup") QSettings identity: migrated once below
# so existing users keep language/options across the SteadyColor rename.
_OLD_ORGANIZATION = "ColorSetup"
_OLD_APPLICATION = "ColorSetup"


def default_families() -> dict[str, bool]:
    return {fid: info.default_enabled for fid, info in FAMILIES.items() if info.status is FamilyStatus.READY}


def make_settings() -> QSettings:
    store = QSettings(ORGANIZATION, APPLICATION)
    try:
        if not store.allKeys():
            old = QSettings(_OLD_ORGANIZATION, _OLD_APPLICATION)
            for key in old.allKeys():
                store.setValue(key, old.value(key))
            if old.allKeys():
                store.sync()
    except Exception:  # migration must never break launch
        pass
    return store


@dataclass
class GuiSettings:
    apply_enabled: bool = False
    only_empty: bool = False
    dry_run: bool = True
    language: str = "system"
    donate_thanked: bool = False  # D21-port: suppress the donation prompt permanently
    families: dict[str, bool] = field(default_factory=default_families)

    def __post_init__(self) -> None:
        normalized: dict[str, bool] = {}
        for fid, info in FAMILIES.items():
            requested = bool(self.families.get(fid, info.default_enabled))
            normalized[fid] = requested and info.status is FamilyStatus.READY
        self.families = normalized

    # ---- persistence -----------------------------------------------------
    @classmethod
    def load(cls, store: QSettings | None = None) -> GuiSettings:
        store = store or make_settings()
        families = {
            fid: bool(store.value(f"families/{fid}", info.default_enabled, type=bool))
            for fid, info in FAMILIES.items()
        }
        language = str(store.value("options/language", "system") or "system")
        user_set = bool(store.value("options/language_user_set", False, type=bool))
        # Migration: pre-0.2.2 builds always saved "ru" as the hardcoded default.
        # Treat that stale default as "system" so OS language is respected.
        # (Explicit Russian choice on a Russian mac resolves to Russian anyway.)
        if language == "ru" and not user_set and store.contains("options/language"):
            language = "system"
        return cls(
            apply_enabled=bool(store.value("options/apply_enabled", False, type=bool)),
            only_empty=bool(store.value("options/only_empty", False, type=bool)),
            dry_run=bool(store.value("options/dry_run", True, type=bool)),
            language=language,
            donate_thanked=bool(store.value("options/donate_thanked", False, type=bool)),
            families=families,
        )

    def save(self, store: QSettings | None = None) -> None:
        store = store or make_settings()
        store.setValue("options/apply_enabled", self.apply_enabled)
        store.setValue("options/only_empty", self.only_empty)
        store.setValue("options/dry_run", self.dry_run)
        store.setValue("options/language", self.language)
        store.setValue("options/language_user_set", True)
        store.setValue("options/donate_thanked", self.donate_thanked)
        for fid, enabled in self.families.items():
            store.setValue(f"families/{fid}", enabled)
        store.sync()

    # ---- derived -----------------------------------------------------------
    def enabled_families(self) -> frozenset[str]:
        """Families whose detector may run: READY and switched on."""
        return frozenset(
            fid
            for fid, enabled in self.families.items()
            if enabled and FAMILIES[fid].status is FamilyStatus.READY
        )
