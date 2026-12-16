# История разработки

Запись этапов, а не номера стабильных релизов. Размеры — полные нативные ELF-образы хоста Linux x86-64, включая заголовки.

| Этап | Основной результат | Размер |
|---|---|---:|
| G0 | Строгий потоковый декодер HEX; 331 → 255 → 250 Б при сохранении проверок | 250 Б |
| G0 Fast | Буферизованный строгий HEX-декодер, 4096 Б рабочего стека (344 → 319 Б) | 319 Б |
| G0 SIMD | SSE2 для плотного HEX, строгий скалярный fallback | 628 Б |
| G1a / NAS0 | Числовые метки, относительные и абсолютные фиксации | 827 Б |
| G1b / NAS1 | Именованные метки и ограниченные мнемоники | 1344 Б |
| G1c / NAS2 | Кодирование регистров и immediate, сравнения | 1443 Б |
| G1d / NAS3 | Операции памяти и смещения | 1213 Б |
| G1d.1 | Плоские ELF64/PE32+ | 2407 Б |
| G1d.5 | Статические RX/R/RW-секции, ABS64 | 3548 Б |
| G1d.6a | Потоковое размещение объектов (361 → 327 Б) | 327 Б |
| G1d.6b | Потоковый ELF с бюджетом | 1396 Б |
| Core V0 | Конечный причинный сертификат, до 64 событий и областей | 706 Б |
| Direct D0 | Прямое кодирование чистого u64 IR | 753 Б |
| Direct D1 | Три регистровых слота, spill и компактные константы | 1040 Б |
| T0 | Упакованное хранение bits/index | 518 Б |
| SEC R0 | Свёртка чистых замкнутых u64-выражений | 481 Б |
| T1 | Проверяемое динамическое чтение | 670 Б |
| T2 | Проверяемая запись с сохранением соседних битов | 725 Б |
| Core V1 | Проверка причинного порядка конфликтующих физических диапазонов | 630 Б |
| Core V2 | Проверка и прямой lowering одного packed topos | 1030 Б |
| Core V3 | Несколько доменов, линейный acquire/release и native lowering | 1302 Б |
| Core V4 | Линейное разделение/слияние и проверка состояний ветвей | 1169 Б |
| Core V5 | Причинно исключительное владение перекрывающимися представлениями, lowering (1374 → 1338 Б) | 1338 Б |
| Core V6 | Автоматическое причинное размещение и проверка инициализации scratch-объектов | 1219 Б |

Сумма — 25283 Б, включая альтернативные и исторические стадии; это не размер единого компилятора и не рабочая память. Точные форматы, доверенные предпосылки и методы проверки описаны в документации соответствующих компонентов.

## Следующие этапы

- Интеграция V3/V4 с типизированным IR, причинным CFG, проверяемым lowering и динамическими значениями.
- Связывание сертификатов с реальными операциями при lowering, bounded streams.
- Символы, расширенные релокации, PE layout, PIE/ASLR и native hosts.
- Frontend Core, самохостинг и интеграция всех уровней 1D–8D → 0D.

- Genesis Fusion integration fixture: pinned P0/L1/L0, native D1 callee, actual Crystal streaming ELF, cross-module ABS64/REL32/ARM BL and >64 KiB images; x64 and ARM64 execution checks. General verified module emitter remains pending.

- Crystal B0/E0: native 1816-byte fixed-base ELF bridge, D1 leaf module emission, checked manifest/section binding, pinned Genesis P1/P2 and transactional offline driver. Restricted x64/AArch64 ELF profile, not general verified IR lowering.

- Новый экспериментальный frontend локальных u64 (1236 Б) и независимый native NIR1 checker/folder (567 Б); воспроизводимы G0/NAS0. 1554 source и 5242 wire oracle checks, полная офлайн-сборка Crystal, запуск x64 и сохранение результата при ошибке. ARM64 — кросс-генерация и CI. Существующие S0/D1 без изменений.

## Native NIR2 arithmetic profile

- Separate native source seed (1391 B) and closed IR validator/lowerer (681 B); NIR1 byte contract unchanged.
- `let`/`var` aliases; `%`, `<<`, `>>` with explicit checked domains and precedence.
- Local x64: 2086 source oracle cases and 6298 wire oracle cases; offline Crystal and cross-target generation checked. Native ARM64 execution is included in CI, not verified locally.
