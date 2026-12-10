# GATE-DEEP-AUDIT — SteadyColor for Resolve — 2026-12-10

**Аудитор:** независимый предрелизный гейт-аудитор (qwen4-max, субагент; работал напрямую, без вложенных агентов).
**Режим:** AUDIT ONLY. Код не изменялся, коммитов/публикаций не было. Единственная запись в репозиторий — этот отчёт.
Живой DaVinci Resolve не запускался и не подключался: только offscreen Qt и mock-транспорт из тестов.
Соседние репозитории (`../gimbal-stability`, `../steady-card`) — только чтение (D33-паттерн, канон sync_core).
Все проверки выполнены на **текущем рабочем дереве**, включая незакоммиченный D33-фикс.

**Состояние дерева на момент аудита:**
- HEAD: `b9c3f17` «feat(i18n): donation prompt on close, ported from SteadyCard D21 (v0.2.6-dev)» (2026-12-10 19:16:18 +0300).
- Незакоммиченные правки (D33-фикс): `src/steadycolor/app/main.py` (+5), `src/steadycolor/app/window.py` (+70/−18), `tests/test_gui_window.py` (+21/−8), `docs/SESSION_HANDOFF.md` (+41/−18).
-mtime правок D33: main.py 20:48:47, window.py 20:49:10, test_gui_window.py 20:49:21 — **позже** сборки `tools/builds/v0.2.6-dev/` (19:15:59–19:16:06).

---

## Суть (кратко)

1. Все формальные гейты зелёные: **105 тестов passed**, ruff check/format чистые, mypy чистый. Незакоммиченный D33-фикс (donate-промпт при Cmd+Q) **работает**: проверено живым offscreen-сценарием в обоих путях (закрытие окна и Quit-событие), приложение корректно завершается после dismiss.
2. Но релиз с текущего дерева **невозможен без обязательных шагов**: фикс не закоммичен, опубликованный GitHub-релиз v0.2.6-dev собран ДО фикса, `build_app.py` отказывается пересобирать существующую версию, README-бейдж отстал (0.2.5-dev), в CHANGELOG нет строки про D33.
3. Найдены **2 блокера (P1)**: потеря журнала отката при частичном успехе записи (реальные записи остаются без undo) и релизно-процессная несогласованность; **6 существенных (P2)**: undo без project-guard, падение всего скана на одном битом DJI-файле, abort при выходе с живым QThread, русские строки в EN-интерфейсе (включая GUARD-сообщения), противоречия документации о colr/Rec.2020, сломанный гейт `sync_core.py --check`.
4. Итоговый вердикт гейта: **NO-SHIP** до закрытия P1 (после их закрытия — SHIP-WITH-FIXES с рекомендацией закрыть P2 до публикации).

---

## Вердикты по областям

| # | Область | Вердикт | Ключевое |
|---|---|---|---|
| 1 | Гейты (pytest/ruff/mypy) | **PASS** | 105 passed; ruff check/format clean; mypy clean (через `python -m`; shebang `.venv/bin/mypy` сломан) |
| 2 | GUI offscreen self-test | **PASS** | 26/26 проверок, включая D33 close+Quit, integrity, settings, i18n-переключатель |
| 3 | CLI (scan/preview/apply/undo) | **PASS** | 15/15 на mock-транспорте и синтетической папке |
| 4 | Детекторы | **WARN** | порядок/честные skip подтверждены; битый stsz валит весь скан (P2-2) |
| 5 | Безопасность записи | **FAIL** | guard/mode-switch/dry-run/only-empty/undo/integrity работают, но ledger теряется при частичном успехе (P1-1); revert без guard (P2-1) |
| 6 | i18n полнота | **WARN** | механизм fallback документирован и работает; 6+ GUI-строк без EN (P2-4, P3) |
| 7 | Версия/сборка | **FAIL** | бейдж README ≠ version.py; артефакт v0.2.6-dev не содержит D33; bump обязателен (P1-2) |
| 8 | Качество кода | **WARN** | голых except/мутабельных дефолтов/TODO/shell=True нет; QThread-abort на выходе (P2-3); мёртвый код (P3) |
| 9 | Документация | **WARN** | SESSION_HANDOFF не отражает D33 и неверно называет все релизы prerelease; colr-«never write» противоречит маппингу (P2-5) |

**ФИНАЛЬНАЯ РЕКОМЕНДАЦИЯ ГЕЙТА: NO-SHIP** (до закрытия P1-1 и P1-2; далее SHIP-WITH-FIXES).

---

## 1. Гейты — дословные результаты

Команды из корня репозитория, `.venv/bin/python` (Python 3.12.16, PySide6 6.12.0):

```
$ QT_QPA_PLATFORM=offscreen PYTHONPATH=src .venv/bin/python -m pytest -q
........................................................................ [ 68%]
.................................                                        [100%]
105 passed in 0.46s

$ .venv/bin/ruff check src tests tools
All checks passed!
EXIT=0

$ .venv/bin/ruff format --check src tests
45 files already formatted
EXIT=0

$ .venv/bin/mypy src
zsh:1: .venv/bin/mypy: bad interpreter: /Volumes/UserData/deadman911/Development/resolve-color-setup/.venv/bin/python: no such file or directory
EXIT=127

$ .venv/bin/python -m mypy src
Success: no issues found in 32 source files
EXIT=0
```

- **P3-1:** console-скрипты `.venv/bin/mypy`, `.venv/bin/pytest` (и др.) содержат shebang на старую папку `resolve-color-setup` — сломаны после переименования репозитория. Обход: `python -m`. Документированный в SESSION_HANDOFF гейт `... && mypy src` в таком виде упадёт (README использует `$PY -m mypy` — рабочий вариант).
- Число тестов (105) совпадает с заявленным в SESSION_HANDOFF.

## 2. GUI offscreen self-test — собственный сценарий

Сценарий: `gui_selftest.py` (временная папка аудита, вне репозитория; путь в приложении А). QApplication c `setQuitOnLastWindowClosed(False)` — точно как в `main()` с D33; mock-транспорт `FakeClip`/`FakeProject` и синтетический Sony-фикстуры из `tests/test_gui_window.py`. **26/26 PASS, exit 0.** Ключевые результаты:

- **A. Мастер-гейтинг:** мастер OFF по умолчанию; `onlyEmpty`/`dryRun`/`Apply` disabled, `Scan` enabled; семейства canon/fujifilm disabled (NEEDS_SAMPLE), sony/bmd/dji/panasonic/colr enabled; переключение мастера живо гейтит подпункты. **Наблюдение:** галочки семейств НЕ гейтятся мастером (они управляют источниками скана, который разрешён всегда) — соответствует ARCHITECTURE §4, где подпунктами названы только «только пустые» и «dry-run». Не дефект.
- **B. Scan dry-run:** 1 строка, план `S-Gamut3.Cine/S-Log3`, `clip.calls == []`, `project.log == []`, ledger-файла нет; статус `1 файл: 1 к записи · 0 без изменений · 0 skip · отчёт: без записи`.
- **C. Apply/undo:** dry-run Apply — ноль записей; реальный Apply — ICS записан, `separateColorSpaceAndGamma` 1→0→1 восстановлен, ledger `before='' after='S-Gamut3.Cine/S-Log3' ok=true`; строка стала «уже верно»; Undo вернул пустое before-значение.
- **D. Язык RU→EN→system:** подписи кнопок/заголовков реально меняются («Сканировать»→«Scan», «Файл»→«File»), выбор персистится в QSettings; system резолвится по ОС (на этой машине effective=en). EN-статус idle: `Ready · writes on · Apply writes ICS/IG (with ledger)`.
- **E. Инспектор:** открывается по выбору строки, заголовок «Метаданные файла», секция ЦВЕТ с профилем, «Копировать всё» кладёт текст в буфер.
- **F. About:** `v0.2.6-dev`, ссылки GitHub/SteadyTakes, заголовок следует языку («О программе SteadyColor» / «About SteadyColor»).
- **G. Донат-промпт (D21+D33) — полное событийное моделирование через `app.exec()`:**
  - G1 закрытие окна: offer видим после close, главное окно скрыто, `exec()` вернулся через 0.44 с после dismiss (не по страховочному таймеру) — приложение реально завершается.
  - G2 Cmd+Q (`QEvent.Type.Quit` через `sendEvent`): Quit поглощён (`True`), offer видим, главное окно ЖИВО; после закрытия offer `exec()` вернулся (0.46 с). Повторный Quit проходит (`False` в тесте теста).
  - G3 `donate_thanked=True`: offer не показывается, приложение выходит сразу (0.16 с).
  - G4 «Я уже поддержал»: `done(ALREADY)`, флаг сохранён в QSettings; G5 новое окно с тем же store — промпта нет.
  - G6 EN-тексты offer («Donate 💛», «I already supported — don't show again»).
- **H. Settings roundtrip** на временном QSettings: все поля, NEEDS_SAMPLE принудительно OFF, legacy `ru`→`system` миграция, явный `ru` сохраняется.
- **I. Integrity-gate:** при `integrity_status()=(False,'seal mismatch')` — предупреждение в статусе, **Apply и Undo disabled** даже при наличии плана и ledger.
- **J. QThread:** асинхронный скан завершается, воркер очищается; закрытие с живым воркером ждёт ~2.02 с (`wait(2000)`) и продолжается — воркер ещё жив (см. P2-3 и probe ниже).

D33-порт **дословно совпадает** с эталоном SteadyCard (`../steady-card/src/mediaingest/app/window.py:1216–1262`, чтение разрешено): `_should_offer_donate`/`_offer_donate`/`eventFilter`/`closeEvent` — идентичная логика.

## 3. CLI — собственный сценарий

Сценарий `cli_check.py`: синтетическая папка из 8 файлов (Sony NRT, plain, DJI djmd mode 19, DJI keys D-Log, Panasonic P2 GH7, BRAW slate, colr Rec.709, colr HLG). `cli.main` apply/undo использовали `default_ledger_dir`, подменённый **в процессе аудита** на временную папку — реальный `~/.steadycolor/ledger` не затронут. **15/15 PASS, exit 0.**

- Реестр: порядок `sony→panasonic→dji→bmd→colr` (colr последний); READY={sony,panasonic,dji,bmd,colr}, NEEDS_SAMPLE={canon,fujifilm}.
- `scan` без флага: планы `S-Gamut3.Cine/S-Log3`, `Panasonic V-Gamut/V-Log`, `DJI D-Gamut/D-Log`, гибрид `DJI D-Gamut` (D-Log M); честные skip: plain → «профиль не найден (семейства: …)», BRAW → «Resolve сам применяет…», Rec.709 → «стандартный…», HLG → явная причина.
- `--families sony`: только Sony, остальные «профиль не найден (семейства: Sony)»; `--families canon,foo`: предупреждения в stderr («неизвестное семейство «foo»», «живой образец»), в stdout «выключен» — ничего не угадывается.
- preview — чистый dry-run; apply — mode-switch 1→0→1 + ledger JSON roundtrip точный; повторный apply идемпотентен («уже верно»); undo вернул before и режим.
- `cli.main` preview→apply→undo end-to-end на mock-сессии; ACES-проект: apply отказан guard'ом, ноль записей, ledger не создан, `cli.main` rc=1 + «GUARD:» в stderr.
- only-empty: заполненный клип skip «уже заполнено»; `--all` исправляет неверное значение.

## 4. Детекторы

Покрыто тестами (105) и собственными проверками K1–K8: Sony `meta`/`nrtm`, Panasonic P2 (игнорирует Sony XML), DJI keys+djmd, BRAW slate (хвостовой moov, gen из latin-1 байтов), colr nclc/nclx; неизвестные colr-коды не угадываются; vendor приоритетнее colr (регрессия P1 прошлого гейта подтверждена на фикстуре «DJI keys + Rec.709 colr»).

**P2-2 (подтверждено probe):** битый DJI-файл валит ВЕСЬ скан. `detect()` ловит только `OSError` (`detect/__init__.py:83–86`), а `dji._djmd_sample` на обрезанной таблице `stsz` (длина не кратна 4) делает `struct.unpack(">I", body[i:i+4])` по короткому срезу (`dji.py:182–184`) → `struct.error` escapes:

```
detect() on truncated-stsz file:
  ESCAPED error: unpack requires a buffer of 4 bytes
cli.scan_folder() on a folder containing it:
  ESCAPED error: unpack requires a buffer of 4 bytes
```

В GUI это `worker.failed` → «Ошибка: unpack requires a buffer of 4 bytes», таблица пуста (один повреждённый файл убивает скан всей папки/пула); в CLI `scan` — traceback. Фикс-кандидат: ловить `Exception` в цикле детекторов (или `(OSError, struct.error, ValueError)` в `_djmd_sample`) и продолжать с честным skip.

## 5. Безопасность записи

**Подтверждено working (mock + код):**
- guard RCM v2 + `isAutoColorManage=0` в `execute_plan` (`pool_write.py:370–373`), отказ без записей;
- dry-run по умолчанию (`apply=False` в API; `GuiSettings.dry_run=True`, `apply_enabled=False`);
- only-empty и идемпотентность («уже заполнено»/«уже верно», hybrid-нормализация с честным skip при неверной гамме, `plan.py:136–158`);
- mode-switch pair (1→0→1) и hybrid (0→1→0) с восстановлением в `finally` и громким `guard_error` при неудачном восстановлении;
- ledger before/after для каждой операции; undo в обратном порядке только ok-строк; «Project» не пишется — честная ошибка;
- integrity-gate блокирует Apply и Undo в GUI (проверено offscreen, п. I).

**P1-1 — журнал отката теряется при частичном успехе (блокер).**
GUI сохраняет ledger только при `report.ok`: `window.py:463` `if apply and report.ok and report.ledger:`; CLI идентично: `cli.py:115` `if report.ok and report.ledger and ledger is not None:`. `report.ok` = нет guard_error И нет errors (`pool_write.py:293–295`). Следовательно:
- из N клипов M записаны успешно, 1 отклонён → **успешные записи остаются без журнала и без undo**;
- все записи успешны, но восстановление режима упало (`guard_error`, `pool_write.py:396–399/425–428`) → журнал выбрасывается целиком.

Это нарушает документированный протокол: «a before/after **ledger** for every executed op (revertible)» (`pool_write.py:14`), README «Запись — только через журнал с откатом». Доказательство (probe b):

```
report.ok=False errors=['bad.mp4: Resolve отклонил операцию OpSetInputColorSpace']
good.mp4 ICS='S-Gamut3.Cine/S-Log3' (written)
ledger rows in report: 2; ledger file exists: False
CONFIRMED: successful write has no persisted undo record
```

Фикс-кандидат: сохранять ledger при наличии хотя бы одной ok-строки (`any(r.ok for r in report.ledger)`), ошибки/guard_error показывать отдельно.

**P2-1 — undo не проверяет project-guard.** `revert_ledger` (`pool_write.py:453–521`) не вызывает `session.assert_guard()`; GUI/CLI перед undo создают свежую сессию («project may have changed», `window.py:482`, `cli.py:120–124`). Если оператор сменил проект на ACES/не-RCM, undo пишет ICS и переключает `separateColorSpaceAndGamma` в чужом проекте без отказа. Доказательство (probe a):

```
revert into ACES project: ok=True guard_error=None
clip ICS now: ''; clip.calls=['set:Input Color Space=S-Gamut3.Cine/S-Log3', 'set:Input Color Space=']
ACES project setting log: [('separateColorSpaceAndGamma', '0'), ('separateColorSpaceAndGamma', '1')]
```

ARCHITECTURE §7.3 не делает исключений для undo («Guard: только RCM v2… ACES/другие — отказ с объяснением»).

**P3 (наблюдения, не блокеры):**
- integrity проверяется один раз при старте (`window.py:157`), не перед каждой записью; tamper в процессе работы не поймается (для frozen-бандла сценарий экзотический). CLI integrity не проверяет — source-run exempt по дизайну (`integrity.py:29–30`).
- Откат hybrid-записи (`detail="hybrid: separate-mode write"`) всегда использует combined-протокол (1→0→1), независимо от формы `before`; запись `before="Rec.709 (Scene)"` в combined-режиме живьём не документирована (откат в пустое — уже известный открытый вопрос, ARCHITECTURE §7.1).
- Ledger не очищается после undo (повторный undo повторно откатывает те же строки); `LedgerStore.save` перезаписывает журнал — семантика «последняя запись» документирована (CLI help, README); битый JSON в журнале уронит `cli.undo` traceback'ом (`cli.py:121`, `LedgerStore.load` без обработки).

## 6. i18n полнота

Метод: AST-обход `src/` — все литеральные вызовы `t("…")` (68 уникальных) + все кириллические константы (176 уникальных, без docstring) + представительные динамические f-строки; runtime-прогон `t()` в EN-режиме. Скрипт `i18n_coverage.py`.

**Ложные срабатывания (не дефекты):** `'SteadyColor for Resolve'` и `'GUARD: {report.guard_error}'` имеют identity-маппинг в overlay (латиница/шаблон); `'Русский'` — имя языка в своём написании (норма); фрагменты f-строк покрываются правилами `_RULES` (проверено на собранных образцах: BRAW, hybrid-normalization, «профиль не найден (семейства:…)», summary, revert-ошибки — OK).

**P2-4 — реальные пробелы EN (GUI показывает русский):**
1. **Статус после apply не переводится вовсе:** `window.py:538` `self._set_status(f"{report.summary()} · {report.errors[0]}")` и `window.py:543` — `report.summary()` и `errors[0]` НЕ обёрнуты в `t()`, хотя правила `_RULES` для них существуют (`i18n.py:174–188`) — правила мертвы на этом пути. Эмпирически (EN-окно, реальный apply):
   `EN status after real apply: 'записано: ops=1/1, ошибок=0 · 1 file: 0 to write · 1 unchanged · 0 skip'`.
2. **GUARD-сообщения:** `POOL_WRITE_GUARD_ERROR` (`pool_write.py:62–65`) и предупреждение «…остался в режиме 1…» (`pool_write.py:425–428`; в overlay есть только вариант «режиме 0», `i18n.py:148`) вставляются в шаблон без перевода. Эмпирически: `EN status after guard refusal: 'GUARD: Авто-запись в медиапул разрешена только для проекта DaVinci YRGB Color Managed v2 …'`.
3. `«{clip}: клип не найден в медиапуле»` (`pool_write.py:317`) — overlay-ключ есть только для голой фразы без префикса клипа, составная строка не переводится (проверено runtime).
4. Ошибки bridge (`bridge.py:74,88,93,99,121`) — показываются в статусе через `t("Ошибка: {message}")`, само сообщение русское в EN.
5. `«поиск профиля выключен (нет активных семейств)»` (`detect/__init__.py:80`) — skip-_reason в таблице через `t()`, overlay нет.
6. Предупреждения `compat.check_environment` (`compat.py:86–115`) — русский tooltip в EN-интерфейсе (`window.py:601–605`).

**P3 — косметические пробелы EN:** `'Мбит/с'` (`inspector.py:270`, битрейт «≈ 123 Мбит/с» в EN); семейная заметка `'Доступен после подтверждения на реальном файле.'` (`window.py:252/378` — в overlay лежит СТАРАЯ формулировка «Производитель доступен, когда…», ключ мёртв); хардкод `skip` латиницей в RU-статусе (`window.py:113`).

**Осознанный fallback (не дефект):** CLI полностью русский и не использует `t()` — i18n объявлен display-layer GUI (`i18n.py:1–9`); pass-through неизвестных строк документирован. Механизм безопасен (ничего не ломается), но перечисленные строки — именно незакрытая полнота, а не «осознанный fallback» для GUI.

**Мёртвые ключи overlay (P3):** «ОПЦИИ», «СЕМЕЙСТВА КАМЕР», старая семейная заметка, «Путь»/«Размер»/«Изменён» (инспектор их не показывает), «производитель не определён», старая HLG-причина «HLG/BT.2020: ICS для HLG не подтверждён живой проверкой», голый «клип не найден в медиапуле», «файлов» (плюрализует `files_word`).

## 7. Версия/сборка

Факты (команды):
- `src/steadycolor/app/version.py:5` = `0.2.6-dev`; `pyproject.toml` `version = "0.2.6-dev"` — совпадают.
- **README.md:3 бейдж = `0.2.5-dev` — НЕ совпадает** (P1-2, составная часть).
- `src/steadycolor/__init__.py:12` `__version__ = "0.1.0-dev"` — четвёртое место версии, заброшено (P3-2).
- `tools/builds/v0.2.6-dev/`: `SteadyColor.app` (19:15:59), `.dmg`/`.zip`/`SHA256SUMS.txt` (19:16). `codesign --verify --deep --strict` → exit 0; `shasum -a 256 -c SHA256SUMS.txt` → zip OK, dmg OK; `hdiutil verify` → checksum VALID; Info.plist `CFBundleShortVersionString=0.2.6-dev`.
- **Артефакт собран ДО D33-правки** (mtime 19:15 < 20:48; коммит b9c3f17 19:16:18 содержит только D21). Опубликовано: `gh release view v0.2.6-dev` → assets SHA256SUMS.txt/dmg/zip, **prerelease=false** (т.е. это «Latest» стабильный релиз GitHub). В нём Cmd+Q убивает donate-offer (баг, который чинит незакоммиченный D33).
- `tools/build_app.py:43–45`: при существующей папке версии сборка отказывается («версия … уже собрана», return 1) → **пересобрать 0.2.6-dev с фиксом нельзя, bump обязателен**.
- CHANGELOG `[0.2.6-dev]` описывает только D21; строки про D33 (Quit-перехват, `setQuitOnLastWindowClosed(False)`) нет.
- Артефакты всех версий коммитятся в git (осознанная конвенция, ~2750 файлов в `tools/builds`); `tools/dist/ColorSetup.app` и `tools/build/colorsetup` — дореименные остатки (P3).

**Ответ на вопрос задания:** ДА — перед релизной сборкой обязательны: коммит D33-фикса → bump версии (например `0.2.7-dev`) в `version.py` + `pyproject.toml` (+ поправить бейдж README и `__init__.py`) → строка в CHANGELOG про D33 → `build_app.py` + `build_dmg.py` → публикация с приёмкой владельца → обновить SESSION_HANDOFF. Без этого текущий опубликованный «Latest» содержит известный баг, а дерево не может произвести новую сборку.

## 8. Качество кода

Проверено grep'ом по `src tests tools`: **голых `except:` нет; TODO/FIXME/XXX/HACK нет; `shell=True` нет; мутабельных дефолтов в сигнатурах нет** (dataclasses используют `field(default_factory=…)`). `subprocess` только в `integrity.py` (codesign, список аргументов, timeout=30) и tools-сборщиках (списки аргументов). Пути к Resolve — константы + env-overrides (`bridge.py`), кроссплатформенные ветки покрыты тестами.

**P2-3 — QThread: abort при выходе, если job пережил wait.** `closeEvent` делает `worker.wait(2000)` без cancel/terminate (`window.py:684–686`); `FunctionWorker` — QThread с parent=окно (`workers.py`), bridge-вызовы без таймаутов. Если job висит (зависший Resolve), окно закрывается, приложение выходит, и на уничтожении окна Qt убивает процесс: probe (отдельный процесс, job sleep 30 s):

```
close returned after 2.01s; worker running: True
deleting window while thread runs (interpreter-shutdown analogue)...
SURVIVED (no fatal)
QThread: Destroyed while thread is still running
PROBE1_EXIT=134   (SIGABRT)
```

Т.е. краш на выходе при зависшем/долгом (>2 с) скане или записи. Фикс-кандидаты: таймауты bridge-вызовов, cancel-флаг у job, `wait()` без ограничения перед уничтожением окна либо detached-воркер без parent.

**P3 — мёртвый код/остатки:** `inspector._stamp` (не вызывается нигде); `bridge.resolve_available` и `bridge.current_project` (экспортированы, не используются); `detect.REGISTRY = registry` alias (не используется); мёртвые i18n-ключи (см. §6); `".mxs"` в `VIDEO_SUFFIXES` (`plan.py:37`) нигде не обоснован (возможная опечатка/недокументированный вариант; влияет только на fallback-фильтр без Type).

**P3 — D33-крайние случаи (наследие эталона SteadyCard, не регрессии порта):**
- После Cmd+Q-offer закрытие главного окна завершает приложение и убивает offer (probe c: exec вернулся через 0.29 с, offer не дожит). Идентично эталону D33; offer уже был показан один раз.
- `eventFilter` устанавливается на QApplication в `__init__` и не снимается; при нескольких MainWindow (тесты) каждое окно фильтрует Quit — в продакшене окно одно, риска нет; в тестах порядок фильтров важен (учтено в сценарии аудита).
- `_DONATE_HOLDER` не очищается (диалоги живут до конца процесса; в продакшене максимум один на окно) — как в эталоне.

## 9. Документация против кода

- **docs/SESSION_HANDOFF.md** (незакоммиченная редакция 20:35): заявляет «v0.2.6-dev собран и опубликован… все версии выпущены как prerelease» — **фактически v0.2.2-dev…v0.2.6-dev имеют prerelease=false** (проверено `gh release list`; prerelease=true только у v0.1.0/v0.2.0/v0.2.1). Незакоммиченный D33-фикс в handoff НЕ отражён (документ отредактирован до правок кода). «105 тестов» — соответствует. (P1-2/P2-5.)
- **README.md:36** и **SESSION_HANDOFF:31–33**: colr/CICP «только детект — всё, кроме Rec.709, идёт в skip»; **colr.py:9–11**: «mappings deliberately never write»; **registry.py:41–43**: «detection only, mappings never write» — **противоречат коду**: `mapping.py:44` маппит colr-детект `(rec709, bt2020)` → `Rec.2020 (Scene)` и это ЗАПИСЬ (hybrid-путь, без «/»). CHANGELOG 0.2.1 подтверждает, что маппинг осознанный и «живая проверка на iPhone HDR-образце». (P2-5.)
- **Доказательный пробел (правило 23):** `mapping.py:5–6` ссылается на «Live verification matrix: docs/version-matrix.md §5», но в §5.1 списке проверенных строк записи **`Rec.2020 (Scene)` НЕТ** (есть только DJI D-Gamut, Panasonic V-Gamut, Rec.709 как голые гамуты). Живая проверка заявлена только в CHANGELOG и комментарии — в матрицу не внесена. (P2-5.)
- **docs/RESOLVE-WRITE-API-PROTOCOL.md** не обновлён под hybrid-протокол (утверждает «False при separate=1» без оговорки про голый гамут; актуальный факт — version-matrix §5.1). Частично устарел (P3).
- **docs/ARCHITECTURE.md** §4 ссылается на макет v2, код — на v3 (`window.py:3`); §6.1 документирует расхождения с каноном — актуально. Миссия/границы соблюдаются: медиафайлы не изменяются, только pool-метаданные; угадывания нет.
- **tools/sync_core.py --check — сломан (P2-6):** канонические файлы исчезли из `../gimbal-stability` (рефакторинг апстрима): запуск падает traceback'ом `FileNotFoundError: …/gimbal_stability/resolve_pool_write.py`. Документированный README гейт дрейфа vendor-кода невыполним; проверка `exists()` смотрит на папку, а не на файлы. Канон не трогался (read-only).
- **About-ссылка** `github.com/deadman911/resolve-color-setup` (`about.py:20`) — старое имя, но редирект работает (проверено `gh api repos/DeadMan911/resolve-color-setup` → `DeadMan911/steady-color`); CHANGELOG 0.2.5 это документирует. P3 (косметика).
- **PROMPT.md** — исторический документ со старым путём папки; не трогаем (docs-governance).

---

## Реестр находок

### P1 — блокеры релиза

| ID | Находка | Доказательство |
|---|---|---|
| **P1-1** | Ledger не сохраняется при частичном успехе записи и при guard_error восстановления режима → реальные записи без undo; нарушен протокол «ledger for every executed op» | `window.py:463`, `cli.py:115`, `pool_write.py:293–295`; probe (b): good.mp4 записан, `ledger file exists: False` |
| **P1-2** | Релиз с текущего дерева невозможен/несогласован: D33 не закоммичен; опубликованный «Latest» v0.2.6-dev (prerelease=false) собран до фикса и содержит баг Cmd+Q; `build_app.py` не пересобирает существующую версию; README-бейдж 0.2.5-dev ≠ 0.2.6-dev; нет строки CHANGELOG про D33; SESSION_HANDOFF неверно называет все релизы prerelease | mtime артефактов 19:15 vs правок 20:48; `git status`/`git log`; `build_app.py:43–45`; README.md:3; `gh release view/list` |

### P2 — существенные (закрыть до/вместе с релизом)

| ID | Находка | Доказательство |
|---|---|---|
| **P2-1** | `revert_ledger` без `assert_guard`: undo пишет в сменившийся не-RCM/ACES проект | `pool_write.py:453–521`; probe (a): ok=True, guard_error=None, записи и mode-switch в ACES |
| **P2-2** | Битый DJI stsz (обрезанная таблица размеров) → `struct.error` мимо `except OSError` → падение всего скана (GUI: ошибка без строк; CLI scan: traceback) | `dji.py:182–184`, `detect/__init__.py:83–86`; probe 2: ESCAPED error в detect и scan_folder |
| **P2-3** | QThread уничтожается живым на выходе, если job пережил `wait(2000)` → SIGABRT («QThread: Destroyed while thread is still running»); bridge без таймаутов, cancel нет | `window.py:684–686`, `workers.py`, `bridge.py`; probe 1: exit 134 |
| **P2-4** | EN-интерфейс показывает русские строки: статус после apply (`summary()`/`errors[0]` без `t()`, мёртвые `_RULES`), GUARD-тексты, «клип не найден» с префиксом, ошибки bridge, compat-tooltip, «поиск профиля выключен…» | `window.py:538,543,536`; `pool_write.py:62–65,425–428,317`; `bridge.py:74–121`; `compat.py:86–115`; `detect/__init__.py:80`; эмпирические EN-статусы в §6 |
| **P2-5** | Противоречия документации о colr: 4 места утверждают «никогда не пишем», код пишет `Rec.2020 (Scene)`; живая проверка этой строки не внесена в version-matrix §5.1, на который ссылается mapping.py | `colr.py:9–11`, `registry.py:41–43`, README.md:36, SESSION_HANDOFF:31–33 vs `mapping.py:41–44`; version-matrix §5.1 |
| **P2-6** | `tools/sync_core.py --check` (документированный гейт README) падает FileNotFoundError — канонические файлы исчезли из апстрима; дрейф vendor-кода непроверяем | запуск: traceback `resolve_pool_write.py`; листинг `../gimbal-stability/src/gimbal_stability/` |

### P3 —minor / косметика / осознанные ограничения

1. Сломанные shebang console-скриптов `.venv/bin/{mypy,pytest,…}` (старая папка `resolve-color-setup`); обход `python -m`.
2. `steadycolor/__init__.py:12` `__version__="0.1.0-dev"` — заброшенная четвёртая точка версии.
3. Мёртвый код: `inspector._stamp`, `bridge.resolve_available`/`current_project`, `detect.REGISTRY` alias; мёртвые ключи EN-overlay (список в §6); `".mxs"` в `VIDEO_SUFFIXES` без обоснования.
4. EN-косметика: «Мбит/с» в битрейте, семейная заметка «Доступен после подтверждения…» (overlay хранит старую формулировку), латинское «skip» в RU-статусе.
5. D33-крайние случаи (идентичны эталону SteadyCard): закрытие главного окна после Cmd+Q-offer убивает offer и завершает приложение (probe c); eventFilter не снимается (мультиоконный риск только в тестах); `_DONATE_HOLDER` не очищается.
6. Integrity проверяется только при старте, не перед каждой записью; CLI без integrity (source-run exempt по дизайну).
7. Undo: журнал не очищается после отката; перезапись журнала семантикой «последняя запись» (документировано); битый JSON журнала → traceback `cli.undo`; откат hybrid-записи использует combined-протокол, запись `before="Rec.709 (Scene)"` живьём не документирована.
8. About-ссылка на старое имя репозитория (редирект работает, проверено).
9. RESOLVE-WRITE-API-PROTOCOL.md частично устарел (hybrid-протокол не внесён); ARCHITECTURE §4 ссылается на макет v2 (код — v3); PROMPT.md со старым путём (исторический документ).
10. Дореименные остатки `tools/dist/ColorSetup.app`, `tools/build/colorsetup`; коммит артефактов сборок в git (~2750 файлов) — осознанная конвенция, влияет на размер репозитория.
11. Галочки семейств не гейтятся мастером — соответствуют контракту ARCHITECTURE §4 (подпункты мастера = only_empty/dry_run), зафиксировано как наблюдение.

---

## Финальная рекомендация гейта

**NO-SHIP** для релизной сборки с текущего дерева, пока не закрыты:
1. **P1-1** — сохранять ledger при любых выполненных ok-операциях (частичный успех / guard_error восстановления), покрыть тестом.
2. **P1-2** — закоммитить D33; bump версии (version.py + pyproject + README-бейдж + `__init__.py`); строка CHANGELOG про D33; пересборка `build_app.py`+`build_dmg.py`; публикация только после ручной приёмки владельца; актуализировать SESSION_HANDOFF (включая реальные prerelease-флаги).

После закрытия P1 — **SHIP-WITH-FIXES**: настоятельно рекомендуется закрыть P2-1 (guard на undo), P2-2 (устойчивость детекторов к битым файлам), P2-3 (безопасное завершение QThread), P2-4 (EN-полнота статусов/GUARD), P2-5/P2-6 (документационная согласованность colr/Rec.2020 и починка/актуализация sync_core) до публикации или сразу следующим патчем. P3 — бэклог.

Сам D33-фикс качество подтвердил: логика идентична эталону SteadyCard, все гейты зелёные, оба сценария (close и Cmd+Q) работают в событийной модели, приложение корректно завершается после dismiss; регрессий в 105 тестах нет.

---

## Приложение А. Выполненные команды и артефакты аудита

Скрипты аудита (вне репозитория): `/private/var/folders/fb/lsxj6k_952g3svvn5s8y6k_00000gn/T/opencode/gate-audit-2026-12-10/`
- `gui_selftest.py` — 26 проверок (A–J), exit 0;
- `cli_check.py` — 15 проверок (K1–K8), exit 0;
- `i18n_coverage.py` — AST+runtime полнота EN;
- `qthread_destroy_probe.py` — exit 134 (SIGABRT), лог в §8;
- `malformed_dji_probe.py` — struct.error escapes, лог в §4;
- `safety_probes.py` — (a) undo без guard, (b) потеря ledger, (c) D33-край, лог в §5/§8.

Команды: pytest/ruff/mypy (§1); `codesign --verify --deep --strict`, `shasum -a 256 -c`, `hdiutil verify` (§7); `gh release view/list`, `gh api repos/DeadMan911/resolve-color-setup` (§7/§9); `git status/log/diff/ls-files/check-ignore`; `tools/sync_core.py --check` (§9); grep-проверки качества (§8); `plutil -p Info.plist`; `.venv/bin/python -V`, версия PySide6.

Ограничения соблюдены: код/конфиги не менялись; коммитов/публикаций не было; живой Resolve не запускался; `~/.steadycolor/ledger` и пользовательские QSettings не затронуты (временные store/ledger, подмена `default_ledger_dir` только в процессе аудита); соседние репозитории только читались.
