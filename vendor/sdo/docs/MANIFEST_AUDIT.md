# Аудит реализации и компактности

База аудита — 8f751b9 (V4), все пять CI jobs успешно завершены.
Проверены контракты всех 20 x64 Linux машинных стадий, избранные участки
их native source и перенос из раннего экспериментального check.rs
(split/merge, branch joins, lifetime-aware placement). Это инженерный аудит
границ, не полная формальная верификация всех машинных инструкций.

| Компонент | Соответствие в пределах контракта | Оставшееся ограничение |
|---|---|---|
| G0 | Строгий streaming, no heap | Доверенный seed, не compiler |
| NAS0 | Проверяемые symbolic fixups | Raw code, 64 KiB, 256 labels |
| NAS1 | Именованные символы | Raw code и фиксированные таблицы |
| NAS2 | Кодирование регистров | Не проверяет безопасность программы |
| NAS3 | Машинные memory ops | Адреса только в доверенной стадии |
| Flat formats | Прямой ELF/PE | Raw payload, fixed base, неполный linker |
| Static writer | RX/R/RW, BSS, checked ABS64 | Фиксированные размеры и нет ASLR/unwind |
| Layout | Checked aligned placement, constant memory | Не causal allocator |
| Stream ELF | Streaming, checked span, GNU_STACK | Не весь RAM budget, не PIE |
| Core V0 | Causal acquire/access/release | Отдельный сертификат, не связь с кодом |
| Core V1 | Physical byte conflicts | Один топос, finite graph |
| Core V2 | Checked plan drives emission | Один топос, trusted ABI |
| Core V3 | Disjoint typed domains, ownership and lowering | Нет alias reuse/CFG |
| Core V4 | Physical split/merge, structured branch ownership joins | Отдельный checker, не full typestate |
| Core T0 | Минимальная битовая упаковка | Нет полного domain typing |
| Core T1 | Checked read, erased domain IDs | Trusted ABI, динамический guard |
| Core T2 | Checked write, neighbor preservation | Exclusive physical ownership precondition |
| Direct D0 | Pure closed u64 IR | Стековый subset, не general compiler |
| Direct D1 | Register cache and checked spill | Не SSA allocation |
| SEC R0 | Native constant evaluation | Только pure closed u64; R1/R2 reference only |
| Core V5 | Causal reuse + lowering for initialized overlapping views | Не свежие объекты, не automatic allocation, не CFG |

Перенесённые правила V4 проверяют непересечение физических байтов,
потребление родительского права, точное покрытие дочерними диапазонами,
слияние правильных siblings и равенство множеств владения при join.
Не перенесены глобальные ticks/phases, числовые lifetime intervals
как основание причинного reuse, Rust/C99 backend, epoch descriptors.
Старый interval analysis, field initialization, AD, rollback, windows,
7D/8D остаются в плане. V5 адаптирует только причинно безопасную часть
переиспользования памяти: last release must happen-before new acquire.
Отсутствие runtime ticks не исключает номера событий как compile-time
топологическое свидетельство. Отсутствие malloc не доказывает суммарный
No-Heap budget. Не стирать реальные данные, guard или completion.

## Измеренные небольшие оптимизации

Layout: 361 -> 327 B (−34 B, −9.42%), стандартные ELF headers 120 B,
машинные инструкции 241 -> 207 B. Не менялись грамматика, alignment,
overflow, output prefix, статусы, retries и maximum 24 B явного стека.
Использованы короткие регистровые записи для доказанно малых значений,
переиспользование syscall fd, 32-bit тесты результата (read/write <=16,
Linux errno range), более короткие immediates. Без overlapping ELF
headers, новых ISA extensions или предположений о начальных регистрах.
Локально старый и новый бинарники и независимый oracle совпали на 3010
входах. Реальный /dev/full и 8 локальных ptrace-инъекций (read/write
EINTR, EIO, ENOSPC, zero write) также совпали. CI сохраняет oracle и
150000-record stress test. Old SHA fe380536ccacac4c61ea3ec3baad2c109a88abcf063d581cdab39575ec56f64e;
new SHA d3627c3d808179eabe959d93fdd66acb26edee5255d32132a5a238b7514a0c37.
Это не формальное доказательство эквивалентности всех OS environments
и не измерение ускорения.

## Следующие возможности (не измеренные выигрыши)

1. Повторить безопасную оптимизацию коротких syscall loops и branch
   relaxation там, где доказан диапазон регистров. Не подменять
   64-bit arithmetic on sizes/offsets 32-bit arithmetic.
2. Объединить семантические проходы и общие ISA encoder tables после
   единого IR; альтернативные D0/D1 и ELF writers сохранять для регрессий,
   production selection не обязана включать все старые версии.
3. Group packed bit operations by physical byte, specialize aligned
   full-byte loads/stores; prove no neighbor/padding clobber and preserve
   byte ownership. V2/V3/V5 unrolled per-bit emission is intentionally
   simple; lowering can shrink payload more than host instruction tricks.
4. Dense binary IR: domain IDs, opcodes, bitsets and variable-width
   indices; version formats and check all lengths. Compiler metadata
   is not runtime user data. Streaming avoids input-sized workspace.
5. Native code uses the hardware ISA: binary, hex and assembly are
   different notations for identical bytes. Compressed ISA extensions
   (Thumb/RISC-V C) only for CPUs that support them; x86-16/32 cannot
   replace x86-64 ABI indiscriminately. AArch64 instructions are fixed
   32-bit. A custom VM/bytecode requires interpreter/translator and
   changes execution cost; do not count compressed payload alone.
   No packer/decompressor, ELF-header overlap or dependency on undefined
   initial registers for a nominal record. No mandatory external runtime.

Prioritize integrated semantic IR, frontend, bounded streaming, 5D–8D
and self-hosting over record-size micro-optimization. No global
manifest compliance claimed before full integration.

V5 compact revision: 1374 -> 1338 B, unchanged frame/ABI/protocol/payload. Byte state comparisons/writes for boolean fields and 32-bit tests of bounded syscall results; local old/new exact differential comparison on 5120 cases and boundary scenarios. V6 uses a causal first-fit allocator for single-lifetime private scratch objects, validates initialization of the observed element, and outputs a V5 plan checked again by the lowerer. General field typestate and unified CFG remain pending.
