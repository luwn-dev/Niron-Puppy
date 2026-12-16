# Аудит инструментария перед самохостингом — 2026-12-16

Базовые main: Genesis `aeaaa6d`, SDO `fe9670b`, Bootstrap `f19ce2d`.
Источник требований: ARCHITECTURE.md и AGENTS.md. Это инженерная проверка
ограниченных контрактов, не формальная верификация всего инструментария
или доказательство оптимального размера. Сравнивать только равные
функции и полные executable/working-memory/latency показатели.

## Результат аудита

| Стадия | ELF x64, байт | Фактическая граница / решение |
|---|---:|---|
| G0 | 250 | 8+8 B явного стека, строгий HEX; эксперимент 242 B upstream, оставить pin пока CI |
| G0 Fast / SIMD | 319 / 628 | Буферный быстрый путь; SIMD не всегда быстрее форматированного HEX |
| NAS0 / NAS1 / NAS2 / NAS3 | 827 / 1344 / 1443 / 1213 | Проверки отдельных форматов; 64 KiB и 256 имён; NAS1 frame 139280 B; bootstrap/audit, не production frontend |
| Unified NAS | 3536 | Общий kernel, 139296 B + 24 B явной памяти, сохраняются ограничения и текстовые intermediate |
| U0 / U1 upstream | 3913 / 861 | U1 streaming 64 B frame + call scratch, нет cap 64 KiB; opcode subset, raw escape trusted, нет relocations/ownership |
| P0 / P1 / P2 | 952 / 1050 / 1295 | P0 квадратичный, P2+P1 bounded O(S log S + R log S) именных операций, disk index 8*S; не general compiler |
| L1 / L0 | 1219 / 937 | Layout/relocations, 4288+8 / 4224+16 B frames; неизменяемые seekable inputs, нет общей COFF/ELF object linking |
| V0 / V1 | 706 / 630 | Раздельные конечные сертификаты причинности/packed-byte hazards |
| V2 / V3 | 1030 / 1302 | Проверенный план привязан к native lowering для ограниченных областей |
| V4 | 1169 | Split/merge и structured branch join, ещё отдельно от полного lowering |
| V5 / V6 | 1338 / 1219 | V5 проверяет alias reuse; V6 first-fit causal placement, frame 8248+8 B; один lifetime/domain, нет general CFG |
| T0 / T1 / T2 | 518 / 670 / 725 | Packed bits / indexed read/write; RMW требует владения физическими байтами |
| R0 / D0 / D1 | 481 / 753 / 1040 | Pure u64 fold/lowering; 3 cached slots, D1 frame 65536+16, не полный SSA |
| Crystal layout / stream ELF | 327 / 1396 | Проверяемые смещения/сегменты, RX/RW, streaming; не общий memory budget |
| Crystal Flat / Static | 2407 / 3548 | Старые fixed layout профили, отдельные ELF/PE; нет general binder PE |
| B0/E0 | 1816 | 4352+16 B; D1-only ELF module emitter; доверенный связь IR/code, не полная ownership certificate |
| Source seed S0 (новый) | 797 | Pure closed source -> D1 IR, 24 KiB + 24 B, первая source-language цепочка |

Windows/AArch64 нужны отдельные host/target проверки. Upstream G0
AArch64 376 B, Windows 1536 B. U1 Linux ARM64 892 B, Windows 5120 B;
экспериментальный PE 2048 B сохраняет loaded bytes и секции.
См. [Genesis seed](https://github.com/luwn-dev/Niron-Genesis/tree/main/genesis/seed)
и [U1](https://github.com/luwn-dev/Niron-Genesis/tree/main/fusion/typed).
Регрессионные альтернативы не нужно суммировать как mandatory runtime.
Native D1 named pipeline 8753 B; с S0 9550 B без G0/shell/OS.
Никакой оптимизации за счёт исключения проверок или небезопасного
слияния RX/RW, overlap ELF headers, зависимости от неопределённых
начальных регистров, удаления runtime state.

## Локальная проверка

x86-64: независимая GNU as/objcopy byte-for-byte проверка всех 18 Core/
Crystal images и 11 Genesis images (seed, NAS0–3, Unified, P0–P2/L0/L1).
NAS1 три поколения; P0/P1/P2 и L0/L1 тесты с 10k symbols/relocations,
стресс 1 MiB, U1 native 121 сценарий включая все пары регистров и
1 MiB; исходный Windows PE аудирован как файл. V0 600, V1 6400, V2 1280
планов + 1280 графов, V3 2560 native executions, V4 6400, V5 5120,
V6 1280 layouts + 1280 negative + 2560 native executions; B0/E0 и
Crystal Fusion native Linux x64 прошли. D1 x64 255 программ; T0/R0
прошли свои проверки. Полные cross-ISA suites (Unified, D0/D1,
T1/T2 и typed) требуют clang для ARM oracle, отсутствующий на данном
локальном хосте; полная матрица остаётся за CI. Не выдавать cross output
за native ARM execution. S0 отдельный тест успешно компилирует исполняемый
ELF, проверяет 1000 IR сравнений, границы/транзакции и canonical bytes.

## Манифест и следующий рубеж

- No-Heap: фиксированные кадры машинных инструментов, но бюджет всей
  программы (stack, arenas, runtime) ещё не связан единым proof.
- No-Raw-Pointers: S0/D1 safe subset не принимает адреса. Genesis raw
  records и Crystal machine payload доступны только доверенным слоям.
- 4D: V4 split/merge + branch joins и V5/V6 causal reuse раздельны;
  никаких глобальных ticks/epochs ради сокращения кода. Причинный порядок
  и физические конфликты должны проверяться в общей IR.
- 6D: проверка должна быть привязана ко всем emitted operations,
  включая control flow и field initialization. Не принимать недоказанное.
- 1–3D packed domains частично реализованы, 5D/7D/8D и SEC R1/R2 нужно
  интегрировать, не объявлять отсутствующее выполненным.
- 0D: D1/B0 путь native и offline, но общая типизированная IR, секции,
  cross-section relocations и PE binder ещё нужны.

Порядок: S0 -> unified versioned typed IR -> локальные домены и функции ->
bounded loops/CFG with ownership joins -> module symbols/calls ->
native self-host subset -> переписать S0/компилятор на Niron ->
stage1/2/3 byte-reproduction, independent compiler comparisons.
Параллельно 1D–8D → 0D сквозной прототип, включая 5D/7D/8D в рамках
ограниченных контрактов. NiCE/CADC optional optimizer/format, не gate
самохостинга. Bootstrap pin обновляется после review CI, G0 + S0 +
Crystal import; не переносить экспериментальные seeds до принятия.
