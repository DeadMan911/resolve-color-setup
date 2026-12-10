# Первый промпт нового проекта (SteadyColor for DaVinci Resolve)

> Вставить целиком в новую сессию агента, открытую в этой папке
> (`/Volumes/UserData/deadman911/Development/resolve-color-setup`).

---

Ты работаешь в новом проекте **SteadyColor for DaVinci Resolve** (эта папка).
Прочитай сначала: `docs/ARCHITECTURE.md` (миссия, границы, carry-over/drop,
интерфейсный контракт), `docs/RESOLVE-WRITE-API-PROTOCOL.md` (живые факты API и
протокол записи), `README.md`. Код ядра уже есть и покрыт тестами:
`src/steadycolor/{bridge,pool_write,plan,mapping,cli}.py`,
`src/steadycolor/detect/{__init__,sony,sony_scan}.py`, `tests/`.

Миссия: назначать клипам медиапула Resolve Input Color Space / Input Gamma по
доказуемо прочитанным метаданным контейнера (вендор-реестр, tier-модель из
ARCHITECTURE §5). Угадывание запрещено: неизвестный профиль = skip с причиной.

Жёсткие правила:
1. Общение с владельцем — на русском; итоговые отчёты начинать с 3–7 строк
   простыми словами (что сделано / что осталось / что решить).
2. Не трогать соседний `../gimbal-stability` (ничего не читать на запись, не
   коммитить туда). Vendor-код синхронизировать только через
   `tools/sync_core.py`.
3. Верификация перед каждым коммитом: `ruff check src tests`,
   `ruff format --check src tests`, `mypy src`, `pytest -q`.
   Python: `../gimbal-stability/.venv/bin/python` (свой .venv создать позже,
   зависимости ядра — stdlib; для GUI — PySide6).
4. Ничего не публиковать (ни push, ни релизы) до ручной приёмки владельца.
5. Любая запись в Resolve — только через `pool_write.execute_plan` с guard,
   dry-run по умолчанию и ledger; см. протокол.

Задача первого майлстоуна (v0.1 GUI):
1. PySide6-окно по визуальному контракту (ARCHITECTURE §4, макет
   `docs/mockups/settings_mockup_v2.png`): тёмная тема Paseo (токены взять из
   gimbal-stability `src/gimbal_stability/app/theme.py` — скопировать как
   `src/steadycolor/app/theme.py` с provenance-заголовком), карточка опций слева
   (мастер-галочка ICS/IG по умолчанию ВЫКЛ; подпункты «только пустые поля» и
   «dry-run отчёт» неактивны при выключенном мастере), таблица-превью справа
   (клип, текущий ICS, vendor/gamma/primaries, план или причина skip),
   статус-бар снизу; кнопки «Сканировать» (dry-run), «Применить», «Откатить».
2. Фоновый QThread для скана/записи; состояние кнопок по состоянию воркера;
   ошибки bridge показывать человекочитаемо (Free edition / Resolve не запущен).
3. Настройки — QSettings(org `steadycolor`, app `SteadyColor for Resolve`),
   ключи `auto_color/*`; гейтинг подпунктов как в макете.
4. Offscreen self-test GUI (pyside6-gui-selftest): открыть окно, проверить
   гейтинг мастер-галочки, сухое сканирование на синтетических файлах,
   скриншот в `reports/gui/`.
5. CLI уже есть (`python -m steadycolor.cli scan|preview|apply|undo`) — не
   ломать, покрыть связку GUI→plan→execute теми же mock-тестами.
6. Коммиты фокусные; после верификации обновить `docs/SESSION_HANDOFF.md`
   (создать) и остановить работу до приёмки владельца.

Критерий готовности v0.1: на живом Resolve (проект с S-Log3 клипами) «Сканировать»
показывает таблицу с детектом и планом, «Применить» при включённой галочке и
подтверждении пишет ICS только в пустые поля внутри mode-switch с ledger,
«Откатить» возвращает непустые before; все гейты зелёные.
