# SESSION HANDOFF — SteadyColor for Resolve

Обновлено: 2026-12-10. Статус: **v0.2.6-dev опубликован** (GitHub «Latest»), но собран
**до D33-фикса** и содержит баг donate при Cmd+Q; **v0.2.7-dev** с D33 и правками
глубокого гейт-аудита (P1-1, P2-1…P2-6) собран локально, публикация — после приёмки
владельца. Флаги релизов (факт, `gh release list`): prerelease=true только у
v0.1.0-dev/v0.2.0-dev/v0.2.1-dev; v0.2.2-dev…v0.2.6-dev — обычные релизы. Гейты зелёные:
**110 тестов**, ruff check/format, mypy.

## Что изменилось после v0.2.0-dev (сессии 08–10.12)

- **v0.2.1-dev** — DMG-упаковка с двуязычной HTML-инструкцией установки
  (RU/EN), ярлык Applications; `CHANGELOG.md` (Keep a Changelog, RU+EN —
  зеркало GitHub-релизов); `LICENSE` (free beta, source-visible).
- **v0.2.2–v0.2.4-dev** — i18n-доделки: язык по умолчанию = системный
  (опция в настройках), fallback на EN при неизвестной локали,
  миграция legacy `ru` → system.
- **v0.2.5-dev** — переименование проекта и приложения
  **ColorSetup → SteadyColor** (бандл, сборки, релизные теги).
- **v0.2.6-dev** — donation-промпт при закрытии окна (порт SteadyCard D21);
  опубликованная сборка не содержит D33-фикса (donate умирает при Cmd+Q).
- **v0.2.7-dev** (текущая) — D33 (перехват Quit + `setQuitOnLastWindowClosed(False)`)
  и закрытие находок глубокого гейта 2026-12-10: ledger при частичной записи,
  guard на undo, устойчивость детекторов, cancel воркера при закрытии, EN-доперевод,
  честный `sync_core --check`. Отчёт: `reports/GATE-DEEP-AUDIT-2026-12-10.md`.

## Что готово (актуальное состояние)

- **Релиз**: https://github.com/DeadMan911/steady-color/releases/tag/v0.2.6-dev
  (обычный релиз, не prerelease; ассеты `SteadyColor.app.zip`, `SteadyColor.app.dmg`,
  `SHA256SUMS.txt`; сборка лежит также в `tools/builds/v0.2.6-dev/`,
  ad-hoc подпись, `codesign --verify` passes). Сборка **v0.2.7-dev** лежит локально
  в `tools/builds/v0.2.7-dev/` и ждёт ручной приёмки владельца перед публикацией.
- **Код**: ветка `main`, поверх `b9c3f17` (v0.2.6-dev) — D33 + гейт-правки;
  гейты — 110 тестов, ruff check/format, mypy: зелёные.
- **Вендоры (детект + запись)**: Sony (NRT XML), Panasonic (P2 XML), DJI (keys + djmd,
  гибрид D-Log M: ICS `DJI D-Gamut` отдельным режимом), Blackmagic RAW (только детект —
  Resolve ставит поколение сам). Все подтверждены живыми образцами (version-matrix §5.1).
- **colr/CICP** («Теги контейнера», ISO 23001-8): детект + запись `Rec.2020 (Scene)`
  для Rec.2020 SDR — ✅ проверено живьём на iPhone HDR-образце (2026-12-08,
  version-matrix §5.1); прочие пары — skip с причиной. Стоит последним в реестре,
  vendor-детекторы всегда приоритетнее.
- **GUI**: RU/EN живой переключатель (по умолчанию — системный язык, fallback EN);
  только видеофайлы в превью; инспектор метаданных по клику (Съёмка WB/объектив/ISO/дата —
  лениво; Формат с битностью/субдискретизацией/битрейтом/контейнером; Камера; Цвет) —
  панель вплотную к окну, у выбранной строки; «О программе» с ссылками (репозиторий,
  релиз, SteadyTakes); donation-промпт при закрытии; защита целостности
  (tamper → блокируются Apply **и** Undo); акцентные заголовки секций; иконка
  (гамут-треугольник, полный icns, выбрана комитетом — тай-брейкер qwen4-max).
- **Аудиты**: glm-5.3 (полный), qwen3.7-plus (контраст), qwen4-max (глубокий гейт
  2026-12-10, вердикт NO-SHIP до закрытия P1-1/P1-2) — все находки P1/P2 закрыты
  в v0.2.7-dev и перепроверены пробами аудитора; отчёт —
  `reports/GATE-DEEP-AUDIT-2026-12-10.md`. Иконка оценена комитетом (3 члена,
  тай-брейкер qwen4-max).

## Известные ограничения (осознанные, не баги)

- Sony: WB/фокусное в NRT XML отсутствуют → в инспекторе секция «Съёмка» пустая (без выдумок).
- DJI Pocket 3 (без mp4 keys): WB/объектив лежат в per-frame djmd — не парсятся (бэклог).
- «Project» (наследование от проекта) не пишется API Resolve — Undo честно сообщает.
- Отдельного ICS для DJI D-Log M в Resolve нет — пишется гибрид; колориметрическая
  scopes-проверка против официального DJI IDT не выполнялась (опционально).
- colr/CICP: H.264 (avcC) не парсится (только hvcC); HDR PQ — только skip (строка ICS
  не подтверждена живой записью).

## Бэклог дальше (по приоритету, требует решений/образцов)

1. Живые end-to-end пробы Sony `S-Gamut3/S-Log3` и `S-Gamut/S-Log2` (строки точны, запись
   этих значений живьём не документирована).
2. DJI D-Log2 — живой файл-образец для полного цикла; colr/CICP HDR PQ — живой .mov
   (iPhone/BMD) для подтверждения записи.
3. DJI Pocket 3: WB/объектив из djmd frame metadata.
4. Canon / Fujifilm — T2, ждут образцов.
5. Developer ID / нотаризация (DMG-упаковка готова, сейчас ad-hoc подпись).
6. Windows-порт (последним, по §11).
7. i18n: перейти от строковых ключей к константам + CI-проверка полноты перевода.

## Как запускать (шпаргалка)

- GUI: открыть `tools/builds/v0.2.7-dev/SteadyColor.app` (или `.dmg`) —
  Resolve должен быть запущен; первый запуск — ПКМ → «Открыть» из-за ad-hoc подписи.
- CLI: `PYTHONPATH=src .venv/bin/python -m steadycolor.cli scan|preview|apply|undo`.
- Гейты: `.venv/bin/python -m pytest -q && ruff check src tests tools && ruff format --check src tests && mypy src`.
- Сборка новой версии: поднять версию в `src/steadycolor/app/version.py` (+`pyproject.toml`,
  бейдж README; `steadycolor/__init__.py` читает версию из `app.version`) →
  `.venv/bin/python tools/build_app.py` → `.venv/bin/python tools/build_dmg.py` →
  `tools/builds/v<версия>/`.
