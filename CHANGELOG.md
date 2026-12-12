# Changelog / История изменений

Формат — [Keep a Changelog](https://keepachangelog.com/ru/1.1.0/); версии соответствуют
GitHub-релизам (тэги). Каждый релиз дополняет этот файл / Format follows Keep a Changelog;
versions match GitHub releases (tags). Every release updates this file.

## [Unreleased / В разработке]

## [0.2.9-dev] — 2026-12-12

> Неопубликованные промежуточные сборки под номером 0.2.8-dev заменены этой
> версией (правило владельца: каждая пересборка = новый номер, чтобы новую
> сборку было видно в интерфейсе). / Unpublished intermediate 0.2.8-dev builds
> are superseded by this version (owner rule: every rebuild gets a new number
> so it is visible in the UI).

### RU
- **DJI-дроны с `djmd`** (Mavic 3 Pro, O4P/Avata 2): дрон-раскладка color-mode в
  protobuf (`stream(2).unit(2).mode(3|4)`); фиксирован ложный профиль
  «D-Cinelike» на O4P (старый парсер читал посторонний varint по осмо-пути).
  Osmo 360 (`.OSV`), Sony a7 IV, Lumix-«G7» (реально V-Log) — покрываются
  существующими детекторами (проверено на живых файлах с NAS).
- **Честный skip для Sony Cine4** (уточнение V2): NRT `ex-cine4` — кривая не
  S-Log, примарисы S-Gamut3.Cine; точной пары ICS в Resolve нет, подстановка
  S-Log3 — чужая передаточная кривая; причина переформулирована точно.
- **Запись `Rec.709` для Panasonic Cinelike-D** (V2): P2 `CINELIKE_D`/`BT.709`
  (живой GH5-образец) — Cinelike D по мануалу GH5 — плёночная кривая с
  приоритетом DR (не лог), гамут точный → детект + запись голого гамута
  `Rec.709` (строка подтверждена live write-probe, §5.1; readback-нормализация
  — на живую контрольную пробу).
- **Разведка NAS** (только чтение): Air 2/2S, старые Mavic, Mini 3 Pro, Insta360,
  iPhone Blackmagic Cam — цветовых метаданных в контейнере нет (blocker, отчёт
  `reports/CAMERA-EXPANSION-RESEARCH-2026-12-12.md`); Canon/Fujifilm не найдены.
- **D-Log M → пресет `Rec.709 (Scene)`** (правки 2026-12-12 по живым пробам на
  проекте владельца): сертифицированной пары D-Log M в Resolve нет (probe
  отклоняет `DJI D-Gamut/D-Log M`); бывший гибрид `DJI D-Gamut` нормализуется
  в пару D-Log (кадры визуально неверны), а голый `Rec.709` не чинит уже
  испорченную Input Gamma. Запись пресета `Rec.709 (Scene)` в общем режиме +
  возврат режима гамму чинит (проба на Mavic 3 Pro / Avata 2: IG
  `DJI D-Log` → `Rec.709`); план для загрязнённого клипа пишет исправляющую
  запись, а не skip.
- **Откат и журнал** (живые дефекты 2026-12-12): откат выбирает режим записи по
  форме возвращаемого значения (пара/пресет — общий режим, голый гамут —
  отдельный; раньше всегда общий, и Resolve отклонял откат голых значений);
  журнал записей сливается между запусками (самое раннее `before`
  сохраняется) — повторный Apply не стирает undo-след предыдущих записей.

### EN
- **DJI drones with `djmd`** (Mavic 3 Pro, O4P/Avata 2): drone colour-mode layout
  (`stream(2).unit(2).mode(3|4)`); fixed a false "D-Cinelike" profile on O4P
  (the old parser read an unrelated varint on the Osmo path). Osmo 360 (`.OSV`),
  Sony a7 IV, the mislabelled "G7" Lumix (actually V-Log) — covered by existing
  detectors (verified on live NAS files).
- **Honest skip for Sony Cine4** (V2 wording): NRT `ex-cine4` — the curve is
  not S-Log and the primaries are S-Gamut3.Cine; Resolve has no exact ICS
  pair, and substituting S-Log3 is a different transfer curve.
- **`Rec.709` write for Panasonic Cinelike-D** (V2): P2 `CINELIKE_D`/`BT.709`
  (live GH5 sample) — per the GH5 manual Cinelike D is a film-like,
  non-log gamma with an exact BT.709 gamut → detection + a bare-gamut
  `Rec.709` write (live write-probe-proven string, §5.1; readback
  normalization awaits a live control run).
- **NAS survey** (read-only): Air 2/2S, older Mavics, Mini 3 Pro, Insta360,
  iPhone Blackmagic Cam — no colour metadata in the container (blocker, see
  `reports/CAMERA-EXPANSION-RESEARCH-2026-12-12.md`); no Canon/Fujifilm found.
- **D-Log M → `Rec.709 (Scene)` preset** (corrections 2026-12-12 from live
  probes on the owner's project): Resolve has no certified D-Log M pair (the
  probe rejects `DJI D-Gamut/D-Log M`); the former `DJI D-Gamut` hybrid
  normalizes to the D-Log pair (visibly wrong frames), and a bare `Rec.709`
  write does not repair an already-polluted Input Gamma. Writing the
  `Rec.709 (Scene)` preset in combined mode + restoring the mode does repair
  it (probe on Mavic 3 Pro / Avata 2: IG `DJI D-Log` → `Rec.709`); the plan
  now writes a fixing op for polluted clips instead of skipping them.
- **Revert and ledger** (live defects 2026-12-12): revert picks the write mode
  by the restored value's shape (pair/preset → combined, bare gamut →
  separate; it used to always use combined and Resolve rejected bare
  reverts); the write ledger now merges across runs (earliest `before`
  wins) — a repeat Apply no longer erases the undo trail of earlier writes.

### Планируется / Planned
- Sony `S-Gamut3/S-Log3` и `S-Gamut/S-Log2` — end-to-end живые пробы записи
- Живой write-cycle пресета `Rec.709 (Scene)` для D-Log M приложением на дроне (Mavic 3 Pro / Avata 2); образец дрона с D-Log
- Живая контрольная проба записи `Rec.709` (GH5 Cinelike-D) — readback-нормализация
- DJI D-Log2 — живой образец; colr/CICP — полный живой цикл (запись HDR)
- DJI Pocket 3 (без mp4 keys): WB/объектив из djmd frame-метаданных
- Canon / Fujifilm — детекторы T2 (ждут живых образцов)
- DMG с подписью Developer ID + нотаризация (сейчас ad-hoc)
- Windows-порт

## [0.2.7-dev] — 2026-12-10

### RU
- **Окно доната при Cmd+Q** (D33): перехват Quit-события приложения + `setQuitOnLastWindowClosed(False)` — при завершении через Cmd+Q/меню приглашение теперь успевает показаться и дождаться ответа (в v0.2.6-dev оно умирало вместе с выходом).
- **Журнал откатывается при частичной записи**: ledger сохраняется, если записана хотя бы одна операция, — даже когда часть клипов отклонена Resolve или режим `separateColorSpaceAndGamma` не восстановился (раньше успешные записи оставались без undo).
- **Undo проверяет project-guard**: откат в проект без RCM v2 / с auto color management теперь отказывается, как и запись; битый JSON журнала не роняет GUI/CLI, а сообщает честную ошибку.
- **Устойчивость**: один битый файл (усечённая таблица `stsz` у DJI и т.п.) больше не роняет всё сканирование; закрытие окна при работающем задании отменяет его и дожидается завершения вместо аварийного `SIGABRT` на выходе.
- **EN-интерфейс**: переведены статус после записи, GUARD-сообщения, ошибки подключения к Resolve и предупреждения совместимости (раньше в EN-режиме там оставался русский).
- **Доки**: описание colr/CICP приведено в соответствие с кодом (`Rec.2020 (Scene)` пишется и проверено живьём на iPhone HDR-образце); `tools/sync_core.py --check` больше не падает трейсбеком на исчезнувших файлах канона.

### EN
- **Donation prompt on Cmd+Q** (D33): the app Quit event is intercepted and `quitOnLastWindowClosed` is off — on Cmd+Q/menu quit the offer now survives long enough to be answered (in v0.2.6-dev it died with the quit).
- **Ledger survives partial writes**: the undo ledger is saved whenever at least one operation succeeded — even if some clips were rejected or the `separateColorSpaceAndGamma` mode was not restored (previously successful writes had no undo).
- **Undo checks the project guard**: undo into a non-RCM-v2 / auto-color-management project is refused like a write; a corrupted ledger file now yields an honest error instead of crashing GUI/CLI.
- **Robustness**: one malformed file (e.g. a truncated DJI `stsz` table) no longer aborts the whole scan; closing the window during a running job cancels it cooperatively and waits instead of aborting the process on exit.
- **EN UI**: apply status, GUARD messages, Resolve connection errors and compatibility warnings are translated now (they used to leak Russian in EN mode).
- **Docs**: colr/CICP description aligned with the code (`Rec.2020 (Scene)` is written and verified live on an iPhone HDR sample); `tools/sync_core.py --check` no longer tracebacks on canonical files that moved upstream.

## [0.2.6-dev] — 2026-12-10

### RU
- **Окно доната при закрытии** (порт из SteadyCard, D21): немодальный диалог «Вам нравится SteadyColor?» при закрытии главного окна (не блокирует и не мешает закрыть приложение); кнопка «Я уже поддержал» запоминается локально (honor system) и больше не показывает приглашение; ссылка оплаты — Prodamus payform (steadytakes.payform.ru), сумма любая на стороне платящего. Язык диалога следует языку приложения.

### EN
- **Donation prompt on close** (ported from SteadyCard, D21): non-modal "Enjoying SteadyColor?" dialog shown when the main window closes (never blocks quitting); "I already supported" is remembered locally (honor system) and suppresses the prompt afterwards; payment link is Prodamus payform (steadytakes.payform.ru) — any amount entered by the payer. Dialog language follows the app language.

## [0.2.5-dev] — 2026-12-10

### RU
- **Переименование ColorSetup → SteadyColor**: приложение теперь в одном семействе с SteadyTakes (и новым ingest-инструментом SteadyCard). GitHub-репозиторий переименован в `DeadMan911/steady-color` (старые ссылки редиректятся), пакет — `steadycolor`, бандл — `SteadyColor.app`. Настройки пользователей мигрируют автоматически (QSettings `ColorSetup` → `SteadyColor`, один раз при первом запуске).

### EN
- **Rename ColorSetup → SteadyColor**: the app now joins the SteadyTakes family (alongside the new SteadyCard ingest tool). GitHub repo renamed to `DeadMan911/steady-color` (old links redirect), package `steadycolor`, bundle `SteadyColor.app`. User settings migrate automatically (QSettings `ColorSetup` → `SteadyColor`, once on first launch).

## [0.2.4-dev] — 2026-12-09

### RU
- **Локализация:** миграция старого сохранённого значения `ru` (дефолт до 0.2.2) в режим «Как в системе», чтобы язык macOS применялся автоматически (на русской macOS результат остаётся русским).
- **DMG:** добавлен ярлык `/Applications` рядом с приложением для установки перетаскиванием.

### EN
- **Localization:** migrate the legacy saved `ru` default (pre-0.2.2) to “System default” so the macOS language is respected automatically (on a Russian macOS the result stays Russian).
- **DMG:** added an `/Applications` shortcut next to the app for drag-and-drop install.

## [0.2.3-dev] — 2026-12-09

### RU
- **Локализация:** для режима «Как в системе» при неопределённой/пустой системной локали (C/POSIX) теперь выбирается английский (вместо русского).

### EN
- **Localization:** in “System default” mode, an unknown/empty system locale (C/POSIX) now falls back to English (instead of Russian).

## [0.2.2-dev] — 2026-12-09

### RU
- **Локализация:** добавлен третий вариант «Как в системе» (по умолчанию) — язык интерфейса следует языку macOS; ручной выбор «Русский» / «English» сохранён.
- Настройка языка сохраняется (`system`/`ru`/`en`).

### EN
- **Localization:** added a third option “System default” (default) — the UI follows the macOS language; manual “Русский” / “English” selection remains.
- Language setting is persisted (`system`/`ru`/`en`).

## [0.2.1-dev] — 2026-12-08

### RU
- **Инспектор файла** — клик по строке в «Видеофайлы» открывает плавающую панель:
  Съёмка (WB, объектив, ISO, дата — лениво из контейнера), Формат (кодек, разрешение,
  FPS, длительность, битность + субдискретизация, контейнер, средний битрейт), Камера,
  Цвет (текущий ICS, профиль, действие/причина); «Копировать всё»
- **Теги контейнера (colr/CICP)** — новый источник профиля (ISO 23001-8 + QuickTime):
  Blackmagic .mov, Atomos, iPhone ProRes/HEVC. `Rec.2020 (Scene)` подтверждено живьём;
  HLG/PQ — честный skip. Семейство помечено как не полностью протестированное
- **DMG** с двуязычной (RU/EN) HTML-инструкцией по установке
- Гейт-аудит qwen4-max: P1 — порядок детекторов (colr маскировал vendor-профили) —
  исправлен + регрессионный тест; EN-словарь дополнен и покрыт тестом полноты;
  Undo заблокирован при tamper наряду с Apply
- Маппинг Rec.2020 SDR (`Rec.2020 (Scene)`) — живая проверка на iPhone HDR-образце

### EN
- **File inspector** — click a video-file row for a floating panel: Capture (WB, lens,
  ISO, date — lazy container read), Format (codec, resolution, FPS, duration, bit depth
  + chroma sampling, container, avg bitrate), Camera, Colour (current ICS, detected
  profile, action/reason); “Copy all”
- **Container tags (colr/CICP)** — new profile source (ISO 23001-8 + QuickTime):
  Blackmagic .mov, Atomos, iPhone ProRes/HEVC. `Rec.2020 (Scene)` verified live;
  HLG/PQ honest skip. Family marked not fully live-tested
- **DMG** with a bilingual (RU/EN) HTML install guide
- qwen4-max gate audit: P1 — detector order (colr masked vendor profiles) — fixed with
  a regression test; EN dictionary completed with a coverage test; Undo now blocked on
  tamper alongside Apply
- Rec.2020 SDR mapping (`Rec.2020 (Scene)`) — live-verified on an iPhone HDR sample

## [0.2.0-dev] — 2026-12-08

### RU
- **Инспектор метаданных** — первая версия плавающей панели (Съёмка/Формат/Камера/Цвет)
- **colr/CICP-детектор** — спекционный, только детект (HDR → skip)
- **RU/EN переключатель** — живой перевод, без перезапуска (display-layer словарь)
- **О программе** — окно с версией, назначением и ссылками (репозиторий, релизы,
  SteadyTakes)
- **Защита целостности** — бандл проверяет ad-hoc подпись; повреждение → блокировка записи
- Только видеофайлы в превью/скане (таймлайны/стиллы/аудио отфильтрованы)
- Переподключение сессии при смене проекта (лечит «нет пути к файлу»)
- Компактная редакция текстов GUI; версиональные папки сборок `tools/builds/v<версия>/`

### EN
- **Metadata inspector** — first version of the floating panel (Capture/Format/Camera/
  Colour)
- **colr/CICP detector** — spec-derived, detection-only (HDR → skip)
- **RU/EN switch** — live retranslation, no restart (display-layer dictionary)
- **About window** — version, purpose, links (repository, releases, SteadyTakes)
- **Integrity gate** — the bundle verifies its ad-hoc signature; tamper blocks writes
- Video files only in preview/scan (timelines/stills/audio filtered out)
- Session reconnect on project switch (fixes “no file path” rows)
- Compact GUI copy revision; version-scoped build folders `tools/builds/v<version>/`

## [0.1.0-dev] — 2026-12-08

### RU
- Первая сборка GUI (Gate 2): окно по макету v3, QSettings, воркеры, версионный гейт
- Детект Sony NRT XML + маппинг ICS + планировщик + слой записи (guard/mode-switch/
  ledger/revert) + CLI `scan|preview|apply|undo`
- Живая проверка вендоров: Sony a7S III (`S-Gamut3.Cine/S-Log3`), Panasonic GH7
  (`Panasonic V-Gamut/V-Log`), DJI D-Log (`DJI D-Gamut/D-Log`), BRAW (детект слейта)
- Гибридная запись DJI D-Log M: ICS `DJI D-Gamut` (отдельный режим) + IG `Rec.709`
- Честный skip для DJI D-Log M / Cinelike / HLG и «Project»-значения

### EN
- First GUI build (Gate 2): mockup-v3 window, QSettings, workers, version gate
- Sony NRT XML detection + ICS mapping + planner + write layer (guard/mode-switch/
  ledger/revert) + CLI `scan|preview|apply|undo`
- Live vendor verification: Sony a7S III, Panasonic GH7, DJI D-Log, BRAW slate
- DJI D-Log M hybrid write: ICS `DJI D-Gamut` (separate mode) + IG `Rec.709`
- Honest skips for DJI D-Log M / Cinelike / HLG and the “Project” value
