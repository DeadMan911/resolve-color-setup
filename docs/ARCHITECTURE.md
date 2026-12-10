# Архитектура и анализ разделения (2026-12-08)

## 1. Миссия и границы

SteadyColor for DaVinci Resolve назначает клипам медиапула **Input Color Space /
Input Gamma** по метаданным видеофайла (гамма/гамут съёмки), для любого вендора,
у которого эти метаданные доказуемо читаются из контейнера. Граница предмета:
**цветовые метаданные контейнеров** — не гироскопы, не стабильность, не таймлайны.

Причина выделения из SteadyTakes (решение владельца 2026-12-08): цветовые
метаданные пишут многие камеры (Sony, DJI, Canon, Panasonic, Fujifilm, BMD),
домен развивается своим темпом (новые камеры/профили), а смешивание с
gyro-продуктом размывает и продукт, и тесты, и переносимость билдов.

## 2. Что перенесено из gimbal-stability (carry-over)

| Артефакт | Источник (commit) | Куда | Зачем |
|---|---|---|---|
| Слой записи в медиапул (ops/plan/ledger/guard/mode-switch/revert) | `resolve_pool_write.py` @ eca1446 | `src/steadycolor/pool_write.py` (vendor) | единственно проверенный живой безопасный путь записи ICS |
| Сканер Sony NRT XML (боксы `nrtm`/`meta`) | `sony_nrt.py` @ 0314d77 | `src/steadycolor/detect/sony_scan.py` (vendor) | детект gamma/primaries без exiftool, <10 мс/файл |
| Планировщик авто-цвета (only-empty, skip-reasons) | `pool_autocolor.py` @ 0314d77 | `src/steadycolor/plan.py` (переработан под реестр вендоров) | семантика v1, утверждённая комитетом |
| Протокол живой проверки API | `reports/RESEARCH-RESOLVE-METADATA-2026-12-07.md` + аддендум 2026-12-08 | `docs/RESOLVE-WRITE-API-PROTOCOL.md` | факты: ключи, mode-switch, guard, ledger |
| Макет интерфейса (две карточки, гейтинг подпунктов) | макет v2 (offscreen-рендер темы SteadyTakes) | `docs/mockups/settings_mockup_v2.png` | визуальный контракт GUI |
| Паттерны: mock-транспорт в тестах, dry-run-first, ledger/revert, QSettings-гейтинг | тесты/код SteadyTakes | tests/, будущий GUI | одинаковый интерфейс и дисциплина |

## 3. Что НЕ перенесено (drop) и почему

| Блок SteadyTakes | Причина отказа |
|---|---|
| telemetry_parser, gyro/IBIS/accel, Phase V/VI, model.ClipStability, classifier | гиродомен; цвету не нужен |
| numpy, matplotlib | нет числовых массивов и графиков |
| OTIO/DRT, resolve_apply (MCP-таймлайн), timeline-маркеры | пишем только в media pool items через Scripting API |
| media_cache, track_profiles, cut planner, segment/timing | артефакты анализа стабильности |
| license, updater, about | продукт-обвязка SteadyTakes; здесь своя позднее |
| preflight IMU, export_decisions | фичи SteadyTakes ( gyro-данные ) |
| window.py-монолит | новый GUI строится заново, малый (одна страница) |

Итоговые зависимости ядра: **stdlib**. GUI: **+ PySide6**. Никаких numpy/otio/
telemetry_parser/matplotlib/exiftool.

## 4. Интерфейс (визуальный контракт)

Схожий с SteadyTakes язык (Paseo dark theme: surface #282c34/#2f333d, accent
#3b6fcf, radius 8/12, sectionHeader/hint/meta):
- одна страница: слева карточка опций (мастер-галочка «Применять ICS/IG»
  по умолчанию ВЫКЛ + подпункты «только пустые поля», «dry-run отчёт»; выключил
  мастер — подпункты неактивны и работа не делается), справа таблица-превью
  (клип, текущий ICS, детект, план/причина skip), внизу статус-бар;
- кнопки: «Сканировать» (dry-run), «Применить» (после превью, с журналом),
  «Откатить» (по журналу);
- CLI-эквивалент: `scan` (без Resolve), `preview`, `apply`, `undo`.

## 5. Реестр вендоров (tier-модель детекта)

- **T1 — контейнерные теги, доказуемо (готово, живые образцы 2026-12-08)**:
  - **Sony** — NRT XML в `nrtm`/`meta` → `S-Gamut3.Cine/S-Log3` и др.;
  - **Panasonic** — P2 `ClipMain` XML в `meta/xml ` (`CaptureGamma/CaptureGamut`),
    запись `Panasonic V-Gamut/V-Log` подтверждена живьём;
  - **DJI** — `moov/meta` keys (`com.dji.camera.ColorGammaSxS`) и `djmd` protobuf
    (`stream_meta.color_mode`). Два протокола записи: D-Log → парная строка
    `DJI D-Gamut/D-Log` (общий режим, Resolve сам ставит IG `DJI D-Log`);
    D-Log M → гибрид `DJI D-Gamut` (отдельный режим; readback нормализуется
    к имени пары, IG остаётся `Rec.709`). D-Log2 → `DJI D-Gamut2/D-Log2`
    (write-probe; файла-образца пока нет).
  - **Blackmagic RAW** — слейт в хвостовом `moov/meta` (`viewing_gamma`,
    `viewing_bmdgen`): только детект, запись не нужна — Resolve выводит
    поколение из этих же тегов (проверено: ICS `Broadcast Film Gen 4`,
    IG `Film Gen 5`).
- **T2 — вендорские боксы/XMP, нужны живые образцы**: Canon (C-Log2/3),
  Fujifilm (F-Log). Добавляются только с реальным файлом-образцом и тестом.
- **T3 — имена файлов/сайдкары**: **запрещены** (недоказуемо).
Неизвестно → skip с человекочитаемой причиной в отчёте; угадывание запрещено.

## 6. Синхронизация vendor-кода

`tools/sync_core.py` копирует канон из `../gimbal-stability` (путь настраивается),
ставит provenance-заголовок с commit-хэшем источника и печатает diff-сводку.
Канон слоя записи остаётся в SteadyTakes (там он нужнее и больше покрыт);
расхождения фиксируются здесь, в §6 приложения к этому файлу.

### 6.1. Известные расхождения с каноном

1. `pool_write.py`, revert-ветка ICS (комитет 2026-12-08,
   `reports/COMMITTEE-ICS-IG-MODE-SWITCH-2026-12-08.md`, §D2): (а) при неудачном
   переключении режима и непустом `before` ошибка не добавлялась — откат тихо
   проваливался; (б) `finally` не проверял результат восстановления режима — нет
   `guard_error` (в отличие от `execute_plan`). Исправлено локально; канон
   `resolve_pool_write.py` в gimbal-stability содержит те же дефекты —
   предложить апстрим при следующей синхронизации.

## 7. Риски и открытые вопросы (из протокола)

1. Revert ICS в пустое значение не подтверждён API (undo честен только для
   непустых «before») — UI/CLI обязаны предупреждать.
2. Запись pool-level видна во всех таймлайнах проекта (после SteadyTakes 1.9.2
   таймлайны ссылаются на оригиналы) — радиус поражения осознан, guard+ledger.
3. Guard: только RCM v2 + isAutoColorManage=0; ACES/другие — отказ с объяснением.
4. Внешний scripting — только Resolve Studio.
5. Клип в нескольких таймлайнах — поведение записи не исследовано (не мешает:
   пишем в pool item, не в таймлайн).

## 8. Quality gate

ruff check + ruff format --check + mypy + pytest -q перед каждым коммитом;
GUI — offscreen self-test (pyside6-gui-selftest); билды — check_portability по
образцу SteadyTakes. Публикация — только после ручной приёмки владельца.

## 9. GUI (Gate 2, реализовано 2026-12-08)

| Модуль | Роль |
|---|---|
| `app/window.py` | одно окно: карточка опций, превью медиапула, статус-бар; мастер-галочка OFF по умолчанию; семейства гейтятся реестром |
| `app/settings.py` | QSettings (`options/*`, `families/*`); `NEEDS_SAMPLE` принудительно OFF |
| `app/workers.py` | QThread-обёртка: все вызовы Resolve — вне UI-потока |
| `app/service.py` | scan/write через общий `plan` + `pool_write` (один код-путь с CLI) |
| `app/main.py` | entry point `steadycolor-gui` (`python -m steadycolor.app`) |
| `compat.py` | версионный гейт: macOS 14.4+ / Python 3.10–3.15 / PySide6 6.12.x / Resolve 19.1+; предупреждения в статус-баре |

Проверка: offscreen-тесты проходят путь scan → dry-run → apply (mode-switch +
ledger) → undo на фейковом пуле; реальные скриншоты окна —
`docs/mockups/app_v0_1_idle.png`, `app_v0_1_scanned.png` (`tools/capture_gui.py`).
