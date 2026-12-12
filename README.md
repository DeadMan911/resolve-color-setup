# SteadyColor for Resolve

[![version](https://img.shields.io/badge/version-0.2.8--dev-blue)]()
[![platform](https://img.shields.io/badge/platform-macOS%2015%2B%20Apple%20Silicon-black)]()
[![resolve](https://img.shields.io/badge/DaVinci%20Resolve-19.1%2B%20Studio-9c0)]()
[![changelog](https://img.shields.io/badge/changelog-CHANGELOG.md-7eaaeb)](CHANGELOG.md)

**EN:** SteadyColor assigns **Input Color Space / Input Gamma** to DaVinci Resolve
media-pool clips by reading the *video file's own container metadata* — no
guessing, no filename hacks. PySide6 GUI + CLI, ledger with undo.

**RU:** Назначение клипам медиапула **Input Color Space / Input Gamma** по
метаданным видеофайла (гамма/гамут съёмки), мульти-вендорно, без угадывания.
Выделен из gimbal-stability (SteadyTakes) 2026-12-08: цветовые метаданные —
домен многих камер, а не гироскопов. Анализ разделения: `docs/ARCHITECTURE.md`.

## Скриншоты (реальные, offscreen)

<p>
  <img src="docs/mockups/app_v0_1_scanned.png" width="49%" alt="RU превью после скана">
  <img src="docs/mockups/app_v0_1_scanned_en.png" width="49%" alt="EN preview after scan">
</p>
<p>
  <img src="docs/mockups/app_v0_1_idle.png" width="49%" alt="RU стартовый экран">
  <img src="docs/mockups/app_v0_1_idle_en.png" width="49%" alt="EN idle">
</p>

## Поддержка вендоров

| Семейство | Источник детекта | Запись ICS | Статус |
|---|---|---|---|
| Sony | NRT XML (`meta`/`nrtm`) | `S-Gamut3.Cine/S-Log3` и др.; Cine4 — честный skip | ✅ проверено живьём (FX3, a7S III, a7 IV) |
| Panasonic | P2 `ClipMain` XML | `Panasonic V-Gamut/V-Log`; Cinelike-D → голый `Rec.709` | ✅ проверено живьём (GH7, GH5) |
| DJI | mp4 keys + `djmd` protobuf (Osmo и дрон-раскладки) | `DJI D-Gamut/D-Log`, гибрид `DJI D-Gamut` для D-Log M | ✅ проверено живьём (Pocket 3/4P, Osmo Nano, Osmo 360, Mavic 3 Pro, O4P/Avata 2) |
| Blackmagic RAW | слейт в `moov/meta` | не пишем — Resolve ставит поколение сам | ✅ проверено живьём |
| colr/CICP | ISO 23001-8 + QuickTime `colr` (`nclc`/`nclx`) | `Rec.2020 (Scene)` для Rec.2020 SDR; прочие пары — skip с причиной | ✅ **проверено живьём** (iPhone HDR-образец, 2026-12-08) |

Canon / Fujifilm — ждут живых образцов (T2, выключены в GUI). Insta360 (X4, Go 3S) и
старые DJI-дроны (Air 2/2S, Mavic 2 Pro, Mini 3 Pro) — в контейнерах нет цветовых
метаданных, честный skip; подробности — `reports/CAMERA-EXPANSION-RESEARCH-2026-12-12.md`.

## История изменений / Changelog

См. [CHANGELOG.md](CHANGELOG.md) — каждая версия GitHub-релизов дублируется там
(RU+EN) / See [CHANGELOG.md](CHANGELOG.md) — every GitHub release is mirrored
there (RU+EN).

## Принципы

- Мастер-выключатель «Применять ICS/IG» выключен по умолчанию; запись — только
  после явного включения, поверх сухого отчёта.
- Медиафайлы **никогда** не изменяются — только метаданные пула через
  `SetClipProperty` с guard, журналом и откатом.
- Неподтверждённые профили не пишутся: честная причина skip в отчёте.
- Переключение RU/EN в один клик; сборка проверяет собственную кодовую
  подпись и блокирует запись при повреждении бандла.
- Связанный проект автора: [SteadyTakes](https://steadytakes.com).

## Быстрый старт (CLI)

```bash
PY=.venv/bin/python                        # uv venv, PySide6 6.12 (см. reports/)
$PY -m steadycolor.cli scan /path/to/shoot        # детект без Resolve
$PY -m steadycolor.cli scan --families sony /path/to/shoot   # только выбранные семейства
$PY -m steadycolor.cli preview                    # dry-run по медиапулу
$PY -m steadycolor.cli apply                      # запись + ledger
$PY -m steadycolor.cli undo                       # откат по ledger
```

(запуск из корня репозитория: пакет лежит в `src/`, для CLI добавить
`PYTHONPATH=src` или установить `pip install -e .`)

## Быстрый старт (GUI)

```bash
PYTHONPATH=src $PY -m steadycolor.app        # окно настроек (Resolve можно не запускать)
```

Мастер-галочка «Применять ICS / IG» по умолчанию выключена: «Сканировать»
всегда даёт только dry-run превью. Запись включается вручную, журнал
(`~/.steadycolor/ledger`) позволяет откатить последнее применение.

## Разработка

```bash
$PY -m pytest -q
$PY -m ruff check src tests && $PY -m ruff format --check src tests
$PY -m mypy src
$PY tools/sync_core.py --check     # дрейф vendor-кода относительно канона
```

Публикация — только после ручной приёмки владельца.

## Лицензия / License

**SteadyColor for DaVinci Resolve** — бесплатная beta. Исходники открыты для чтения (не open source).
Подробности — в файле [LICENSE](LICENSE).
