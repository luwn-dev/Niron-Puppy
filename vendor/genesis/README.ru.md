<div align="center">

# NIRON · GENESIS

**Нативные байты. Воспроизводимая основа.**

Минимальный bootstrap, ассемблер, кодирование без потерь и обработка машинных данных.

[![Native CI](https://github.com/luwn-dev/Niron-Genesis/actions/workflows/genesis.yml/badge.svg)](https://github.com/luwn-dev/Niron-Genesis/actions/workflows/genesis.yml) · [Скачать](https://github.com/luwn-dev/Niron-Genesis/releases) · [English](README.md)

</div>

## Инструменты

| Компонент | Назначение | Хост |
|---|---|---|
| [G0](genesis/seed/README.md) | Строгий потоковый HEX-декодер, 250 Б на Linux x64 | Linux x64/ARM64, Windows x64 |
| [Fast](genesis/fast/README.md) / [SIMD](genesis/simd/README.md) | Буферизированное декодирование и SSE2 | Linux x64 |
| [Unified NAS](unified/README.md) | Компактный ассемблер, 3536 Б | Linux x64 |
| [F1-C](fused/compact/README.md), [F2-Sparse](fused/sparse/README.md), [U0](fusion/direct/README.md) | Альтернативные профили NAS | Linux x64; [U0 Windows x64](host/windows/README.md) |
| [U1](fusion/typed/README.md) | Потоковые типизированные записи без лимита 64 КиБ | Linux x64/ARM64, Windows x64 |
| [P0](fusion/producer/README.md), [P1](fusion/producer/indexed/README.md), [P2](fusion/producer/sort/README.md) | Имена модулей, разрешение и построение индекса | Linux x64 |
| [L1](fusion/modules/README.md) / [L0](fusion/link/README.md) | Размещение и релокации плоского образа | Linux x64 |
| [NiCE-Adaptive](adaptive/README.md) / [A2](adaptive/blocks/README.md) | Проверяемое кодирование записей без потерь | Linux x64 |

NAS кодирует поддерживаемое подмножество x86-64/AArch64. U0 запускается нативно на Windows x64 без WSL и CRT; P0–P2/L0/L1 пока требуют Linux x64. Компоненты применимы отдельно для bootstrap и генерации бинарных образов, но пока не заменяют полноценный компилятор или ELF/COFF-линковщик. Размеры ELF не включают память ОС и рабочие буферы.

## Быстрый старт

Скачайте подходящий бинарник из Releases, когда он доступен, либо материализуйте канонический HEX доверенным инструментом. Linux x64:

```sh
python3 -c "from pathlib import Path; Path('g0').write_bytes(bytes.fromhex(Path('genesis/seed/x86_64-linux.hex').read_text()))"
chmod +x g0
./g0 < unified/x86_64-linux.hex > nas
chmod +x nas
./nas 0 < unified/x86_64-linux.nas0 > nas-rebuilt
cmp nas nas-rebuilt
./nas a < examples/memory42-x64.nas3 > machine.bin
```

Режимы NAS 0–3 соответствуют отдельным стадиям, a объединяет их. Сохраняются лимиты 64 КиБ на промежуточный поток и 256 числовых меток. Более крупные заранее сгенерированные модули обрабатываются отдельной цепочкой. Результат публикуется только при успешном завершении.

## NiCE и масштабирование

NiCE (Niron Cardinality Encoding) выбирает точные представления по числу состояний и измеренной стоимости обработки. Dense16 применяется в F1-C, разреженные записи — в F2, U0 исключает генерацию промежуточного HEX на двух верхних границах. Adaptive A0/A1 выбирает формат целого потока, A2 — блоков по 256 записей. [Сравнения](docs/NICE.md) · [Adaptive](docs/NICE_ADAPTIVE.md).

P2 строит сортированный индекс, P1 разрешает имена, L1 размещает модули, L0 применяет релокации. P0 — компактная независимая альтернатива. Проверены образы более 64 КиБ, 10 000 символов и релокаций. Постоянная явная рабочая память не ограничивает автоматически память ОС или приложения.

```sh
./nice-sort < named.bin 1<> indexed.bin
./nice-indexed < indexed.bin > modules.bin
./nice-layout < modules.bin > manifest.bin
./nice-link < manifest.bin > image.bin
```

Используйте новый временный каталог, пустой индексный файл с чтением/записью и проверку статуса каждой стадии. Точные бинарные форматы описаны рядом с компонентами. Формирование исполняемых файлов и типизированный IR — в [Niron SDO / Crystal](https://github.com/luwn-dev/Niron-SDO).

## Проверка и документация

После первого seed нативная цепочка не требует внешнего компилятора или кучи. Образы проверяются каноническими HEX/NAS, независимым ассемблерным аудитом и CI. [Технический указатель](docs/README.md) · [Замеры](docs/BENCHMARKS.md) · [Изменения](CHANGELOG.md) · [План](https://github.com/luwn-dev/.github/blob/main/ROADMAP.md).

Исторические эталоны archive/ не входят в релизный инструментарий.

## Связь с дорожной картой SDO

Genesis остаётся компактной проверяемой bootstrap-цепочкой и инструментом для ассемблера/модулей. [Дорожная карта SDO](https://github.com/luwn-dev/Niron-SDO/blob/main/docs/DEVELOPMENT_ROADMAP.md) предусматривает проверяемые бюджеты ресурсов, свидетельства владения и причинный replay над ней; произвольные NAS/машинные байты не получают эти гарантии автоматически. Сохраняются независимые стадии, контракты хостов/целей и канонические HEX/NAS, дифференциальные тесты, отсутствие обязательной внешней зависимости.

## Лицензия

[Apache License 2.0](LICENSE).

### Исследование оптимизации seed

Канонический G0 x64 (250 Б) не изменён. Отдельный [кандидат HEX+LF (222 Б)](genesis/seed/README.md#experimental-hexlf-profile-not-canonical) с обычными ELF-заголовками намеренно сужает грамматику. Fast и SSE2 SIMD уже доступны; локальные замеры сравнивают одинаковые выходные байты. Далее — ограниченный поиск токенов, безопасное сканирование комментариев, слияние стадий NAS. Минимальный размер и ускорение не гарантируются без замеров; NAS не универсальный компрессор.
