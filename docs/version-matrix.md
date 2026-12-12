# Матрица версий окружения: десктоп-приложение для DaVinci Resolve (macOS + Windows)

> Дата: 2026-12-08. Все факты из официальных первоисточников, где возможно.
> НЕ ПОДТВЕРЖДЕНО — помечены факты без прямого подтверждения первоисточником.

---

## 1. DaVinci Resolve

### 1a. Системные требования macOS

| Resolve | Мин. macOS | Примечание | Источник |
|---|---|---|---|
| 19.0 – 19.1.4 | **macOS 13 Ventura** | Free и Studio одинаково; Intel + Metal GPU допустим | [BMD Forum, Resolve 19 release](https://forum.blackmagicdesign.com/viewtopic.php?f=21&t=206895); [19.1.4 release](https://forum.blackmagicdesign.com/viewtopic.php?f=21&t=218025) |
| 20.0 – 20.3.2 | **macOS 14 Sonoma** | Free и Studio одинаково; Intel + Metal ещё допустим (до 20.3.2) | [BMD Forum, Resolve 20 release](https://forum.blackmagicdesign.com/viewtopic.php?f=21&t=222285); [20.3 release](https://forum.blackmagicdesign.com/viewtopic.php?f=21&t=230824) |
| 21.0 – 21.2.1 | **macOS 15 Sequoia** | **Apple Silicon only**; Intel Mac не поддерживается | [BMD Forum, Resolve 21 release](https://forum.blackmagicdesign.com/viewtopic.php?f=21&t=236904); [21.2.1 release](https://forum.blackmagicdesign.com/viewtopic.php?f=21&t=242039); [BMD Readme 21.2.1](https://www.blackmagicdesign.com/support/content/readme/41b257c64a734eef8e37cddfcde55377) |

### 1b. RCM v2 (`davinciYRGBColorManagedv2`) и `separateColorSpaceAndGamma`

| Факт | Статус | Источник |
|---|---|---|
| `separateColorSpaceAndGamma` (Use Separate Color Space and Gamma) — UI-настройка в Project Settings → Color Management | ✅ **Подтверждено в Resolve 19.1 Reference Manual** (описание в главе Project Settings) | [Resolve 19.1 Reference Manual (PDF)](https://documents.blackmagicdesign.com/UserManuals/DaVinci_Resolve_19_Reference_Manual.pdf), секция «Color Management» |
| `davinciYRGBColorManagedv2` — программное имя RCM v2 | ⚠️ **НЕ ПОДТВЕРЖДЕНО** в What's New / release notes Resolve 19. В release notes Resolve 19 термин «RCM v2» / `davinciYRGBColorManagedv2` явно не упомянут | [Resolve 19 What's New (BMD Forum)](https://forum.blackmagicdesign.com/viewtopic.php?f=21&t=206895); [New Features Guide (PDF)](https://documents.blackmagicdesign.com/SupportNotes/DaVinci_Resolve_19_New_Features_Guide.pdf) |
| `DaVinci YRGB Color Managed (Legacy)` — отдельный режим в Color science dropdown | ✅ **Подтверждено в Resolve 21.1 Reference Manual**: наличие «Legacy» означает, что новый RCM (v2) введён ранее; в 19.1 этого «Legacy» варианта ещё нет | [Resolve 21.1 Reference Manual (PDF)](https://documents.blackmagicdesign.com/UserManuals/DaVinciResolveReferenceManual.pdf); [Resolve 19.1 Reference Manual (PDF)](https://documents.blackmagicdesign.com/UserManuals/DaVinci_Resolve_19_Reference_Manual.pdf) |

**Вывод по 1b:** `separateColorSpaceAndGamma` доступен с Resolve 19 (подтверждено в 19.1 manual). Точный мажор, в котором появился `davinciYRGBColorManagedv2` как программный API-идентификатор, в публичных release notes не зафиксирован — **НЕ ПОДТВЕРЖДЕНО** для конкретной версии.

### 1c. `MediaPoolItem.SetClipProperty` — с какой версии

| Факт | Статус | Источник |
|---|---|---|
| `SetClipProperty` / `GetClipProperty` — часть Scripting API | ✅ **Давно**: документирован в Resolve 19.1 Reference Manual и в Scripting API Reference с перечислением ключей (`Input Color Space`, `FPS`, `Super Scale` и др.) | [Resolve 19.1 Reference Manual](https://documents.blackmagicdesign.com/UserManuals/DaVinci_Resolve_19_Reference_Manual.pdf); [Scripting API Wiki](https://wiki.dvresolve.com/developer-docs/scripting-api) |
| Минимальная версия Resolve для `SetClipProperty` | ⚠️ **НЕ ПОДТВЕРЖДЕНО** точно: API присутствовал задолго до 19; в release notes более ранних версий (16–18) не сверялось | |

### 1d. Внешний Python-скриптинг (out-of-process)

| Факт | Статус | Источник |
|---|---|---|
| Внешний Python-скриптинг (из отдельного процесса) — **Studio only** | ✅ **Подтверждено**: с Resolve 19.1 — `scriptapp("Resolve")` извне требует Studio; с 21.1 — весь Python-скриптинг переведён в Studio | [BMD Forum — v21.1 Advanced scripting Studio](https://forum.blackmagicdesign.com/viewtopic.php?f=44&t=239905); [Resolve Club — Scripting API guide](https://davinciresolveclub.com/davinci-resolve-scripting-api); [Agent Keyframes — Scripting guide](https://agentkeyframes.com/posts/lua-and-python-scripting-in-davinci-resolve-with-ai-agents) |
| Одинаково ли на macOS и Windows | ✅ **Да**: механизм идентичен (fusionscript.so / fusionscript.dll, DaVinciResolveScript module); разница только в путях | [Scripting API Wiki](https://wiki.dvresolve.com/developer-docs/scripting-api); [GitHub Gist — v20.3 API Reference](https://gist.github.com/nexoracontrol-ops/afd3fdf71337685fc003504c3832c89d) |

### 1e. Windows: поддерживаемые версии + путь к модулю скриптинга

| Resolve | Мин. Windows (x64) | Мин. Windows ARM | Источник |
|---|---|---|---|
| 19.x | **Windows 10 Creators Update** | Win 11 for ARM (Snapdragon X Elite) | [BMD Forum, Resolve 19](https://forum.blackmagicdesign.com/viewtopic.php?f=21&t=206895); [19.1.4](https://forum.blackmagicdesign.com/viewtopic.php?f=21&t=218025) |
| 20.x | **Windows 10 Creators Update** | Win 11 for ARM | [BMD Forum, Resolve 20](https://forum.blackmagicdesign.com/viewtopic.php?f=21&t=222285) |
| 21.x | **Windows 10 Creators Update** (рекомендовано Win 11) | Win 11 for ARM (Snapdragon X Elite / NVIDIA RTX Spark) | [BMD Forum, Resolve 21](https://forum.blackmagicdesign.com/viewtopic.php?f=21&t=236904); [21.2.1](https://forum.blackmagicdesign.com/viewtopic.php?f=21&t=242039) |

**Пути к модулю скриптинга на Windows:**

| Путь | Назначение | Источник |
|---|---|---|
| `%PROGRAMDATA%\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\` | RESOLVE_SCRIPT_API — API-модули и README | [Scripting API Wiki](https://wiki.dvresolve.com/developer-docs/scripting-api); [GitHub Gist](https://gist.github.com/nexoracontrol-ops/afd3fdf71337685fc003504c3832c89d) |
| `C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll` | RESOLVE_SCRIPT_LIB — библиотека bridge | [Scripting API Wiki](https://wiki.dvresolve.com/developer-docs/scripting-api) |
| `%PYTHONPATH%` должен содержать `%RESOLVE_SCRIPT_API%\Modules\` | Импорт `DaVinciResolveScript` | [Scripting API Wiki](https://wiki.dvresolve.com/developer-docs/scripting-api) |

---

## 2. PySide6 / Qt

### 2a. Минимальный поддерживаемый macOS для линий PySide6/Qt

| Qt / PySide6 | Мин. macOS (target) | Build env (Xcode / SDK) | Источник |
|---|---|---|---|
| 6.5.x (LTS) | **macOS 11** (Big Sur) | Xcode 13 (macOS 12 SDK) или выше | [Qt 6.5 Supported Platforms](https://doc.qt.io/qt-6.5/supported-platforms.html) |
| 6.6.x | **macOS 11** | Xcode 13+ | ⚠️ **НЕ ПОДТВЕРЖДЕНО** напрямую (doc.qt.io/qt-6.6/supported-platforms.html — 404); ожидается по аналогии с 6.5 |
| 6.7.x | **macOS 11, 12, 13, 14** (target) | Xcode 14 (macOS 13 SDK), Xcode 15 (macOS 14 SDK) | [Qt 6.7 Supported Platforms](https://doc.qt.io/qt-6.7/supported-platforms.html) — минимальный target: **macOS 11** |
| 6.8.x (LTS) | **macOS 12** (Monterey) | Xcode 15 (macOS 14 SDK) или выше | [Qt 6.8 Supported Platforms](https://doc.qt.io/qt-6.8/supported-platforms.html) |
| 6.9.x | **macOS 12** | Xcode 15 (macOS 14 SDK) или выше | [Qt 6.9 Supported Platforms](https://doc.qt.io/qt-6.9/supported-platforms.html) |
| 6.12.x (текущая) | **macOS 14.4** | Xcode 16 (macOS 15 SDK) или выше | [Qt 6.12 Supported Platforms](https://doc.qt.io/qt-6/supported-platforms.html) |

**Ожидание vs факт:**
- ✅ 6.5 → macOS 11: **подтверждено**
- ⚠️ 6.7 → macOS 12: **не подтверждено** — фактический минимум macOS 11 (target: macOS 11, 12, 13, 14)
- ✅ 6.8 → macOS 12: **подтверждено** (не macOS 13, как ожидалось)

### 2b. Поддержка Python для PySide6 6.7.x и 6.8.x

| PySide6 | Требуемый Python | Источник (PyPI metadata `Requires-Python` + classifiers) |
|---|---|---|
| 6.7.0 | `>=3.9, <3.13` → **3.9, 3.10, 3.11, 3.12** | [PyPI PySide6 6.7.0](https://pypi.org/project/PySide6/6.7.0/) |
| 6.7.3 (последний в 6.7) | Аналогично | [PyPI PySide6 6.7.3](https://pypi.org/project/PySide6/6.7.3/) (release Sep 27, 2024) |
| 6.8.0 | `>=3.9, <3.14` → **3.9, 3.10, 3.11, 3.12, 3.13** | [PyPI PySide6 6.8.0](https://pypi.org/project/PySide6/6.8.0/) |
| 6.8.3 (последний в 6.8) | `>=3.9, <3.14` → **3.9 – 3.13** | [PyPI PySide6 6.8.3](https://pypi.org/project/PySide6/6.8.3/) JSON (`requires_python: <3.14,>=3.9`) |

### 2c. Сроки коммерческой поддержки Qt LTS

| Версия | Тип | Релиз | Standard Support | Extended Support | Источник |
|---|---|---|---|---|---|
| 6.5 | LTS | 2023-03-30 | **до 2026-04-03** (закончилась) | Доступна (платно) | [Qt 6.5 Supported Versions](https://doc.qt.io/qt-6.5/supported-platforms.html) — таблица Supported Qt Versions |
| 6.8 | LTS | 2024-10 (Qt 6.8.0) | Активна (ориентировочно до 2027-10) | Доступна | [Qt 6.8 Supported Platforms](https://doc.qt.io/qt-6.8/supported-platforms.html); [Supported Versions (general)](https://doc.qt.io/qt-6/supported-platforms.html) — точные даты для 6.8 на странице 6.5 не указаны, подтверждено что 6.8 — LTS |

**Примечание:** Точные даты начала/окончания commercial support для 6.8 LTS — **НЕ ПОДТВЕРЖДЕНО** на конкретной странице; тип LTS подтверждён. Для планирования: стандартный Qt Subscription — 3 года standard + extended.

### 2d. Последние патч-версии PySide6 по линиям

| Линия | Последняя версия | Дата | Источник |
|---|---|---|---|
| 6.5.x (LTS) | **6.5.10** | 2026-09-02 (src) | [download.qt.io PySide6 dir](https://download.qt.io/official_releases/QtForPython/pyside6/) — `PySide6-6.5.10-src/` |
| 6.7.x | **6.7.3** | 2024-09-27 | [PyPI PySide6](https://pypi.org/project/PySide6/#history) |
| 6.8.x (LTS) | **6.8.4** | ~2026-07 (src archive) | [download.qt.io](https://download.qt.io/official_releases/QtForPython/pyside6/) — `PySide6-6.8.4-src/` Jul 9, 2026; на PyPI — **НЕ ПОДТВЕРЖДЕНО** как релиз (wheel на PyPI не обнаружен на момент проверки) |

---

## 3. Python: минимальный macOS для установщиков python.org

| Python | Мин. macOS | Источник |
|---|---|---|
| 3.11.x | **macOS 10.9** (Mavericks) | [python.org — Python 3.11.0 release](https://www.python.org/downloads/release/python-3110/) — installer description: «for macOS 10.9 and later» |
| 3.12.x | **macOS 10.9** | [python.org — Python 3.12.0 release](https://www.python.org/downloads/release/python-3120/) — «for macOS 10.9 and later» |
| 3.13.x | **macOS 10.13** (High Sierra) | [python.org — Python 3.13.0 release](https://www.python.org/downloads/release/python-3130/) — «for macOS 10.13 and later»; PEP 719, «minimum supported macOS version was changed from 10.9 to 10.13» |

---

## 4. PyInstaller-сборка PySide6-приложения под старые macOS — нюансы

### Подтверждённые факты

| Факт | Источник |
|---|---|
| PyInstaller **не кросс-компилятор**: сборка macOS .app возможна только на macOS | [PyInstaller docs — Requirements](https://pyinstaller.org/en/stable/requirements.html) |
| PyInstaller запускается на **macOS 10.15 (Catalina) или новее** | [PyInstaller docs — Requirements](https://pyinstaller.org/en/stable/requirements.html) |
| `MACOSX_DEPLOYMENT_TARGET` по умолчанию для bootloader: **10.13** (PyInstaller ≥ 6.0 bump с 10.7); можно переопределить переменной окружения | [PyInstaller Changelog](https://pyinstaller.org/en/stable/CHANGES.html) — «(OSX) Bump MACOSX_DEPLOYMENT_TARGET from 10.7 to 10.13» |
| Поддержка `universal2` бинарей: требует universal2 Python + все зависимости | [PyInstaller docs](https://pyinstaller.org/en/stable/requirements.html) |
| PyInstaller работает с PySide6 «out-of-the-box» (hooks включены) | [PyInstaller GitHub README](https://github.com/pyinstaller/pyinstaller) |
| Qt for Python рекомендует `pyside6-deploy` (на базе Nuitka) как альтернативу | [Qt for Python — Deployment](https://doc.qt.io/qtforpython-6/deployment/index.html) |

### Предположения (НЕ ПОДТВЕРЖДЕНО документацией, инженерная логика)

| Утверждение | Статус | Обоснование |
|---|---|---|
| Для target macOS 11 (Qt 6.5) достаточно `MACOSX_DEPLOYMENT_TARGET=11.0` | ⚠️ **ПРЕДПОЛОЖЕНИЕ** | PyInstaller respects the env var; Qt 6.5 wheel собран с `macosx_11_0_universal2` — совместимо |
| Для target macOS 12 (Qt 6.8) `MACOSX_DEPLOYMENT_TARGET=12.0` | ⚠️ **ПРЕДПОЛОЖЕНИЕ** | Аналогично; Qt 6.8 wheel — `macosx_12_0_universal2` |
| `python-build-standalone` (Gregory Szorc) предпочтительнее brew-Python для дистрибуции, т.к. собирается с более ранним deployment target и содержит `universal2` wheels | ⚠️ **ПРЕДПОЛОЖЕНИЕ** (распространённая практика, но явно в официальной документации PyInstaller не оговорено) | python-build-standalone настраивает `MACOSX_DEPLOYMENT_TARGET`; brew-Python обычно собирается под текущую macOS и может тащить более новые dylib-зависимости |
| Brew-Python может содержать ссылки на brew-specific библиотеки, что сломает bundle на машинах без Homebrew | ⚠️ **ПРЕДПОЛОЖЕНИЕ** | Известная проблема; PyInstaller собирает dylib-зависимости, но не всегда ловит rpath-ссылки на brew prefix |

---

## Сводная таблица совместимости для выбора целевого окружения

| Компонент | Консервативный target (макс. охват) | Современный target | Aggressive (latest) |
|---|---|---|---|
| **macOS** | 13 Ventura | 14 Sonoma | 15 Sequoia |
| **Resolve** | 19.1.x | 20.x | 21.x |
| **Qt/PySide6** | 6.5 LTS (min macOS 11) | 6.8 LTS (min macOS 12) | 6.9+ (min macOS 12) |
| **Python** | 3.11 (min macOS 10.9) | 3.12 (min macOS 10.9) | 3.13 (min macOS 10.13) |
| **PyInstaller** | 6.x (default target 10.13) | 6.x (set `MACOSX_DEPLOYMENT_TARGET=12.0`) | 6.x |

**Рекомендация (до решения владельца):** Для Resolve-интеграции (Scripting API = Studio only) минимальный разумный target — **macOS 13 + Resolve 19 + Python 3.12**. Это покрывает все Intel Mac с Metal и все Apple Silicon. Из линий Qt для новой разработки оптимален **PySide6 6.8 LTS** (min macOS 12 — с запасом под floor macOS 13, поддержка ~до 2027, universal2-колёса, поддержка Python 3.9–3.13); линия 6.5 уже без standard support (закончилась 2026-04-03), а 6.9+/6.12 поднимают floor и не дают LTS-гарантий.

> **Решение владельца 2026-12-08:** floor смешанный — macOS 15+ / только Apple Silicon / Resolve 19.1+ → выбран **PySide6 6.12.0** (та же линия, что в gimbal-stability, проверена живьём). См. `reports/RESEARCH-ENV-GUI-STRATEGY-2026-12-08.md` §10.

---

## 5. Проверено в рабочем окружении (2026-12-08)

| Компонент | Факт | Как проверено |
|---|---|---|
| macOS | **27.2.1**, Apple Silicon | `sw_vers` |
| Python | **3.12.16** | `.venv/bin/python -V` |
| PySide6 | **6.12.0**; wheel требует `Python >=3.10,<3.16` | `importlib.metadata` установленного пакета |
| DaVinci Resolve | **21.2.1 Studio** | `Info.plist` приложения |
| Целевой floor | macOS 15+ / Apple Silicon / Resolve 19.1+ / PySide6 6.12.x | решение владельца, §10 отчёта |

**Гейт совместимости в коде:** `steadycolor.compat.check_environment()` проверяет
Python, macOS, PySide6 и установленный Resolve при старте GUI. Несовпадение не
блокирует запуск, но выводится предупреждением в статус-баре (и в tooltip).
Проверка покрыта тестами `tests/test_compat.py`.

### 5.1. Живая проверка вендоров и записи ICS (2026-12-08)

Проект `resolve-color-setup project`, 4 клипа; медиафайлы открывались только на
чтение. Детект по контейнеру — миллисекунды; запись выполнена в метаданные
проекта и откачена по журналу.

| Вендор / файл | Источник детекта | Профиль | Resolve по умолчанию | Запись ICS |
|---|---|---|---|---|
| Sony a7S III `IV8266.MP4` | NRT XML в `meta`/`nrtm` | S-Log3 / S-Gamut3.Cine | `Project` (метаданные не применились) | `S-Gamut3.Cine/S-Log3` ✅ (IG → `S-Log3`) |
| Panasonic GH7 `P1020239.MP4` | P2 `ClipMain` XML в `meta/xml ` | V-Log / V-Gamut | `Rec.709 (Scene)` | `Panasonic V-Gamut/V-Log` ✅ (IG → `Panasonic V-Log`) |
| DJI Pocket 4P `DJI_..._D.MP4` | `moov/meta` keys `com.dji.camera.ColorGammaSxS` | D-Log / D-Gamut | `Rec.709 (Scene)` | `DJI D-Gamut/D-Log` ✅ (IG → `DJI D-Log`) |
| DJI Pocket 3 `DJI_..._D.MP4` | `djmd` protobuf `StreamMeta.color_mode` = 19 | D-Log M / D-Gamut | `Rec.709 (Scene)` | бывший гибрид `DJI D-Gamut` (API принял, readback → `DJI D-Gamut/D-Log`) **снят 2026-12-12**: живой визуальный контроль владельца на дронах — кадры неверны под нормализацией в пару D-Log; теперь пресет `Rec.709 (Scene)` общим режимом (живая проба 2026-12-12 на дронах владельца: чинит и IG; живой write-cycle приложением — повторная проба) |
| DJI Osmo Nano `DJI_20260207122722_0002_D.MP4` | `djmd` protobuf `color_mode` = 19 | D-Log M / D-Gamut | `Rec.709 (Scene)` | та же замена гибрида на пресет `Rec.709 (Scene)`, что и Pocket 3 |
| BRAW Pocket 4K `A047_...braw` | `moov/meta` слейт (`viewing_gamma`, `viewing_bmdgen`) | Film Gen 5 | ICS `Broadcast Film Gen 4`, IG `Film Gen 5` | не пишем: Resolve ставит поколение из этих же тегов |
| iPhone HDR-образец | `colr` CICP (`nclx`): primaries BT.2020, transfer Rec.709 | Rec.2020 SDR | — | `Rec.2020 (Scene)` ✅ (hybrid-запись в отдельном режиме; write accepted, readback exact) |

Два протокола записи ICS (живьём, Resolve 21.2.1):

- **Парная строка** `Gamut/Gamma` — принимается только в общем режиме
  (`separateColorSpaceAndGamma=0`); Resolve сам выставляет парную Input Gamma.
- **Голый гамут** (`DJI D-Gamut`) — принимается только в отдельном режиме
  (`=1`); readback нормализуется к имени пары, Input Gamma **не меняется**
  (остаётся `Rec.709` у свежего импорта). Механизм для D-Log M больше не
  используется (2026-12-12): нормализация в пару `DJI D-Gamut/D-Log` —
  чужая передаточная кривая (живой контроль владельца на Mavic 3 Pro /
  Avata 2 после apply сборки 0.2.8-dev: пересыщение/контраст); пара
  `DJI D-Gamut/D-Log M` при этом отклонена протоколом (ниже). Голый
  `Rec.709` тоже не годится: в отдельном режиме он не чинит уже испорченную
  IG (живая проба 2026-12-12). Для D-Log M пишется **пресет
  `Rec.709 (Scene)` в общем режиме** (формально без `/`, но протокол парный —
  `COMBINED_PRESETS` в `pool_write`): живая проба 2026-12-12 на обоих
  дрон-образцах владельца (проект в отдельном режиме) — запись пресета в
  общем режиме + возврат режима чинит загрязнённую IG (`DJI D-Log` →
  `Rec.709`); readback IG, взятый пока проект ещё в общем режиме, врёт
  (устаревшее значение) — правда видна после восстановления режима.
  Слой записи (`pool_write.execute_plan`) выбирает режим по форме строки
  автоматически; откат (`revert_ledger`) — тоже по форме возвращаемого
  значения (раньше всегда общий режим — голые откаты отклонялись).

Проверенные протоколом записи строки (set + read back):

- **Принято (парные, общий режим):** `S-Gamut3.Cine/S-Log3`,
  `Panasonic V-Gamut/V-Log`, `DJI D-Gamut/D-Log`,
  `Blackmagic Design Film Gen 5`, `Blackmagic Design Video Gen 5`.
- **Принято (голый гамут, отдельный режим):** `DJI D-Gamut` (Pocket 3,
  Osmo Nano; API принял, но с 2026-12-12 для D-Log M не используется —
  семантическая правка выше, не отказ API), `Panasonic V-Gamut`, `Rec.709`,
  `Rec.2020 (Scene)` (iPhone HDR-образец). **Принято (пресет, общий режим):**
  `Rec.709 (Scene)` — живая проба 2026-12-12 (см. выше); пара
  `Rec.709/Rec.709` отклонена протоколом там же.
- **Принято (write-probe, без файла-образца):** `DJI D-Gamut2/D-Log2`
  (IG → `DJI D-Log2`) — детект-образец D-Log2 ожидается.
- **Отклонено (return `False`):** `DJI D-Gamut/D-Log M`, `DJI D-Log` (как ICS),
  `Blackmagic Design Broadcast Film Gen 5`, `Blackmagic Design Film`.
  Отдельная запись `Input Gamma` всегда возвращает `False`: гамма меняется
  только парой через ICS (общий режим) или остаётся как есть (отдельный режим).
- **Откат в «Project» невозможен:** Resolve читает значение `Project`
  (клип наследует настройки проекта), но не принимает его запись ни в одном
  режиме (`Project`, `project`, `Same as Project`, `Project Settings`, пустая
  строка — все `False`). Журнал помечает такую строку и GUI предупреждает
  «откат не вернёт „Project“»; вернуть наследование можно только вручную в UI.
  Sony-образец a7S III как раз получил `Project` при импорте.
- **Вывод:** не изобретать комбинированные строки — писать только подтверждённые
  пары; всё остальное — skip с причиной.

### 5.2. Разведка NAS: новые модели и границы применимости (2026-12-12, только детект)

Оба NAS (`/Volumes/Sources`, `/Volumes/Sources-1`) обследованы только на чтение;
модель определялась по метаданным самого файла (см.
`reports/CAMERA-EXPANSION-RESEARCH-2026-12-12.md`). Живых записей в Resolve в этом
цикле не выполнялось — записи используют строки, уже подтверждённые §5.1.

| Вендор / модель | Образец (NAS) | Источник детекта | Профиль | Вердикт |
|---|---|---|---|---|
| Sony a7 IV | `!2023/2023.04.17 Concert/cam3 a7m4 s-log3/c0002.MP4` (Sources-1) | NRT XML | s-log3-cine / s-gamut3-cine | детект ✅, запись = проверенная пара `S-Gamut3.Cine/S-Log3` |
| Sony a7S III / a7 IV «Cine4» | `!2023/2023.01.21/cam1 a7sm3 cine4 4K/A6912.MP4` (Sources-1) | NRT XML (`ex-cine4`) | Cine4 / s-gamut3-cine | детект ✅, **skip**: строки ICS в Resolve нет |
| Panasonic GH5 «Natural» | `!2025/2025.07.19/cam3 GH5 4K 25fps Natural/P1099104.MP4` (Sources) | P2 `ClipMain` XML (`CINELIKE_D`/`BT.709`) | Cinelike-D / BT.709 | детект ✅, запись **`Rec.709`** (голый гамут, V2 2026-12-12: Cinelike D — плёночная кривая с приоритетом DR по мануалу GH5, гамут точный; readback-нормализация голой записи — на живой пробе) |
| Panasonic Lumix (папка «G7», реально V-Log) | `!2026/2026.09.12/cam3 panas G7 4K rec709/P1000124.MP4` (Sources) | P2 XML | V-Log / V-Gamut | детект ✅, запись = проверенная пара `Panasonic V-Gamut/V-Log` (имя папки ложно) |
| DJI Mavic 3 Pro | `!2025/2025.09.21/cam5 DJI Mavic 3 Pro/DJI_20250921092600_0001_D_AIR.MOV` (Sources-1); `!Aero for All/Абхазия/Гагра Mavic 3 pro/` (Sources) | `djmd` protobuf, дрон-раскладка `stream(2).unit(2).mode(3)` | D-Log M / D-Gamut | детект ✅ (новая раскладка), запись = пресет `Rec.709 (Scene)` (с 2026-12-12 вместо гибрида; рецепт чинит IG — проба на этом файле; живой write-cycle приложением — повторная проба) |
| DJI O4P (Avata 2) | `!2025/2025.08.12 IMEDI/cam7 drone/DJI_20250811194757_0004_D.MP4` (Sources-1) | `djmd` protobuf, дрон-раскладка `stream(2).unit(2).mode(4)` | D-Log M / D-Gamut | детект ✅, запись = пресет `Rec.709 (Scene)` (как Mavic 3 Pro); **фикс**: старый парсер читал по осмо-пути ложное «D-Cinelike» |
| DJI Osmo 360 | `!2026/2026.09.26/camtest DJI Osmo 360 DlogM 4K/CAM_20260926213427_0001_D_O001.OSV` (Sources) | `djmd` protobuf (осмо-раскладка) в `.OSV` | D-Log M / D-Gamut | детект ✅ (raw `.OSV` в Resolve напрямую не импортируется; экспорт теряет профиль) |
| DJI Air 2 / Air 2S / Mavic Pro / Mavic 2 Pro / Mavic 3 (не Pro) / Mini 3 Pro | примеры в отчёте | **нет цветовых метаданных в контейнере** (только GPS-`udta`; у Mavic 3 djmd без поля цвета) | — | **blocker**: контейнер не несёт профиль, честный skip «профиль не найден» |
| Insta360 X4 / Go 3S | примеры в отчёте | raw-файлы без цветовых метаданных; экспорт (`PRO_VID`, «davinci format») несёт только colr Rec.709 | — | **blocker**: и детект, и ICS недоказуемы; у Resolve нет Insta360 ICS |
| iPhone Blackmagic Cam (ProRes) | `!2026/2026.08 Turkey/cam app/I001_08021819_C152.MOV` и др. | ключи `com.blackmagic-design.camera.*` есть, **гаммы нет** | — | skip «профиль не найден»; что ставит Resolve при импорте — не проверено (опциональная живая проба владельца) |
| iPhone Camera app / экспорты конвертеров | `IMG_0830.MOV`, «DJI Studio», osmo360-davinci | colr Rec.709 | Rec.709 | стандартный профиль — не трогаем (корректно) |

Canon / Fujifilm: живых образцов на обоих NAS не найдено — заготовки T2
остаются в статусе NEEDS_SAMPLE.
