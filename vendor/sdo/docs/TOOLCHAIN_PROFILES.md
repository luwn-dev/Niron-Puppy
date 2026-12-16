# Минимальные рабочие цепочки

Размеры полных Linux x86-64 ELF, не RAM, без OS и shell. Альтернативные
стадии остаются для независимых регрессий, не обязательны в каждом
production profile. После материализации G0 не нужен для обработки
бинарного IR.

| Подмножество | Используемые инструменты | Сумма |
|---|---|---:|
| Закрытые чистые u64 выражения | R0 481 + D1 1040 + Flat 2407 | 3928 B |
| Causal scratch plan, x64 Linux | V6 1219 + V5 1338 + Stream ELF 1396 | 3953 B |
| Causal scratch plan с фиксированным Static writer | V6 1219 + V5 1338 + Static 3548 | 6105 B |

Вторая и третья цепочки пока требуют trusted driver/binder для
формирования заголовка образа с фактическим extent, выравнивания
RW базы и проверки успешных exit status. Не считать их самостоятельным
компилятором исходного Niron. V5 покрывает V3 disjoint subset, V6
подаёт V5 тот же протокол; V0/V1/V2/V3/V4 остаются тестовыми/отдельными
реализациями. V4 пока нельзя заменить V5: split/merge и ветвление
не интегрированы. Не удалять старые инструменты до полного паритета.

Standalone Genesis minimum chain (G0 250 + NAS0 827 + NAS1 1344 + NAS2 1443 + NAS3 1213) = 5077 B. Fast 319 B and SIMD 628 B are optional replacements for bulk materialization; archived seeds are not required. The vendored snapshot is documented in genesis/UPSTREAM.md.

Native D1 named-module profile: D1 1040 + B0/E0 1816 + P2 1295 + P1 1050 + L1 1219 + L0 937 + Stream ELF 1396 = 8753 B of native tool images (excluding G0 and shell). B0/E0 is invoked twice but counted once. Named machine modules can skip D1 (7713 B). The offline driver requires shell/GNU file utilities, not Python, and stages output on disk. These are restricted Linux ELF profiles, not the complete SDO compiler or a total runtime memory measurement.
