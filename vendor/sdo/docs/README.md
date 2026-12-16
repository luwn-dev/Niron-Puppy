# Техническая документация

| Раздел | Содержание |
|---|---|
| [Типизированный frontend](../frontend/typed/README.md) | Локальные u64, независимый от ISA typed IR и нативный адаптер D1 |
| [PURR v0.1](../tools/purr/README.md) | Карточка действующего подмножества, подсказки и проверенные примеры |
| [Дорожная карта](DEVELOPMENT_ROADMAP.md) | Самохостинг, BOLT/BITE, RUNE, WOOF/MEoW, PURR, PALC, RIFT, Quill и критерии приёмки |
| [Рабочая база](NIRON_DEVELOPMENT_BASELINE.ru.md) | Полный журнал требований, кандидатов и аудита |
| [Genesis](GENESIS.md) | Bootstrap, стадии G0–G5, воспроизводимость |
| [Crystal](CRYSTAL.md) | ISA, ABI, форматы и прямое кодирование |
| [Индексы и erasure](INDEX_ERASURE.md) | Типы, память, доверенная граница |
| [SEC](SEC.md) | Эквивалентность вычислений и ограничения |
| [Компактный компилятор](COMPACT_COMPILER.md) | Архитектурные решения, аудит, источники |
| [Перенос семантических алгоритмов](PROTOTYPE_PORT.md) | Выбор совместимых механизмов и границы переноса |
| [Аудит манифеста](MANIFEST_AUDIT.md) | Инварианты, границы и безопасные оптимизации |
| [Аудит самохостинга](SELF_HOSTING_AUDIT.md) | Проверки размера, памяти, манифеста и следующий этап |
| [Рабочие цепочки](TOOLCHAIN_PROFILES.md) | Выбор минимальных наборов стадий |

Точные протоколы, машинные образы и ограничения находятся в README каждого компонента в каталогах `genesis/`, `core/`, `crystal/`. Общая история разработки ведётся в корневом CHANGELOG.

Исторические замеры и отчёты сохранены в [archive](../archive/README.md). Действующие грамматики находятся в README соответствующих стадий Genesis.

- [Language profile: SDO laws, syntax choices and NIR2](LANGUAGE_PROFILE.md)

- [Future design: native backend, proof chain, bounded causality, NiCE and optional NUC](FUTURE_DESIGN.md)
- [Security profiles: ASLR/PIE, capabilities, proof boundaries and defense in depth](SECURITY_PROFILES.md)
