# CAMERA-EXPANSION-RESEARCH — цикл расширения модельного ряда (2026-12-12)

**Суть в 5 строках.** Оба NAS обследованы только на чтение; найдены материалы
~20 моделей камер. Реально новыми для приложения оказались: DJI-дроны с `djmd`
(Mavic 3 Pro, O4P/Avata 2 — потребовали новой дрон-раскладки protobuf и вскрыли
ложное срабатывание старого парсера), Osmo 360 (`.OSV`), Sony a7 IV, GH5 и
профили Sony Cine4 / Panasonic Cinelike-D (детект есть, ICS в Resolve нет —
честный skip). Air 2/2S, старые Mavic, Mini 3 Pro и все Insta360 — blocker:
в контейнере нет цветовых метаданных. Canon/Fujifilm на NAS не найдены.
Код: fix детектора DJI + skip-причины; 115 тестов, все гейты зелёные.

---

## 1. Методика и ограничения

- NAS **только чтение**: листинги и чтение заголовков/метаданных (собственные
  стриминговые парсеры проекта, никаких пишущих инструментов). Медиа в
  репозиторий не коммитились; тесты — синтетические фикстуры по образу живых
  байтов.
- Модель камеры определялась **по метаданным самого файла** (NRT XML, P2 XML,
  `djmd` protobuf, `com.apple.quicktime.*`, djmd model-строки), имя папки —
  только как ориентир (дважды оказалось ложным: папка «panas G7 rec709» на деле
  V-Log; «Air 2s dlogM» — у Air 2S вообще нет D-Log M).
- Живых записей в Resolve в этом цикле **не выполнялось**: все новые маппинги
  используют строки, уже подтверждённые живой записью 2026-12-08
  (docs/version-matrix.md §5.1).
- Проверка по открытым источникам — только официальные страницы DJI и
  corroborating-источники; всё, что не подтверждено, помечено гипотезой/blocker.

## 2. Уже поддерживалось до цикла (инвентаризация, §5.1 + код)

| Производитель | Модели (живые образцы) | Контейнер | Источник метаданных | Пара gamma/primaries | ICS (запись) | Статус |
|---|---|---|---|---|---|---|
| Sony | a7S III | XAVC-S MP4 | NRT XML (`meta`/`nrtm`): `CaptureGammaEquation`, `CaptureColorPrimaries` | s-log3-cine / s-gamut3-cine | `S-Gamut3.Cine/S-Log3` ✅ живьём | READY |
| Panasonic | GH7 | MP4 | P2 `ClipMain` XML (`meta/xml `) | v-log / v-gamut | `Panasonic V-Gamut/V-Log` ✅ живьём | READY |
| DJI | Osmo Pocket 4P | MP4 | `moov/meta` keys `com.dji.camera.ColorGammaSxS` | d-log / d-gamut | `DJI D-Gamut/D-Log` ✅ живьём | READY |
| DJI | Osmo Pocket 3, Osmo Nano | MP4 | `djmd` protobuf `color_mode` = 19 (осмо-раскладка) | d-log-m / d-gamut | гибрид `DJI D-Gamut` ✅ живьём | READY |
| Blackmagic | Pocket 4K | BRAW | слейт `moov/meta` (`viewing_gamma`, `viewing_bmdgen`) | Film Gen 5 | не пишем — Resolve ставит сам | READY (детект) |
| colr/CICP | iPhone HDR-образец | MOV | `colr` (`nclx`), ISO 23001-8 | rec709 / bt2020 | `Rec.2020 (Scene)` ✅ живьём | READY |
| Canon / Fujifilm | — | — | — | — | — | NEEDS_SAMPLE (T2) |

Точные строки ICS — `mapping.py:PROFILE_TO_ICS`/`SKIP_REASONS`,
`pool_write.py` (ICS_PROPERTY, mode-switch); протокол записи — §5.1.

## 3. Разведка NAS: новые модели (детект подтверждён живыми файлами)

### 3.1. DJI-дроны с `djmd` — главная находка цикла

**Файлы-образцы** (оба NAS, только чтение):

- Mavic 3 Pro: `/Volumes/Sources-1/!2025/2025.09.21/cam5 DJI Mavic 3 Pro/DJI_20250921092600_0001_D_AIR.MOV`;
  `/Volumes/Sources/!Aero for All/Абхазия/Гагра Mavic 3 pro/DJI_20240915111356_0001_D_AIR.MOV`
- O4P (Avata 2, камера FC8885): `/Volumes/Sources-1/!2025/2025.08.12 IMEDI/cam7 drone/DJI_20250811194757_0004_D.MP4`
- Osmo 360: `/Volumes/Sources/!2026/2026.09.26/camtest DJI Osmo 360 DlogM 4K/CAM_20260926213427_0001_D_O001.OSV`

**Способ извлечения.** В `moov` есть timed-metadata-трек `djmd` (protobuf
семейства dvtm: `dvtm_wm261.proto`, `dvtm_O4P.proto`). Color-mode-enum
(19 = D-Log M) лежит **не на осмо-пути** `stream(2).color_mode(4).color_mode(1)`,
а внутри дескриптора камеры: `stream(2).unit(2).mode(3)` (wm261) или
`stream(2).unit(2).mode(4)` (O4P, после серийника объектива). Проверено на
живых файлах 2026-12-12 (дампы полей в логе сессии; раскладки воспроизведены
синтетическими фикстурами в `tests/test_detect_vendors.py`).

**Дефект старого кода (P0 для этого цикла):** на O4P-файле по осмо-пути
`stream(2).f4` лежит посторонний varint `1` — старый парсер репортил ложный
профиль «DJI D-Cinelike» (реально D-Log M). Дрон-пути теперь читаются
приоритетно; дескриптор камеры опознаётся по обязательным строкам
(модель/прошивка), что исключает путаницу со схемой Osmo.

**Открытые источники:**
- DJI официально публикует LUT «D-Log M to Rec.709» для Mavic 3 Pro, Avata 2 /
  O4 Air Unit Series, Osmo 360 и др. — профиль D-Log M документирован для всех
  трёх продуктов: https://www.dji.com/downloads/softwares/dji-mavic-3-d-log-m-709-lut ,
  https://www.dji.com/downloads/softwares/o4-air-unit-dlog-to-rec709 ,
  https://www.dji.com/downloads/softwares/osmo-360-dlog-m-to-rec709-lut
  (проверено 2026-12-12). Сами dvtm-protobuf DJI не публикует — раскладки
  установлены по живым файлам (главный источник по правилам цикла).
- Единость кривой D-Log M по продуктам: DJI ships одинаковые LUTы для «every
  drone and camera» (обзор thepostflow.com со ссылками на официальные LUT-страницы;
  независимая проверка luttie.app: «eight dji cameras share one identical d-log m
  lut»). Гамут в контейнере не заявляется — та же ситуация, что у Osmo: пара
  берётся из правил DJI (D-Log M → D-Gamut, whitepaper «D-Log and D-Gamut»,
  ссылка в README репозитория gimbal-stability), с уже зафиксированной
  оговоркой о невыполненной scopes-проверке.

**Вердикт:** реализовано (fix + новая раскладка) — дроны с `djmd`-цветом
детектятся как D-Log M / D-Gamut → гибридная запись `DJI D-Gamut` (протокол
записи уже live-verified §5.1 на Pocket 3/Nano). Дron D-Log (enum 2) пойдёт
через существующий маппинг `DJI D-Gamut/D-Log`, но живого образца дрона с
D-Log на NAS нет — помечено гипотезой в бэклоге.

### 3.2. Sony a7 IV (и переименованные тела)

**Образец:** `/Volumes/Sources-1/!2023/2023.04.17 Concert/cam3 a7m4 s-log3/c0002.MP4`;
переименованные тела события 2026.04.29 (`Air*.MP4`, `c*.MP4`, `ViCi2_*.MP4`,
`NeLo.1_*.MP4` — все Sony по NRT): `/Volumes/Sources/!2026/2026.04.29/…`.

**Извлечение:** NRT XML как у a7S III: `s-log3-cine` / `s-gamut3-cine`.
**Вердикт:** реализовано без изменений кода (семейство Sony) →
`S-Gamut3.Cine/S-Log3` ✅ (проверенная пара).

### 3.3. Panasonic GH5 «Natural» и «G7»-папка

**Образцы:**
- GH5: `/Volumes/Sources/!2025/2025.07.19/cam3 GH5 4K 25fps Natural/P1099104.MP4` — P2-XML:
  `<CaptureGamma>CINELIKE_D</CaptureGamma>` + `<CaptureGamut>BT.709</CaptureGamut>`
  (сырые значения прочитаны из файла; corroborated: BMD-форум/slashcam показывают
  те же P2-поля `P2:CameraMetadata:v1.2` → `CINELIKE_D`/`BT.709` для Lumix).
- «G7»: `/Volumes/Sources/!2026/2026.09.12/cam3 panas G7 4K rec709/P1000124.MP4` —
  реально **V-Log / V-Gamut** (имя папки ложно; файл — источник истины).

**Вердикт:** «G7» → реализовано (проверенная пара `Panasonic V-Gamut/V-Log`);
GH5 → детект ✅, **skip с причиной**: у Resolve нет Cinelike-D ICS (проверено по
списку Input Color Space руководства Resolve 21.1; строка не выдумывается).

### 3.4. Sony Cine4 (a7S III / a7 IV, «cine4»-папки 2023)

**Образец:** `/Volumes/Sources-1/!2023/2023.01.21/cam1 a7sm3 cine4 4K/A6912.MP4` —
NRT: `CaptureGammaEquation="ex-cine4"`, `CaptureColorPrimaries="s-gamut3-cine"`
(сырое значение `ex-cine4` — из живого файла; публичной спецификации перечня
значений NRT у Sony не найдено — фиксируем как наблюдаемое значение).
**Вердикт:** детект ✅, **skip с причиной** — Cine4 ICS в Resolve нет.

### 3.5. iPhone Camera app (IMG_*.MOV), экспорты конвертеров

colr Rec.709 → «стандартный профиль, не трогаем» — корректное поведение, без
изменений.

## 4. Blockers (данные в контейнере отсутствуют)

| Камера | Образец | Что в контейнере | Причина blocker |
|---|---|---|---|
| DJI Air 2 | `!2022/…/Mavic Air 2/DJI_0041.MP4` (Sources-1) | только GPS-`udta` | цветовой профиль не записывается вовсе |
| DJI Air 2S (D-Log) | `!2022/2022.06.30/DJI Air 2s D-LOG/DJI_0140.MP4`; `!2025/2025.09.21/cam4 …/DJI_0012.MP4` | только GPS-`udta`, ни djmd, ни colr | профиль не записывается; нужен был бы внешний источник (не существует) |
| DJI Mavic Pro (2019) | `!2019/2019.09.09 Como/Mavic Pro/DJI_0015.MP4` | нет | то же |
| DJI Mavic 2 Pro | `!Aero for All/Красная поляна/Ноябрь Mavic 2 Pro/DJI_0465.MP4` | только `udta/bdpt` | то же |
| DJI Mavic 3 (не Pro) | `!Aero for All/Mavic 3/DJI_0901.MOV` | `djmd` есть, но в дескрипторе камеры **нет поля цвета** (dvtm_wm260) | ничего читать — честный skip |
| DJI Mini 3 Pro | `!2026/2026.08.26/cam2 mini 3 pro 4K/DJI_0346.MP4` | GPS-`udta` + colr Rec.709 (не информативен) | профиль не записывается |
| Insta360 X4 (raw) | `!2024/2024.11.02/cam3 insta360 x4 360/VID_…insv` | нет цветовых метаданных | + у Resolve нет Insta360 ICS |
| Insta360 Go 3S | `!2025/2025.08.12 IMEDI/cam6 insta go 3s` (только .lrv), raw `VID_…mp4` без метаданных | нет | то же |
| Insta360-экспорты (`PRO_VID`, X4 9x16) | colr Rec.709 | профиль теряется при конвертации | «не трогаем» — корректно, но D-Log/LOG-съёмка не восстановима |
| Osmo 360 → экспорт для Resolve («davinci format») | `!2026/2026.09.19 Story/cam0 osmo360 davinci format/0816.mp4` | colr Rec.709 | конвертер затирает профиль; raw `.OSV` детектится, но в Resolve напрямую не импортируется |
| iPhone Blackmagic Cam (ProRes) | `!2026/2026.08 Turkey/cam app/I001_08021819_C152.MOV`; `blackmagic cam/I001_07300855_C001.mov`; Alania/BlackMagicCam; Rokva cam7 | ключи `com.blackmagic-design.camera.*` есть, **гаммы нет** (4 живых файла) | детектить нечего; опционально: живой импорт владельцем, чтобы увидеть, что ставит Resolve |
| «DJI Studio» mp4 | `!2026/2026.09.19 Story/DJI Studio/…` | colr Rec.709 | уже перегнанные клипы, профиль потерян |

Canon / Fujifilm: **живых образцов на обоих NAS не найдено** (поиск по именам
папок и метаданным) — заготовки T2 остаются NEEDS_SAMPLE.

## 5. Изменения в коде

| Коммит | Что |
|---|---|
| `0ba0a54` (fix(detect)) | `dji.py`: дрон-раскладки color-mode (`stream(2).unit(2).mode(3\|4)`) приоритетно к осмо-пути; структурная защита от посторонних varint (дескриптор камеры обязан нести строки); модульный docstring с provenance. **Фикс ложного D-Cinelike на O4P.** |
| `718250f` (feat(mapping)) | `mapping.py`: SKIP_REASONS для `("ex-cine4","s-gamut3-cine")` (Sony Cine4) и `("cinelike-d","bt709")` (Panasonic Cinelike-D) — с пометкой живых образцов; `i18n.py`: EN-переводы обеих причин; `test_detect_vendors.py`: 5 новых тестов (Mavic 3 Pro, O4P+decoy-регрессия, Mavic 3 без цвета, Sony Cine4, GH5 Cinelike-D). |
| docs-коммит цикла¹ | version-matrix §5.2, README (таблица вендоров), CHANGELOG, SESSION_HANDOFF, этот отчёт. |

¹ Этот коммит внёс сам отчёт, поэтому не содержит своего хэша; найти его:
`git log --oneline -1 -- reports/CAMERA-EXPANSION-RESEARCH-2026-12-12.md`
(на дату публикации — «docs: camera-expansion research cycle 2026-12-12»).

Реестр семейств не расширялся: новые модели покрываются существующими
семействами DJI/Sony/Panasonic (GUI-галочки без изменений); Insta360 не
заведён как NEEDS_SAMPLE, т.к. нет ни детектируемого источника, ни ICS.

## 6. Гейты (после всех правок)

- `pytest -q`: **115 passed** (было 110; +5 новых, все старые зелёные).
- `ruff check src tests tools`: clean; `ruff format --check src tests`: clean.
- `mypy src`: no issues (32 файла).
- Живая перепроверка фикса на NAS-образцах: Mavic 3 Pro (2 файла, оба NAS),
  O4P, Osmo 360 `.OSV` → `d-log-m/d-gamut → DJI D-Gamut`; Osmo Pocket 3 MP4 и
  Osmo Nano → прежний результат (регрессии нет).

## 7. Следующие шаги (бэклог цикла)

1. Живая end-to-end проба записи `DJI D-Gamut` на дроне (Mavic 3 Pro) в
   тестовом проекте Resolve — протокол записи уже проверен на Pocket 3,
   желательна контрольная итерация владельца.
2. Живой образец дрона с D-Log (enum 2) — подтвердить маппинг
   `DJI D-Gamut/D-Log` на дронах (сейчас — гипотеза по аналогии с Osmo 4P).
3. iPhone Blackmagic Cam: живой импорт в Resolve — что ставит Resolve сам
   (решит, нужен ли вообще источник для этих файлов).
4. Sony `S-Gamut3/S-Log3`, `S-Gamut/S-Log2` — прежний пункт бэклога (живые
   пробы записи); DJI Pocket 3 djmd WB/объектив — прежний пункт.
5. Canon / Fujifilm — образцы по-прежнему ищутся (на этих NAS их нет).
6. Не заводить семейства без детектируемого источника (Insta360, старые DJI)
   — закрыто решением этого цикла; пересмотр только при появлении новых
   контейнерных источников у вендора.

---

## 8. Addendum V2 (2026-12-12, по решению владельца «сделай все рекомендуемое»)

### 8.1. Panasonic Cinelike-D → `Rec.709` — теперь запись, не skip

Решение V2: пара `("cinelike-d","bt709")` перенесена из SKIP_REASONS в
PROFILE_TO_ICS с таргетом **`Rec.709`** (голый гамут).

Доказательная база:
- Panasonic DC-GH5 Owner's Manual (Photo Style): «[Cinelike D]. Gives
  priority to the dynamic range by using a gamma curve designed to create
  film-like images. Suited for editing» —
  https://help.na.panasonic.com/wp-content/uploads/2023/02/DCGH5_DVQP1117ZA_ENG.pdf
  (проверено 2026-12-12). Т.е. Cinelike D — плёночная gamma-кривая с
  приоритетом динамического диапазона, **не лог**.
- Гамут живого GH5-образца — `BT.709` (P2 XML, §3.3 выше) → цветовое
  пространство точное — Rec.709; кривая близкая (709-семейство).
- Допустимость bare-строки «Rec.709» в writes — по проектной документации:
  version-matrix §5.1, «Принято (голый гамут, отдельный режим): …
  Rec.709 …» (live write-probe, Resolve 21.2.1, 2026-12-08). Слой записи
  подхватывает её гибридным путём автоматически (значение без «/» →
  отдельный режим, `pool_write.py`).
- Оговорка (не выдумано, зафиксировано): readback-нормализация голой записи
  «Rec.709» живьём не проверена (в отличие от «DJI D-Gamut», где readback
  нормализуется в пару). До живой пробы повторный apply может перепланировать
  запись того же значения — write accepted, состояние не меняется. Живая
  контрольная проба — в бэклог (см. §8.4).

### 8.2. Sony Cine4 — уточнённая причина skip (поведение без изменений)

Решение V2: причина skip переписана с точной семантикой вместо «строки ICS
в Resolve нет». Новая причина: «Sony Cine4: кривая не S-Log, примарисы
S-Gamut3.Cine — точной пары ICS в Resolve нет (S-Log3 — чужая передаточная
кривая); назначьте профиль вручную при необходимости».

Доказательная база:
- Sony Help Guide (ILCE-7M3 Picture Profile): «Cine4: Strengthens the
  contrast in dark parts more than [Cine3]» — Cine4 стоит в ряду Cine-гамм,
  отдельно от S-Log2/S-Log3/ITU709; Color Mode (примарисы) задаётся отдельной
  настройкой — https://helpguide.sony.net/ilc/1720/v1/en/contents/TP0001661955.html
  (проверено 2026-12-12). Формулировка «кривая 709-семейства» — обобщение
  владельца (Cine-гаммы — киноварианты для мониторинга, не S-Log); в коде
  используются только проверяемые факты: кривая не S-Log, примарисы из файла.
- Живой образец (§3.4): NRT `ex-cine4` + `s-gamut3-cine` — примарисы широкие,
  не Rec.709. Единой пары «S-Gamut3.Cine/Cine4» в списке ICS Resolve нет;
  подстановка `S-Gamut3.Cine/S-Log3` — чужая передаточная кривая → запись
  запрещена политикой «не выдумывать строки».
- Будущее направление (НЕ реализовано): непарная пара `("ex-cine4",
  "bt709"/ITU709)` — гамма Cine4 с примарисами Rec.709 могла бы претендовать
  на запись `Rec.709` по аналогии с Cinelike-D, но живого образца на NAS нет
  — не добавлена, ждёт файла.

### 8.3. Дроны/Insta360 без файлового флага: conclusion по официальным профилям

Главный вывод цикла не меняется: **ICS из файла для этих моделей не
определяется** — проверено на живых образцах с NAS (Air 2/2S, Mavic Pro,
Mavic 2 Pro, Mavic 3 non-Pro: в контейнере только GPS-`udta`, у Mavic 3
`djmd` без поля цвета; Mini 3 Pro: colr Rec.709 неинформативен). Однако по
официальным данным DJI профили съёмки известны (приведены для отчёта; для
назначения ICS НЕ используются, т.к. флага в файле нет, а имена папок
доказательством не считаются):

| Модель | Официальный профиль съёмки | Источник (проверено 2026-12-12) |
|---|---|---|
| Mavic Air 2 | **D-Cinelike** (+ Normal) | DJI Support «Mavic Air 2», Specs: «Color Profiles: D-Cinelike, Normal»; FAQ: «only D-Cinelike mode is supported» — https://www.dji.com/mobile/support/product/mavic-air-2 |
| Air 2S | **D-Log M** (по классификации DJI; в UI камеры профиль обычно называют «D-Log») + HLG | DJI Download Center «DJI Mavic 2/Air 2s D-Log M to Rec709 LUT» — https://www.dji.com/mobile/downloads/softwares/dlog-m-to-rec709-lut ; расхождение названия отмечено честно (обзоры/UI зовут D-Log) |
| Mavic 2 Pro | **Dlog-M** (10bit) + HLG (10bit) | DJI «Mavic 2», Specs: «Color Mode: Dlog-M (10bit), support HDR video (HLG 10bit)» — https://www.dji.com/mavic-2 |
| Mavic 2 Zoom | **D-Cinelike** | там же: «Color Mode: D-Cinelike» |
| Mavic 3 (не Pro) | **D-Log M и D-Log** (+ HLG) | DJI LUT Official: «DJI Mavic 3 D-Log M to Rec.709 LUT» и «DJI Mavic 3 D-Log to Rec.709 LUT» (обе) — https://www.dji.com/mobile/lut |
| Mini 3 Pro | **D-Cinelike** (+ Normal; не D-Log M) | DJI Support «Mini 3 Pro»: «Color Profiles: Normal, D-Cinelike» — https://www.dji.com/mobile/support/product/mini-3-pro |

Insta360 (профили съёмки известны, ICS в Resolve нет — в списке Input Color
Space руководства Resolve Insta360 отсутствует; детектируемого источника в
контейнере тоже нет — §4):

| Модель | Профили | Источник (проверено 2026-12-12) |
|---|---|---|
| X4 / X4 Air | **Standard, Vivid, Flat** | Insta360 Online Manual X6 (таблица моделей: «X4 and X4 Air | Standard, Vivid, and Flat») — https://onlinemanual.insta360.com/x6/en-us/operating-tutorials/capture-preview/parameters/color-mode-filter ; X4 Specs «In-camera Filter: Standard, Vivid, and Flat» — https://onlinemanual.insta360.com/x4/en-us/specs/shooting-specs |
| GO 3S | **Standard, Vivid, Flat, Portrait** | Insta360 GO 3S Specs — https://onlinemanual.insta360.com/go3s/en-us/specs/shooting |

Вывод по §8.3: знание официальных профилей НЕ включает автозапись для этих
моделей — без файлового флага приложение не отличит D-Cinelike от D-Log M в
одной и той же камере, а угадывание запрещено политикой проекта. Семейства не
заведены (решение цикла V1 §7.6 сохраняется).

### 8.4. Изменения V2 в коде и бэклоге

- `feat(mapping)`: PROFILE_TO_ICS `("cinelike-d","bt709") → "Rec.709"`
  (+ комментарий с источником и оговоркой о readback); SKIP_REASONS для
  Cine4 переписан; i18n EN обновлён без висячих ключей; тесты: обновлены
  GH5/Cine4, добавлен план-тест bare-Rec.709 (116 всего).
- Новый пункт бэклога: живая проба записи `Rec.709` (GH5 Cinelike-D) в
  тестовом проекте Resolve — подтвердить readback-нормализацию и снять
  оговорку §8.1.

## 9. V3 (2026-12-12) — D-Log M: голый `Rec.709` вместо гибрида `DJI D-Gamut`

Основание — живой визуальный контроль владельца: образцы Mavic 3 Pro и
Avata 2/O4P в открытом проекте SteadyColor (таймлайн `0.2.8-dev`) после
Apply сборки v0.2.8-dev получили ICS `DJI D-Gamut/D-Log` + IG `DJI D-Log`
(readback нормализации гибрида, проверено по API) — кадры визуально
неверны (пересыщение/контраст). Согласуется с доказательной базой:

- пара `DJI D-Gamut/D-Log M` живым probe на Resolve 21.2.1 **отклонена**
  (`docs/version-matrix.md` §5.1) — сертифицированной строки D-Log M нет;
- DJI кривую/гамут D-Log M официально не публикует (только LUT); независимый
  замер по официальным LUT DJI: кривая D-Log M ≠ D-Log, примарисы ближе к
  Rec.709, чем к D-Gamut;
- голый `Rec.709` — live write-probe-подтверждённая строка отдельного режима
  (§5.1), тот же путь, что у Cinelike-D (§8.1), с той же оговоркой:
  readback-нормализация живьём не проверена.

Изменения: `PROFILE_TO_ICS ("d-log-m","d-gamut") → "Rec.709"`; в плане —
честный skip с ручной причиной для клипа с уже неверной Input Gamma
(голый write гамму не меняет, отдельная запись gamma API отклоняет);
тесты обновлены + добавлены случаи exact-readback / wrong-gamma.
Бэклог: живой write-cycle голого `Rec.709` для D-Log M на дроне
(повторная проба владельца после пересборки v0.2.8-dev).

## 10. V4 (2026-12-12) — почему не сработали откат/apply и пресетный ремонт IG

Живые пробы на открытом проекте владельца (SteadyColor, таймлайн
`0.2.8-dev`, проект в отдельном режиме гаммы) после жалобы «ни откат, ни
сканировать-и-применить не отработали на дрон-кадрах»:

**Диагностика (две независимые причины).**

1. *Журнал затёрт.* `LedgerStore.save` перезаписывал файл каждый Apply;
   после запуска V3-сборки в файле осталась одна строка (GH5), строки
   дронов из первого Apply потеряны безвозвратно — откатывать нечего.
2. *Откат не по тому протоколу.* `revert_ledger` всегда переключался в
   общий режим и писал там `before`; для голых значений
   (`Rec.709 (Scene)` свежего импорта) Resolve такую запись в общем
   режиме отклоняет. Плюс apply V3 честно пропускал клипы с IG=`DJI D-Log`
   (голый write гамму не чинит) — что владелец и наблюдал как «не
   отработало».

**Пробы записи на клипах (API, проект владельца).**

- Голый `Rec.709` в отдельном режиме: принят, ICS → `Rec.709 (Scene)`,
  IG **остаётся** `DJI D-Log`. Недостаточно.
- Пресет `Rec.709 (Scene)` в общем режиме + возврат в отдельный:
  IG → `Rec.709` (Avata 2 — исправлен пробой; Mavic 3 Pro тем же рецептом
  исправлен и затем возвращён в загрязнённое состояние парой
  `DJI D-Gamut/D-Log` для проверки приложением). Внимание: readback IG,
  взятый *пока проект ещё в общем режиме*, показывает старое значение —
  судить только после восстановления режима. Пара `Rec.709/Rec.709`
  отклонена протоколом.

**Изменения (v0.2.9-dev).** `COMBINED_PRESETS` в `pool_write` (execute и
shape-aware revert через `_write_ics_with_mode`); цель D-Log M —
`Rec.709 (Scene)`; план загрязнённому клипу пишет исправляющую запись
вместо skip; журнал сливается между запусками (самое раннее `before`).
Правило владельца: каждая пересборка = новый номер (неопубликованная
0.2.8-dev заменена 0.2.9-dev).
