# Niron-PUP

Niron-PUP — bootstrap seed и аналог stage0 для Niron.

Цепочка bootstrap: `G0 -> NAS/Fused -> Crystal -> Niron -> (в будущем tiny-C/TCC/GCC)`.

Лицензия: 0BSD.

## Структура

- `seed/` — seed-файлы G0 (x86_64, aarch64) и профили.
- `stage0/` — U0/U1/P0-P2/L0-L1/fused, host/windows.
- `core/` — верификация и упаковка (V0-V6, T0-T2).
- `crystal/` — Crystal-стадия (R0/D0/D1/B0/E0, stream_elf, layout, formats, static).
- `docs/` — документация bootstrap-цепочки.
- `MISSING.md` — отсутствующие/повреждённые файлы.
- `chain.md` — схема цепочки bootstrap.
