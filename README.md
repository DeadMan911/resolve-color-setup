# ColorSetup for DaVinci Resolve

Назначение клипам медиапула **Input Color Space / Input Gamma** по метаданным
видеофайла (гамма/гамут съёмки), мульти-вендорно, без угадывания.
Выделен из gimbal-stability (SteadyTakes) 2026-12-08: цветовые метаданные —
домен многих камер, а не гироскопов. Анализ разделения: `docs/ARCHITECTURE.md`.

## Статус

- Ядро готово и покрыто тестами: детект Sony NRT XML, Panasonic P2 XML, DJI
  (mp4 keys + djmd protobuf), Blackmagic RAW slate (<20 мс/файл), маппинг
  профилей → ICS, планировщик (только пустые / исправление неверных + skip-reasons),
  слой записи с guard/mode-switch/ledger/revert, CLI `scan|preview|apply|undo`.
- GUI v0.1 (Gate 2) готов: окно по макету v3, QSettings, воркеры, версионный
  гейт; offscreen-тесты и реальные скриншоты — `docs/mockups/app_v0_1_*.png`.
- Целевое окружение: macOS 15+ / Apple Silicon / Resolve 19.1+ / PySide6 6.12.x;
  факт проверки и гейт — `docs/version-matrix.md` §5.
- Вендоры (проверено на живых образцах 2026-12-08): **Sony** — NRT XML;
  **Panasonic** — P2 XML, запись `Panasonic V-Gamut/V-Log` ✅; **DJI** — mp4 keys
  и djmd: D-Log → `DJI D-Gamut/D-Log` ✅, D-Log M → гибрид `DJI D-Gamut` +
  IG `Rec.709` ✅ (отдельного ICS для D-Log M в Resolve нет, гамут пишется
  в отдельном режиме); **Blackmagic RAW** — детект слейта, Resolve ставит
  поколение сам, не пишем. **Sony a7S III** проверен живьём: NRT XML →
  `S-Gamut3.Cine/S-Log3` ✅. **Canon/Fujifilm** — T2, ждут живой образец; в GUI
  выключены. Гейтинг: CLI `--families`, в GUI — галочки по реестру
  (`NEEDS_SAMPLE` недоступны).

## Быстрый старт (CLI)

```bash
PY=.venv/bin/python                        # uv venv, PySide6 6.12 (см. reports/)
$PY -m colorsetup.cli scan /path/to/shoot        # детект без Resolve
$PY -m colorsetup.cli scan --families sony /path/to/shoot   # только выбранные семейства
$PY -m colorsetup.cli preview                    # dry-run по медиапулу
$PY -m colorsetup.cli apply                      # запись + ledger
$PY -m colorsetup.cli undo                       # откат по ledger
```

(запуск из корня репозитория: пакет лежит в `src/`, для CLI добавить
`PYTHONPATH=src` или установить `pip install -e .`)

## Быстрый старт (GUI)

```bash
PYTHONPATH=src $PY -m colorsetup.app        # окно настроек (Resolve можно не запускать)
```

Мастер-галочка «Применять ICS / IG» по умолчанию выключена: «Сканировать»
всегда даёт только dry-run превью. Запись включается вручную, журнал
(`~/.colorsetup/ledger`) позволяет откатить последнее применение.

## Разработка

```bash
$PY -m pytest -q
$PY -m ruff check src tests && $PY -m ruff format --check src tests
$PY -m mypy src
$PY tools/sync_core.py --check     # дрейф vendor-кода относительно канона
```

Публикация — только после ручной приёмки владельца.
