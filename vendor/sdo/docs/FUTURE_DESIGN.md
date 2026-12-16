# Niron — направления развития: доказательства, причинность и нативный backend

Дата: 2026-12-16. Статус: проектные решения и исследовательские задачи; не заявления о реализованных свойствах. Канонические wire-контракты и существующие seed сохраняются. См. [профиль языка](LANGUAGE_PROFILE.md), [политику безопасности](SECURITY_PROFILES.md) и [дорожную карту](DEVELOPMENT_ROADMAP.md). Не вводить новые акронимы для каждого прохода.

## 1. Приоритеты и независимый backend

- P0: Genesis → NAS → U0/U1 → Linker → Core V0–V6/T0–T2 → Crystal → frontend → минимальный воспроизводимый самохостинг. Нативное NIR2 — пока закрытый u64 subset, а не полноценный компилятор.
- P0: явный переносимый Typed IR, причинный IR, ISA-specific Machine IR; раздельные legalization/selection, allocation, emission и linking. Crystal D0/D1 — основа, а не готовый универсальный backend. Собственная AOT-кодогенерация без обязательных LLVM, Cranelift, libc или GC. Внешние oracle-инструменты допустимы для разработки, не в обязательной цепи bootstrap.
- Нативные цели x86-64/AArch64 Linux и x86-64 Windows, RAW для firmware. Сохранять минимальные seed, проверять размеры и скорость отдельно. 64–100 KiB для минимального self-hosting compiler — исследовательская цель, не оценка готового результата. Оптимизации: constant folding, peephole, dead code, простое register allocation; каждый проход с oracle и проверкой сохранения семантики.
- Stage2 == stage1 при закреплённых исходниках, целевой архитектуре и окружении — тест самохостинга/воспроизводимости, не proof correctness. Самохостящийся компилятор может воспроизводить собственную ошибку.

## 2. Сквозная сертификация (P0–P1)

Source → AST (синтаксический контракт) → Typed IR (типы, предикаты) → Causal IR (владение/порядок/ресурсы) → Machine IR (сохранение инвариантов) → native bytes (валидируемая ISA-семантика) → ELF/PE/RAW (компоновка, entry, permissions, relocations).
Каждая стадия может выдать проверяемый свидетель/сертификат, связанный с входом, выходом и версией semantics. Независимый checker проверяет утверждения и связывает их с реальным машинным кодом, а не просто хэширует сертификат. V4/V5/V6 — существующие компоненты, покрытие каждого свойства требует отдельной спецификации и доказательства. SEAL / niron verify — запланированная надстройка. Кодирование хэшей, canonical form, target/ABI/policy, ресурсы, imports и load mappings должны быть определены явно. Подпись происхождения отдельна от proof; подпись не доказывает корректность и хэш не является подписью.
Возможны отдельные .proof, встроенная неисполняемая секция или контейнер; проверяемые малые артефакты не обязаны нести всю историю компиляции. Измерять размер сертификатов и checker, не обещать 200 B/1 KiB.

## 3. Типы, права, причинные бюджеты (P1)

Capability memory: права (read/write/execute/delegate/revoke), границы, срок, владелец, identity/provenance; выдача только через доверенный источник, сужение прав монотонно, объединение только при доказанной совместимости ресурса и владения. Линейная передача exclusive прав, безопасные read views по отдельным правилам. Удалённая передача требует аутентификации, anti-replay, подтверждения/отзыва и обработки отказов; байты не дают полномочия сами по себе. Revocation не следует автоматически из linearity. CHERI — перспективный hardware target, не обязательная зависимость. На software backend checker или изоляция должны предотвращать подделку/обход authority; стоимость измеряется.
Иллюстративно: cap[File, Read], cap[File, Write]. Session types и линейный Result расширяют typestate. Доступ через FFI — явно доверенный контракт.
Контракты requires/ensures/invariant/decreases/budget композируются, начальное подмножество — конечные диапазоны, арифметика, ограниченные циклы и ресурсы. Доказанное стирается runtime согласно Erasure; недоказуемое либо отвергается в strict profile, либо требует явно проверяемого Result/profile. Не обещать решатель произвольных свойств. 
Bounded structured concurrency: scope/spawn, статические ёмкости каналов, владение и завершение на каждом пути, budget stacks/arenas/events. Deadlock freedom, liveness и termination — отдельные свойства, не следуют из ограничения памяти или lifetime.
Static causal scheduling: Static (полное статическое расписание), Causal (готовность по причинным зависимостям), Adaptive (bounded runtime scheduler). Не вводить обязательные глобальные тики; причинный DAG, стабильные IDs, независимые ветви исполняются параллельно, детерминированное разрешение конфликтов при необходимости. Физический TT/WCET — дополнительный профиль со спецификацией оборудования, кешей, прерываний, ОС и I/O. Число причинных событий не равно физическим циклам.
Versioned ABI: отдельно версии wire, ABI, layout, semantics and proof-policy, хэши интерфейсов, compatibility checks. Состояние мигрируется через типизированные схемы и проверяемые преобразования, не копированием адресов. Hot swap требует quiescence, linear handover и bounded in-flight state.
Zero-cost FFI: direct native calls при совпадении ABI/layout без маршалинга, когда это возможно. Явные bounds, ownership, side effects, worst-case resource use, callbacks, lifetime, imports; внешние непроверенные библиотеки вне safe guarantees. Изолировать при необходимости. Платформенный ABI (SysV, Windows x64, AAPCS64) проверять отдельно.

## 4. Replay, bounded nondeterminism, распределённость (P2–P3)

ECHO: журнал stable logical event/resource IDs, причинных зависимостей, scheduler choices, внешних входов, syscall outcomes, RNG, сетевых сообщений и ошибок. Фиксировать версию бинарника и схемы; хэши одни не восстанавливают payload. Replay воспроизводит наблюдаемую семантику при полной записи/model; не обещать физические timing, адреса или битовую идентичность всей RAM разных ISA/OS.
Bounded nondeterminism шире bounded entropy: отдельные проверяемые лимиты entropy_input (полученные случайные биты, не Shannon entropy), external_events, network_input, memory, workers, causal_steps. Исчерпание бюджета — явный Result или отказ по контракту. Не ослаблять криптографический RNG/ASLR и не путать ограничение получения данных с защитой от Spectre.
Time travel: ограниченные снимки арены, стека, регистров, task/queue state, checkpoint + journal, восстановление последнего снимка и replay до события. Внешние side effects не откатываются автоматически. Политика размера/переполнения журнала и доступа к конфиденциальным payload. Команды replay --to=event:N, --forward=N — дизайн.
BRIDGE: сначала детерминированная симуляция, затем локальный replay, затем распределённая запись/merge. Логические IDs, causal dependencies, bounded queues, backpressure, authentication, retries, deduplication, explicit loss/partition/crash model, capability handover. Воспроизведение записанных событий не означает детерминированность физической сети; гарантия liveness при partition требует предпосылок. Fault injection в симуляторе не заменяет hardware fault tolerance.

## 5. NUC — опциональный post-bootstrap контейнер (P3)

Не новый обязательный исполняемый формат и не замена ELF/PE/RAW. ОС не ищет ELF/PE в произвольной оболочке; отдельный host loader/extractor или стандартный native wrapper нужен для запуска. Firmware RAW загружает платформа. Один bundle может содержать несколько отдельно сгенерированных ISA/OS images; переносимый IR не превращает один native image в три ОС.
Предложенный NIRONUC1 (version/target/format/flags/code/data/proof/loader offsets and sizes) хранится как черновая идея, не frozen wire. Лучше directory of target-specific entries с bounds, canonical encoding, versioned ABI, proofs, resources, content digests и optional signatures. Проверка размера, overflow, disjoint ranges, target, limits и signed coverage; loader проверяет проверяемые claims перед загрузкой; W^X, non-executable metadata. Поддержать PIC/PIE и допустимые relocation types, fixed только в заявленных профилях. ASLR не отключать по требованию контейнера. Спецификацию и parser fuzzing — после стабилизации native formats/proofs, без отдельного репозитория и без обязательного NUC для G0; оценки 100/200 B не подтверждены.
Использования: multi-target distribution, reproducible content-addressed modules, версии/обновления/firmware, proofs и NiCE. Режимы nuc-elf/nuc-pe/nuc-direct — proposed labels, не доказанная возможность direct OS execution.

## 6. NiCE semantic compression (P2, самостоятельный трек)

G0/NAS hex decoder ≠ Cardinality Encoding. Сохраняются шесть NiCE-профилей: Tiny, Fast, Dense, Balanced, Direct, Archive. Domain schemas для SDO proofs, Typed IR/MIR, AST, types, machine-code patterns, game state/telemetry, networking. Семантическое кодирование сохраняет структурированные значения, но source formatting, exact bytes и unknown fields требуют отдельного lossless контракта. Direct operations/typecheck на encoded данных только при явной семантике и независимых тестах; canonical roundtrip + bounds/checker. Не заявлять, что все варианты быстрее/плотнее Zstd.
Benchmark: raw/native representation; Zstd level 1/3 и trained dictionary; NiCE alone; NiCE+Zstd (время encoding+compression+decoding, включая preprocessing); размер с dictionaries/metadata/decoder, peak memory, median/tail latency, разнородные и losing cases, fixed hardware and corpora. NiCE Archive — отдельный долгосрочный generic compression research, не prerequisite самохостинга.

## 7. Порядок реализации

1. Стабильный native bootstrap и Typed/Machine IR; независимый verifier и доказательства малых преобразований.
2. Surface typechecker, checked arithmetic, contracts, capabilities, bounded structured concurrency и causal scheduling.
3. Secure userland output, ABI / FFI, fmt/test/assist/build и минимальная stdlib. Профиль PIE не должен задержать сохранение проверенных seed.
4. Replay и proof packaging, versioned ABI migration, NiCE schemas.
5. NUC, reverse debugging, distributed execution, experimental unikernel.
Никаких произвольных заявлений «единственный в мире», «доказана безошибочность», «WCET бесплатно» или оценок в байтах без реализации и измерения.

Сравнительные precedents: [CompCert](https://compcert.org/doc/), [Cranelift](https://cranelift.dev/), [Go backend](https://go.dev/src/cmd/compile/README), [CHERI](https://www.cl.cam.ac.uk/research/security/ctsrd/cheri/), [SPARK contracts](https://learn.adacore.com/courses/Guidelines_for_Safe_and_Secure_Ada_SPARK/chapters/guidelines/robust_programming_practice/rpp09_use_precondition_and_postcondition_contracts.html), [FoundationDB simulation](https://apple.github.io/foundationdb/client-testing), [rr](https://rr-project.org/), [Zstandard RFC 8878](https://www.rfc-editor.org/rfc/rfc8878.html).
