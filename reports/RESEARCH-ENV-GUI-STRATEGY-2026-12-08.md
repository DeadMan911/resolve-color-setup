# Стратегия окружения и GUI v0.1: исследование, варианты, макеты (2026-12-08)

> Отчёт по запросу владельца: своё окружение «по аналогии, меняя только нужное»,
> floor от точки подключения (Resolve Scripting API), задел под Windows,
> мульти-вендорный детект с галочками по семействам, рендеры GUI без балласта
> старого приложения. Исходная матрица фактов: `docs/version-matrix.md`.

## Суть

Создано собственное окружение проекта (uv + Python 3.12.16 + PySide6 **6.8.3 LTS**): от gimbal-stability изменён только PySide6 (6.12 → 6.8 LTS ради floor), все инструменты тестов сохранены. Floor определён «снизу вверх»: наш протокол записи (mode-switch RCM v2) живёт начиная с Resolve 19.1, а Resolve 19 требует macOS 13 → приложение целим на **macOS 13+ (Intel + Apple Silicon)**. Спроектирован реестр семейств камер с гейтингом по tier (T2 включаются только после живого образца) и отрисованы макеты GUI v0.1: `docs/mockups/settings_mockup_v3_{idle,scanned}.png`. Осталось решить владельцу: подтвердить вариант floor, семантику dry-run при выключенном мастере, есть ли BMD-образцы, и когда начинать Windows-порт.

## 1. Логика floor — от точки подключения вниз

Приложение подключается к Resolve Scripting API и пишет Input Color Space через
протокол mode-switch (`separateColorSpaceAndGamma` 1→0→1 в `finally`, guard
RCM v2 + isAutoColorManage=0, ledger). Минимальный поддерживаемый Resolve
определяет минимальный macOS:

| Шаг | Факт | Источник |
|---|---|---|
| Протокол валидирован | Resolve 21.2.1.7 Studio, проект 132 клипа FX3 S-Log3 | `docs/RESOLVE-WRITE-API-PROTOCOL.md` (живая проверка) |
| `separateColorSpaceAndGamma` в UI/API | подтверждён в Resolve **19.1** Reference Manual (Color Management) | см. `docs/version-matrix.md` §1b |
| Минимальный Resolve с RCM v2-семантикой | гипотеза: **19.1** (программное имя `davinciYRGBColorManagedv2` в публичных release notes не зафиксировано) | §1b, помечено НЕ ПОДТВЕРЖДЕНО |
| Resolve 19 системные требования | **macOS 13 Ventura** (Intel + Metal и Apple Silicon; Free/Studio одинаково) | §1a |
| Внешний scripting | **только Studio**, на macOS и Windows одинаково | §1d |

Вывод: **floor = macOS 13**, покрывает Resolve 19.1–21 (21 — только Apple
Silicon, macOS 15). Важно: guard отказобезопасен — если на конкретной сборке
строка color science не совпадёт, приложение откажется с объяснением, а не
запишет что-то неправильное. Поэтому гипотеза «19.1+» низкорисковая; для её
подтверждения нужна одна живая проверка на Resolve 19/20, если эти версии
важны владельцу.

## 2. Матрица версий (ключевые строки)

Полная матрица с URL первоисточников: `docs/version-matrix.md`.

| Компонент | Вариант A «широкий floor» (принят) | Вариант B «современный» |
|---|---|---|
| macOS | **13 Ventura+** (Intel + AS) | 15 Sequoia+ (AS) |
| DaVinci Resolve | 19.1–21.x Studio | 21.x Studio |
| Python | **3.12.16** (установщики python.org: macOS 10.9+) | 3.12/3.13 |
| PySide6 | **6.8.3 LTS** (wheel `macosx_12_0_universal2`, min macOS 12, standard support ~2027) | 6.12 (min macOS 14.4, как в gimbal-stability) |
| pytest / ruff / mypy | 9.2.0 / 0.17.5 / 2.4.1 — те же, что в gimbal-stability | те же |
| Создание venv | uv (как в gimbal-stability) | uv |

Почему не 6.5 LTS: standard support закончился 2026-04-03 (extended платно).
Почему не 6.7.3: линия не LTS, min macOS 11 не даёт прироста против floor
macOS 13 (Resolve 19 там всё равно не работает). Почему не 6.9+/6.12:
поднимают floor без LTS-гарантий; gimbal-stability на 6.12 — осознанный
выбор «текущего Mac», нам нужен охват.

## 3. Новое окружение: что сохранено, что изменено

| Компонент | gimbal-stability | colorsetup | Решение |
|---|---|---|---|
| uv + Python 3.12.16 (Homebrew) | да | да | сохранено (опыт «Paseo»-проекта) |
| pytest 9.2.0, ruff 0.17.5, mypy 2.4.1 | да | да | сохранено |
| PySide6 | 6.12.0 | **6.8.3** | изменено: LTS-линия под floor |
| numpy / otio / opencv / matplotlib / fastapi | да | **нет** | ядро — stdlib (ARCHITECTURE §3) |
| pyinstaller | 6.22.3 (ad-hoc) | нет (позже, `build` extra) | не нужен для v0.1 |

Воспроизведение:

```bash
uv venv .venv --python /opt/homebrew/opt/python@3.12/bin/python3.12
uv pip install --python .venv/bin/python -e ".[gui]" "pytest==9.2.0" "ruff==0.17.5" "mypy==2.4.1"
```

`pyproject.toml`: gui-extra закреплён как `PySide6>=6.8,<6.9` (установка
`-e ".[gui]"` даёт ровно 6.8.3). Все четыре гейта проходят в новом venv:
ruff check / ruff format --check / mypy / pytest — 21 passed.

Релизные сборки (позже, не v0.1): в spec явно задать
`MACOSX_DEPLOYMENT_TARGET=12.0` + `LSMinimumSystemVersion: 13.0`; питон для
бандла — python.org-установщик или python-build-standalone (brew-питон может
тянуть brew-rpath; в gimbal-stability deployment target вообще не задан —
нам нужен явный). PySide6 6.8.3 wheel — universal2, т.е. Intel-сборка не
требует отдельного пайплайна.

## 4. Реестр семейств камер (мульти-вендорный детект)

Проект архитектуры (architect-агент, читать вместе с ARCHITECTURE §5):

- **`src/colorsetup/detect/registry.py`** (новый): `FamilyInfo(id, vendor_label, tier, status, detector, qsettings_key)`; `FamilyStatus`: `READY` / `NEEDS_SAMPLE`; каталог `FAMILIES`: sony (T1, READY), bmd (T1, детектор в разработке → NEEDS_SAMPLE до имплементации), dji/canon/panasonic/fujifilm (T2, NEEDS_SAMPLE).
- **`detect/__init__.py`**: `detect(path, *, enabled_families: frozenset[str] | None)`; `Detection` расширяется полями `family_id`, `skip_reason`. Побеждает первый доказавший профиль детектор; выключенное семейство → skip `«семейство X выключено»`, недоступное → `«нет живого образца»`.
- **`plan.py`**: `build_autocolor_plan(..., enabled_families=...)` — единственное изменение ядра.
- **`settings.py`** (новый): QSettings(org `colorsetup`, app `ColorSetup for Resolve`): `auto_color/enabled` (мастер, default False), `auto_color/only_empty` (True), `auto_color/dry_run_report` (True), `auto_color/family/<id>` (True для READY, False для NEEDS_SAMPLE).
- **CLI**: `scan|preview|apply --families sony[,bmd]` / без флага = все READY из настроек.
- **Добавление BMD (T1, по шагам)**: `bmd_scan.py` (ISO-BMFF `colr`, CICP: colour_primaries + transfer_characteristics) → `bmd.py` (Detector) → строка в `FAMILIES` → пары в `PROFILE_TO_ICS` (значения читаются с живого Resolve-проекта) → синтетический fixture + тест. Без живого образца mapping не угадываем — семейство остаётся NEEDS_SAMPLE.
- **T2-гейтинг**: галочка семейства активна только при `READY`; `--families dji` → предупреждение в stderr, не тихий пропуск.

Это ровно запрошенное «галочками выбирать семейства камер»: включённые
семейства ищут и применяют свои метаданные, остальные файлы идут в skip с
человекочитаемой причиной.

## 5. GUI v0.1 — макеты и состав

Рендеры (offscreen, PySide6 6.8.3, тема Paseo):

- `docs/mockups/settings_mockup_v3_idle.png` — старт: мастер **ВЫКЛ**, подпункты неактивны, таблица пустая, «Сканировать» — акцент.
- `docs/mockups/settings_mockup_v3_scanned.png` — после dry-run: мастер ВКЛ, подпункты активны, Sony включён, таблица показывает план/уже стоит/Rec.709/семейство выключено/не обнаружено, счётчики в статус-баре.

Гейтинг: мастер-галочка управляет подпунктами и кнопкой «Применить»;
«Сканировать» (dry-run) безопасен при выключенном мастере — превью без
записи (предложение, см. вопрос 2). Кнопки: idle → Сканировать (accent),
Применить/Откатить disabled; scanned → Применить (accent), Откатить по
наличию ledger. Воркеры — QThread (паттерн gimbal-stability: сигнал → UI,
никакой логики в потоке GUI); ошибки bridge (Free edition, Resolve не
запущен) — человекочитаемо в статус-баре.

**Из старого приложения не берём (gyro-домен, ARCHITECTURE §3):** таймлайн
`timeline_widget.py`, `_SegmentBar`/`_RingIndicator`, карточки
Distribution/Clips/Stability, matplotlib-плоты, OTIO/DRT-панели, лицензия,
updater, about, preflight IMU, export_decisions, мультистраничность.
**Берём только общие паттерны:** тема (`theme.py`, уже скопирована в
`src/colorsetup/app/theme.py` с provenance — из b32da93, вырезаны
timeline/plot/dock/slider секции, добавлен QCheckBox), QThread-воркеры,
QSettings-гейтинг (`_settings()`/`_cache_settings()`), карточки через
objectName, statusBar-QFrame, emptyState, offscreen-механика скриншотов
(`site_screenshots.py`).

Файловая структура GUI: `src/colorsetup/app/{theme,window,model,worker,settings,main}.py`.

## 6. Windows-портирование (задел, не реализация)

Кросс-платформенность решена выбором стека (PySide6 6.8 LTS: Windows 10+;
Resolve 19/20/21 на Win10 Creators Update+). Что заложено/потребуется:

1. `bridge.py` — вынести macOS-пути в `_platform_paths()` с dispatch по `sys.platform`; Windows: `RESOLVE_SCRIPT_API` = `%PROGRAMDATA%\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\`, `RESOLVE_SCRIPT_LIB` = `...\fusionscript.dll` (уже поддержаны env-оверрайды `RESOLVE_SCRIPT_API/RESOLVE_SCRIPT_LIB` — механизм тот же).
2. `IsStudio()`-проверка и guard — одинаковы на обеих платформах.
3. QSettings на Windows автоматически уходит в реестр — ключи не меняются.
4. Ledger `~/.colorsetup/` работает; для GUI рассмотреть `QStandardPaths.AppDataLocation`.
5. PyInstaller: Windows-спека рядом с macOS-спекой, `console=False`, иконка .ico.

Ядро (stdlib, без macOS-специфики) и все тесты с mock-транспортом
платформонезависимы — порт сводится к bridge-путям и упаковке.

## 7. Риски

| # | Риск | Уровень | Митигация |
|---|---|---|---|
| R1 | BMD `colr`: CICP-значения ≠ имена ICS в Resolve | высокий | mapping только после живой проверки; до тех пор NEEDS_SAMPLE |
| R2 | PySide6 6.8 на macOS 13: регрессии Qt | средний | offscreen self-test в цикле; пин минорной версии |
| R3 | Revert в пустое «before» не подтверждён API | средний | UI/CLI предупреждают; ledger помечает пустые before |
| R4 | Гипотеза floor 19.1 не проверена живьём | средний | guard отказобезопасен; при потребности в 19/20 — одна живая проверка |
| R5 | Windows-порт не тестирован | средний | v0.1 — macOS; Windows после приёмки, `_platform_paths()` заложить заранее |
| R6 | T2-семейства гниют без образцов | низкий | статус NEEDS_SAMPLE в реестре + тест, что галочки недоступны |

## 8. Открытые вопросы владельцу

1. **Floor**: подтвердить вариант A (macOS 13 / Resolve 19.1+ / PySide6 6.8 LTS), или нужен только Resolve 21 (тогда вернёмся на 6.12 как в gimbal-stability)?
2. **Dry-run при выключенном мастере**: «Сканировать» даёт превью всегда (безопасно) — ок? Или полный лок: без мастера никакой работы?
3. **BMD-образцы**: есть ли .braw/.mov с BMD-камеры? Без образца BMD остаётся NEEDS_SAMPLE после имплементации детектора.
4. **Resolve 19/20**: важна ли поддержка ниже 21? Если да — запланировать живую проверку guard/mode-switch на 19/20.
5. **Windows**: когда стартуем? `_platform_paths()` предлагаю заложить в v0.1 сразу.
6. **PyInstaller**: собираем .app в v0.1 или запуск из .venv до приёмки GUI?

## 9. Что сделано в этой итерации

- `.venv` — собственное окружение (uv 0.13.13, Python 3.12.16, PySide6 6.8.3 LTS, pytest 9.2.0, ruff 0.17.5, mypy 2.4.1); `-e .` установлен.
- `pyproject.toml` — gui-extra закреплён `PySide6>=6.8,<6.9`.
- `src/colorsetup/app/theme.py` — тема скопирована из gimbal-stability b32da93 с provenance, вырезано gyro-специфичное, добавлен QCheckBox.
- `tools/render_mockups_v3.py` + рендеры `docs/mockups/settings_mockup_v3_{idle,scanned}.png` (1100×680).
- `docs/version-matrix.md` — матрица версий с первоисточниками.
- Гейты в новом venv: ruff check / ruff format --check / mypy / pytest — все зелёные (21 passed).
- Не тронуто: ядро (`bridge/pool_write/plan/mapping/cli/detect`), `../gimbal-stability` (только чтение).

## 10. Решение владельца (2026-12-08, после вариантов §2)

Floor выбран смешанный: **macOS 15+ (только Apple Silicon) + заявленная поддержка Resolve 19.1+** (живая валидация — 21.2.1.7 Studio). Intel Mac не нужен.

Следствия и фактические изменения этой же итерации:

- **PySide6: 6.8.3 LTS → 6.12.0** (`PySide6>=6.12,<6.13` в `pyproject.toml`). Теперь окружение 1:1 с gimbal-stability — та же тема и те же GUI-паттерны, проверенные живьём на этой машине; исчезло последнее отличие от «опыта Paseo». Это ровно аргумент владельца: меньше вероятность новых багов (ни одной новой комбинации версий) и меньше работы (не проверяем вторую линию Qt).
- Упаковка (когда понадобится): arm64-only бандл, без universal2/Intel-плеча; `MACOSX_DEPLOYMENT_TARGET=15.0`, `LSMinimumSystemVersion: 15.0`.
- Resolve-плечо floor не меняется от macOS: валидировано 21.2.1.7; заявлено 19.1+ (mode-switch задокументирован в Reference Manual 19.1); на неподтверждённых версиях guard отказывается с объяснением, ничего не записывая.
- Вариант A (macOS 13 / Intel / PySide6 6.8 LTS) остаётся в §2 как исторический запасной: при потребности охвата старых машин — одна команда `uv pip install "PySide6==6.8.3"` и правка пина.

Гейты после смены линии: ruff / format / mypy / pytest (21 passed) — зелёные; рендеры `settings_mockup_v3_*.png` пересобраны на 6.12, пиксельная проверка темы пройдена.

Следующий шаг после решений §8: имплементация v0.1 GUI по gates 1–5
(реестр → settings → окно+воркеры → связка GUI→plan→execute на mock-тестах
→ offscreen self-test) и живая приёмка Gate 6 владельцем на Resolve.

## 11. Решения владельца по открытым вопросам §8 (2026-12-08)

1. **Dry-run при выключенном мастере — разрешён.** Сканирование — чистое
   чтение (детект + превью), запись по-прежнему только при включённом
   мастере. Дешёвая опция GUI, риск нулевой.
2. **BMD-образцы есть** (живые .braw/.mov; путь — по запросу). Детектор
   `colr`/CICP — следующий вендор; в реестре BMD: T1, `NEEDS_SAMPLE` до
   имплементации детектора и валидации на живых файлах.
3. **Windows — последний этап**, после отработки macOS. Дисциплина: не
   использовать заведомо непортируемые механизмы; bridge уже получил
   платформенный dispatch путей (commit «feat(bridge): platform path
   dispatch»), QSettings/ядро/тесты платформонейтральны.
4. **Упаковка .app — после визуальной приёмки GUI**: офскрин-рендеры и
   скриншоты на каждом шаге, чтобы владелец видел приложение до сборки.
5. **Маршрутизация моделей делегирования**: приоритет — провайдер
   **opencode-go**; oMLX — только крайний резерв (для комитетов/аудитов/
   архитектуры не использовать); члены комитета анализируют сами, без
   вложенных делегирований. Зафиксировано в `AGENTS.md` (автозагрузка для
   сессий в этой папке). Полное отключение oMLX-профилей в Paseo —
   глобальная настройка, отдельно по подтверждению владельца.
