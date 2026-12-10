# Протокол записи в медиапул Resolve (живая проверка 2026-12-08)

Проверено на Resolve **21.2.1.7 Studio**, проект `2026.11.20 (Copy)`: 132 клипа
FX3 S-Log3, RCM v2 (`davinciYRGBColorManagedv2`), `separateColorSpaceAndGamma=1`,
`isAutoColorManage=0`. Источник: reports/RESEARCH-RESOLVE-METADATA-2026-12-07.md
+ аддендум 2026-12-08 в gimbal-stability.

## Подтверждённые каналы записи (MediaPoolItem)

| Канал | Статус | Примечание |
|---|---|---|
| `GetClipProperty()` | читает | ключи `Input Color Space`, `Input Gamma`, `Input LUT`, `Clip Color`, `File Path` |
| `SetClipProperty('Input Color Space', v)` | **условно** | False при `separateColorSpaceAndGamma=1`; True при временном режиме 0 |
| `SetClipProperty('Input Gamma', v)` | **False** | при `separateColorSpaceAndGamma=1` — проверено живьём; режимозависимость записи ICS/IG BMD не документирует (README/`pyi` молчат — задокументированный пробел) |
| `SetClipColor` / `ClearClipColor` | True | цвет клипа пула |
| `AddMarker(frame, color, name, note, duration, customData)` | True | маркеры пула; customData — ключ идемпотентности |
| `DeleteMarkerByCustomData` | True | откат своих маркеров |
| `SetMetadata(key, value)` / `GetMetadata(key)` | True | Comments/Keywords и т.п. |

## Точные строки значений ICS (прочитаны с клипов, выставленных вручную)

- `S-Gamut3.Cine/S-Log3` (пара gamma=s-log3-cine + primaries=s-gamut3-cine)
- `S-Gamut3/S-Log3` (s-log3 + s-gamut)
- `S-Gamut/S-Log2` (s-log2 + s-gamut)
При записи комбинированного `Input Color Space` в separate-режиме обратно
читаются и ICS, и IG корректно — отдельная запись `Input Gamma` не нужна
(и не работает). После комбинированной записи Resolve сам разбирает строку
и заполняет оба поля (`Input Gamma` = `S-Log3` и т.п.). Ключ `Input Color
Space` меняет семантику по режимам: в режиме 0 принимает комбинированное
значение, в режиме 1 запись блокируется, чтение возвращает комбинированную
строку. Проверено комитетом 2026-12-08: подтверждённого пути раздельной
записи не существует; `SetMetadata`→ICS/IG и запись `'Input Gamma'` в
режиме 0 — непроверенные гипотезы, время на них не тратить.

## Протокол mode-switch (единственный рабочий путь записи ICS)

1. Guard: `colorScienceMode == 'davinciYRGBColorManagedv2'` и
   `isAutoColorManage == '0'`; иначе отказ с объяснением (ACES и пр. не трогать).
2. Снапшот «до»: для каждой цели — текущие `Input Color Space`/`Input Gamma`;
   снапшот `separateColorSpaceAndGamma` и color science проекта.
3. Dry-run: таблица «клип → текущий ICS → детект из файла → план/причина skip»;
   запись — отдельным явным действием.
4. Запись пачкой внутри `SetSetting('separateColorSpaceAndGamma','0')` …
   `finally: SetSetting(..., исходное)`. Возврат режима обязателен и при
   исключениях; если возврат упал — громкая ошибка пользователю.
5. Снапшот «после» + diff → отчёт: N записано / M пропущено (уже стоит) /
   K пропущено (профиль неизвестен) / ошибки. Повторный запуск — no-op.
6. Ledger (json) для отката; откат непустых «before» подтверждён, откат в
   пустое значение — **открытый вопрос** (API не подтверждён).

Безопасность переключения доказана: снапшот ICS/IG всех 132 клипов до и после
цикла 1→0→1 идентичен; записанное значение переживает возврат режима.

## Комитет 2026-12-08: раздельная запись и аудит EXIF-metadata.lua

Экспертиза по запросу владельца (glm-5.3 + qwen3.7-plus, read-only; полный
протокол — `reports/COMMITTEE-ICS-IG-MODE-SWITCH-2026-12-08.md`):

1. **Подтверждённого пути раздельной записи ICS/IG нет**: прямые записи
   `Input Color Space` / `Input Gamma` / `Color Space Notes` при
   `separateColorSpaceAndGamma=1` молча возвращают False (доказано живьём).
   Mode-switch — единственный подтверждённый путь записи.
2. «`SetClipProperty("Input Color Space", …) — read-only`» из
   RESOLVE-BUGS-ROOTCAUSE-2026-12-08 (gimbal-stability) — факт узкого
   контекста (копии OTIO-импорта), НЕ универсальное свойство.
3. Аудит установленного `EXIF-metadata.lua` (Fusion/Scripts/Comp):
   установлена **рабочая** версия с тем же mode-switch-блоком; известные
   отличия от протокола: нет guard, per-clip переключение вместо батча,
   тихий restore, нет снапшота/ledger/dry-run ICS; запись спрятана за
   двумя чекбоксами, выключенными по умолчанию (`CheckColorSpaceNotes`,
   `CheckPopulateClipColorSpace`) — вероятная причина «то работало, то нет».
4. По итогам вердикта revert-ветка ICS в `pool_write.py` усилена (громкие
   ошибки + `guard_error` при невосстановленном режиме) — ARCHITECTURE §6.1.

## Детект профиля из файла (без exiftool)

Sony XAVC-S: NRT XML лежит в топ-левел боксе `meta` (payload = raw XML после
4-байтового version/flags, обычно в хвосте файла) либо в боксе `nrtm`. Теги:
`<Item name="CaptureGammaEquation" value="s-log3-cine"/>`,
`<Item name="CaptureColorPrimaries" value="s-gamut3-cine"/>`. Сканер —
потоковый обход ISO-BMFF боксов (mdat пропускается seek'ом), <10 мс/файл на
200 МБ. Реализация: `src/steadycolor/detect/sony_scan.py`.
