# Niron Genesis: от машинных байтов до самохостинга

Статус: G0 и ограниченные стадии G1 реализованы; Core и Crystal развиваются параллельно. История этапов приведена в [CHANGELOG](../CHANGELOG.md). Общий линковщик, native hosts Windows/AArch64 и G2–G5 не завершены.

Цель: воспроизводить компилятор из минимального проверяемого машинного seed без обязательного внешнего компилятора, ассемблера или линковщика. ОС, загрузчик, оборудование и средство первоначальной записи байтов остаются частью явно описанной доверенной среды. Rust, C, LLVM, Cranelift, Python и внешние инструменты допустимы для независимых тестов, но не как обязательные ступени конечной Genesis-цепочки.

| Этап | Результат | Критерий |
|---|---|---|
| G0 Seed | Минимальный исполняемый hex-reader/emitter | Ручной аудит исходных байтов, детерминированное декодирование, проверка ошибок и границ |
| G1 Assembly | Небольшой собственный ассемблер с метками | Собирает себя, машинные кодировщики и программы проверки |
| G2 Core | Компилятор минимального Niron | Типизированные числа, конечные массивы, функции/flow, условные переходы, ограниченные циклы и статическое размещение |
| G3 Self-host | Компилятор Core на Niron | C1=G2(source); C2=C1(source); C3=C2(source); C2 и C3 побайтово совпадают при одинаковой конфигурации |
| G4 SDO | Полный интегрированный 1D–8D→0D прототип | Все уровни проверяются совместно, native исполнение |
| G5 Autopoiesis | Проверяемый синтез нового поколения | Доказательства/проверки кандидата, регрессии, воспроизводимость, возможность возврата к предыдущему поколению |

G0 не требует написания всего компилятора вручную в машинном коде. Первоначальные seed реализованы для Linux x86-64/AArch64 и Windows x86-64; это порядок реализации, а не ограничение архитектуры. Параллельное проектирование x86-64/AArch64 и ELF/PE начинается сразу. AArch64 Windows и macOS проверяются после соответствующих ABI/форматов.

[G1a](../genesis/assembler/README.md) воспроизводит собственный образ из символического исходника после материализации через G0. [G1b](../genesis/nas1/README.md) добавляет именованные символы и поэтапное мнемоническое кодирование, воспроизводя собственный образ через G1a. [G1c](../genesis/nas2/README.md) кодирует регистровые операции и непосредственные операнды алгоритмически. G1 содержит минимум ISA-специфичного кода, общий формат меток, секций, релокаций. G2/G3 переносят лексер, парсер, IR, анализатор и кодировщики на Niron. Статический бюджет компилятора задаётся на размер входа, число токенов, граф, символы, доказательства и выходной файл; превышение сообщает ошибку, а не выделяет кучу.

Самохостинг не равен доказанной корректности или безопасности. Бинарная сходимость дополняется независимыми тестами, проверкой сертификатов, сравнением машинного кода и по возможности diverse double compilation. Никакого автоматического непроверенного переписывания компилятора.

Ориентиры: [Stage0](https://github.com/oriansj/stage0), [live-bootstrap](https://github.com/fosslinux/live-bootstrap). Их код не объявляется частью Niron.

## Параллельная реализация semantic core

[Core V0](../core/verify/README.md) — 706-байтный нативный checker конечного причинного сертификата: disjoint regions, acquire/access/release, bounds, explicit DAG dependencies. Это ограниченный проверяющий фрагмент 4D/6D, не завершение G2/G4. Доверенная привязка всех реальных операций к сертификату ещё не реализована.

## Прямой машинный backend

[Crystal Direct D0](../crystal/direct/README.md) — нативный 753-байтный генератор проверяемого замкнутого u64 IR. Обычная компиляция этого подмножества не требует NAS: бинарный IR → машинные байты → Crystal ELF/PE. NAS сохраняется для начальной воспроизводимой сборки и аудита. Это частичный backend, не полный G2; region certificates и source-to-IR validation ещё не интегрированы.

[Crystal Direct D1](../crystal/direct_reg/README.md) — 1040 B, три регистровых слота и проверяемый spill, компактные immediate; прежний D0 сохранён для регрессий. Бюджет ограничивает фактические байты стека, не число логических значений. General SSA allocation и SEC остаются следующими этапами.

Core T1 (670 B): первый прямой динамический packed read с проверкой домена, размера и внешнего индекса. Общая привязка topos/ownership к IR остаётся следующим этапом. [Правила разработки](../AGENTS.md).

Optional G0 Fast: 344 B Linux x86-64, fixed 4096-byte in-place buffer; initial trusted G0 remains 255 B. Use Fast for bulk materialization after bootstrap. See genesis/fast/README.md for the I/O contract.

Standalone upstream: [Niron Genesis](https://github.com/LuwnFM/Niron-Genesis). Current Minimal 250 B, Fast 319 B, optional SSE2 SIMD 628 B (Linux x64). The 331/255-byte historical seeds remain in upstream history/. Pinned vendor policy: [genesis/UPSTREAM.md](../genesis/UPSTREAM.md).

Standalone Genesis now has optional compact NAS profiles (805/1335/1382/1179 B; 4951 B with Minimal). Upstream CI verified exact outputs, native reproduction and independent ISA oracles. The Niron-SDO default remains the pinned 5077 B chain pending full downstream compact-profile validation.
