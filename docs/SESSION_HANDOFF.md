# SESSION HANDOFF — SteadyColor for Resolve

Обновлено: 2026-12-12. Статус: **v0.2.7-dev опубликован** (GitHub «Latest», ассеты
`SteadyColor.app.dmg/.zip` + `SHA256SUMS.txt`) и принят владельцем; код запушен
(origin HEAD `5603214`). Сайт steadytakes.com/tools.html обновлён под SteadyColor
v0.2.7-dev (деплой + коммит steadytakes `f053986`). Локально лежат сборки
v0.2.7-dev и v0.2.9-dev (неопубликованная 0.2.8-dev локально удалена, осталась
в git-истории; правило владельца: каждая пересборка = новый номер версии);
все версии забэкаплены на QNAP в
`/share/CACHEDEV1_DATA/Backups/steady-color/builds-2026-12-10/` (SHA-256 проверены
на NAS), старые локальные сборки удалены (коммит `5603214`).
Флаги релизов (факт, `gh release list`): prerelease=true только у
v0.1.0-dev/v0.2.0-dev/v0.2.1-dev; v0.2.2-dev…v0.2.7-dev — обычные релизы. Гейты зелёные:
**122 теста**, ruff check/format, mypy. Цикл расширения камер 2026-12-12 (DJI-дроны,
Cinelike-D→Rec.709, V2; правки D-Log M→пресет Rec.709 (Scene), откат по форме
значения, слияние журнала) и сборка **v0.2.9-dev** — локально, ждут приёмки
владельца и пуша.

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
- **v0.2.7-dev** — D33 (перехват Quit + `setQuitOnLastWindowClosed(False)`)
  и закрытие находок глубокого гейта 2026-12-10: ledger при частичной записи,
  guard на undo, устойчивость детекторов, cancel воркера при закрытии, EN-доперевод,
  честный `sync_core --check`. Отчёт: `reports/GATE-DEEP-AUDIT-2026-12-10.md`.

## Что готово (актуальное состояние)

- **Релиз**: https://github.com/DeadMan911/steady-color/releases/tag/v0.2.7-dev
  (обычный релиз, не prerelease; ассеты `SteadyColor.app.dmg`, `SteadyColor.app.zip`,
  `SHA256SUMS.txt`; сборка лежит также в `tools/builds/v0.2.7-dev/`,
  ad-hoc подпись, `codesign --verify` passes). Предыдущие версии (v0.1.0…v0.2.6)
  локально удалены после бэкапа на QNAP (см. шапку); на GitHub их релизные ассеты сохранены.
- **v0.2.9-dev** — цикл расширения модельного ряда (разведка NAS): DJI-дроны с djmd
  (Mavic 3 Pro, O4P/Avata 2; фикс ложного D-Cinelike), запись `Rec.709` для Panasonic
  Cinelike-D, точная причина skip Sony Cine4; правки по живым пробам на проекте
  владельца: D-Log M → пресет `Rec.709 (Scene)` (чинит загрязнённую IG), откат
  по форме значения, журнал сливается между запусками. Отчёт:
  `reports/CAMERA-EXPANSION-RESEARCH-2026-12-12.md`. Сборка локальная, не опубликована.
- **Код**: ветка `main`, HEAD — цикл расширения камер + bump v0.2.9-dev (локально,
  не запушен); гейты — 122 теста, ruff check/format, mypy: зелёные.
- **Вендоры (детект + запись)**: Sony (NRT XML), Panasonic (P2 XML), DJI (keys + djmd;
  D-Log M → пресет `Rec.709 (Scene)` с 2026-12-12 вместо бывшего гибрида `DJI D-Gamut`),
  Blackmagic RAW (только детект —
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
- Отдельного ICS для DJI D-Log M в Resolve нет (probe отклоняет пару) — пишется пресет
  `Rec.709 (Scene)` общим режимом (живая проба 2026-12-12 чинит загрязнённую IG);
  живой write-cycle приложением — повторная проба владельца.
- colr/CICP: H.264 (avcC) не парсится (только hvcC); HDR PQ — только skip (строка ICS
  не подтверждена живой записью).

## Текущий исследовательский цикл (с 2026-12-12): расширение модельного ряда

Задача: найти на NAS исходники камер, ещё не исследованных SteadyColor, но потенциально
поддерживаемых; зафиксировать список камер; узнать (только по открытым источникам, без
выдумок) способ извлечения Input Color Space / Input Gamma; сопоставить с возможностями
приложения; при достаточной доказательной базе — реализовать детекторы/маппинги с тестами.
Отчёт: `reports/CAMERA-EXPANSION-RESEARCH-2026-12-12.md`.

- NAS (только чтение, ничего не изменять/удалять): `/Volumes/Sources`
  (nfs 192.168.1.100:/mnt/Sources/Sources) и `/Volumes/Sources-1`
  (nfs 192.168.1.140:/share/CACHEDEV1_DATA/Sources) — уже смонтированы.
- База «что уже поддерживается»: `docs/version-matrix.md` §5.1, `src/steadycolor/detect/`,
  `src/steadycolor/mapping.py`; GUI-заготовки Canon/Fujifilm ждут образцов (T2).

## Исследовательский цикл расширения модельного ряда (завершён 2026-12-12)

Разведка обоих NAS (только чтение) + правки кода. Отчёт:
`reports/CAMERA-EXPANSION-RESEARCH-2026-12-12.md`; факты —
docs/version-matrix.md §5.2. Кратко:

- **Реализовано:** DJI-дроны с `djmd` (Mavic 3 Pro, O4P/Avata 2) — новая
  дрон-раскладка color-mode (`stream(2).unit(2).mode(3|4)`) + фикс ложного
  «D-Cinelike» на O4P (старый парсер читал посторонний varint по осмо-пути);
  Osmo 360 `.OSV`, Sony a7 IV, Lumix-«G7» (реально V-Log) — покрываются
  существующими детекторами/маппингами. Sony Cine4 (`ex-cine4`) — детект +
  честный skip с точной формулировкой (кривая не S-Log, примарисы
  S-Gamut3.Cine, подстановка S-Log3 — чужая кривая).
- **V2 (решение владельца 2026-12-12):** Panasonic GH5 Cinelike-D
  (`CINELIKE_D`/`BT.709`) — детект + **запись голого гамута `Rec.709`**
  (Cinelike D — плёночная кривая с приоритетом DR по мануалу GH5, гамут
  точный; строка подтверждена live write-probe §5.1; readback-нормализация —
  на живую контрольную пробу). Отчёт — addendum §8
  `reports/CAMERA-EXPANSION-RESEARCH-2026-12-12.md`.
- **Blocker:** Air 2/2S, Mavic Pro/2 Pro/3 (не Pro)/Mini 3 Pro, Insta360
  (X4/Go 3S) — цветовых метаданных в контейнере нет; iPhone Blackmagic Cam
  ProRes — гамма в контейнере не пишется. Canon/Fujifilm на NAS не найдены.
- Гейты: 115 тестов, ruff, mypy — зелёные. Живых записей в Resolve в цикле
  не выполнялось (все строки уже live-verified §5.1).

## Бэклог дальше (по приоритету, требует решений/образцов)

1. Живой write-cycle приложением пресета `Rec.709 (Scene)` для D-Log M на дроне
   (Mavic 3 Pro / Avata 2) в тестовом проекте Resolve; живой образец дрона с D-Log
   (enum 2) для подтверждения пары `DJI D-Gamut/D-Log` (сейчас — гипотеза по аналогии
   с Osmo; бывший гибрид `DJI D-Gamut` для D-Log M снят, см. V3).
2. Живая контрольная проба записи `Rec.709` (GH5 Cinelike-D, V2) —
   подтвердить readback-нормализацию голого гамута и снять оговорку §8.1
   отчёта.
3. Sony `S-Gamut3/S-Log3` и `S-Gamut/S-Log2` — end-to-end живые пробы записи.
4. DJI D-Log2 — живой файл-образец; colr/CICP HDR PQ — живой .mov
   (iPhone/BMD) для подтверждения записи.
5. iPhone Blackmagic Cam: живой импорт в Resolve — что Resolve ставит сам.
6. DJI Pocket 3: WB/объектив из djmd frame metadata.
7. Canon / Fujifilm — образцы (на исследованных NAS их нет); Sony Cine4 с
   примарисами BT.709 — живой образец для возможной пары (отчёт §8.2).
8. Developer ID / нотаризация (DMG-упаковка готова, сейчас ad-hoc подпись).
9. Windows-порт (последним, по §11).
10. i18n: перейти от строковых ключей к константам + CI-проверка полноты перевода.

## Как запускать (шпаргалка)

- GUI: открыть `tools/builds/v0.2.9-dev/SteadyColor.app` (или `.dmg`) —
  Resolve должен быть запущен; первый запуск — ПКМ → «Открыть» из-за ad-hoc подписи.
- CLI: `PYTHONPATH=src .venv/bin/python -m steadycolor.cli scan|preview|apply|undo`.
- Гейты: `.venv/bin/python -m pytest -q && ruff check src tests tools && ruff format --check src tests && mypy src`.
- Сборка новой версии: поднять версию в `src/steadycolor/app/version.py` (+`pyproject.toml`,
  бейдж README; `steadycolor/__init__.py` читает версию из `app.version`) →
  `.venv/bin/python tools/build_app.py` → `.venv/bin/python tools/build_dmg.py` →
  `tools/builds/v<версия>/`.
