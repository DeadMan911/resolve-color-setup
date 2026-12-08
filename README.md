# ColorSetup for DaVinci Resolve

Назначение клипам медиапула **Input Color Space / Input Gamma** по метаданным
видеофайла (гамма/гамут съёмки), мульти-вендорно, без угадывания.
Выделен из gimbal-stability (SteadyTakes) 2026-12-08: цветовые метаданные —
домен многих камер, а не гироскопов. Анализ разделения: `docs/ARCHITECTURE.md`.

## Статус

- Ядро готово и покрыто тестами: детект Sony NRT XML (<10 мс/файл), маппинг
  профилей → ICS, планировщик (only-empty + skip-reasons), слой записи с
  guard/mode-switch/ledger/revert, CLI `scan|preview|apply|undo`.
- GUI v0.1 — следующий майлстоун (см. `PROMPT.md`).
- Вендоры: Sony готов (T1, NRT XML); BMD — T1, детектор `colr`/CICP в разработке
  (живые образцы у владельца есть); DJI/Canon/Panasonic/Fujifilm — T2, только по
  живым образцам. Гейтинг семейств: CLI `--families`, в GUI — галочки по реестру
  (`NEEDS_SAMPLE` недоступны до подтверждения образцом).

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

## Разработка

```bash
$PY -m pytest -q
$PY -m ruff check src tests && $PY -m ruff format --check src tests
$PY -m mypy src
$PY tools/sync_core.py --check     # дрейф vendor-кода относительно канона
```

Публикация — только после ручной приёмки владельца.
