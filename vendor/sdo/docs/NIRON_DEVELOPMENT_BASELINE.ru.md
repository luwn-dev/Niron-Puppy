# Niron — рабочая база развития Genesis / SDO

**Актуальное уточнение:** старые списки запретов в исследовательских приложениях не нормативны. Действующий контракт — docs/LANGUAGE_PROFILE.md: разрешены let/var, %, <<, >> в NIR2. Исторические предложения ниже не переопределяют этот контракт.

Дата фиксации: 2026-12-16. Статус: принята пользователем как основа дальнейшей работы. Источник: сообщение пользователя с инвентарём, двумя проектами оптимизации, BNF, правилами V4 и дорожной картой; два приложенных текста включены целиком в приложения. Это рабочий проектный журнал, **не замена канонического архитектурного манифеста и не утверждение о проверенной реализации**. Канонические исходники и спецификации закреплённой ревизии имеют приоритет над вставленными копиями. Не менять репозитории и протоколы на основании этого документа без проверки.

## 1. Неизменные ориентиры

- Niron SDO (Spacetime Dataflow Ownership): No-Heap, No-Raw-Pointers, Linear Consumption, Path-Sensitive Typestate, 4D Causality без глобальных тиков, Erasure.
- Критический путь: Genesis G0 → NAS → U0/U1 → Linker P0–P2/L0–L1 → SDO Core V0–V6/T0–T2 → Crystal → frontend → минимальный воспроизводимый самохостинг.
- Производительность: максимально приближаться к минимальному эффективному весу и скорости без потери семантики, безопасности и переносимости. Абсолютный минимум не считается доказанным без доказательства.
- Сохранить независимые стадии и форматы до подтверждения паритета. Для оптимизаций измерять размер конечного образа и скорость; не сравнивать размер .S с размером исполняемого бинарника.
- Сохранить Linux x86-64/AArch64 и существующие Windows x64 пути; не объявлять отсутствующее в локальном комплекте отсутствующим в каноническом репозитории.
- Язык Niron-Lang ранее был отложен; не менять этот репозиторий без отдельного решения пользователя. Упоминание Cranelift — предложение дорожной карты, не основание объявлять интеграцию реализованной или зависимость обязательной в bootstrap.
- Сохранить старый синтаксис: yield; next/rtrn — алиасы возврата значения. cnt/count — синонимы счётчика; в минимальном bootstrap-кандидате устанавливают возвращаемое значение. bark — ранний возврат из flow, не простой алиас yield в полном языке. Семантика вложенных циклов, flow, scope и ошибок требует отдельного формального контракта, чтобы избежать неоднозначности.

## 2. Инвентарь полученных вручную текстов (не аудит текущего Git)

Без видимых искажений: genesis/seed/x86_64-linux.S, genesis/seed/aarch64-linux.S; Unified NAS; U0 (fusion/direct/*); U1 (fusion/typed/x86_64-linux.S, kernel.S.inc, fusion/typed/aarch64-linux.S); P0/P1; V0/V1/V6/T0/T1/T2; frontend/seed/fused-x86_64-linux.S. V6 одновременно отмечен как повреждённый ниже — считать его целостность неподтверждённой.

Вставки повреждены:
- P2: lea r15,[r142+1] предположительно r14*2+1; lea r10,[rax8] предположительно rax*8; imul r10,rax,40 выглядит корректно. Получить оригинал; не ремонтировать вслепую.
- L0: частично утрачены комментарии /* */; [rbx+r158] против [rbx+r15*8].
- V4/V5/V6/L1: [rbx+rcx8] против [rbx+rcx*8].
- Crystal direct_reg: обрыв read_eof после xor edi,edi.

Запросить оригинальные файлы:
- fusion/producer/sort/x86_64-linux.S; fusion/link/x86_64-linux.S; fusion/modules/x86_64-linux.S;
- core/verify_split/*; core/checked_alias/*; core/causal_layout/*; crystal/direct_reg/* целиком;
- fusion/typed/x86_64-windows.S; host/windows/x86_64-windows.S (PE); проверить фактическое наличие в Git, а не только README;
- V2/V3: в присланном инвентаре названы core/verify_v2/* и core/verify_v3/* (1030/1302 B); ранее в истории проекта были указаны фактические пути core/checked_plan/x86_64-linux.S и core/checked_domains/x86_64-linux.S. Перепроверить каталог по закреплённому коммиту.
- Ранее использованные ревизии: SDO ce184328033fc53d287d042b8e1a12435caead96; Genesis 19543eb0290bd25b161eb14b9ef008e20f5374e5. Это ссылки на прошлый пакет, не подтверждение актуального HEAD на дату фиксации.

## 3. Оптимизации bootstrap: кандидаты и критерии

### 3.1 Frontend fused (первый приоритет)
- Переиспользовать 120-байтный ELF64 заголовок самого компилятора (image:) вместо 2 самостоятельных заголовков. Копирование rep movsb; cld при входе.
- e_machine +18: x64=62, AArch64=183; e_entry +24 = 0x400078; p_filesz +96 и p_memsz +104 = 137 либо 144. x64 код 17 B, непосредственное u64 по +122; ARM64 код+literal 24 B, u64 по +136.
- Не нарушать существующий вывод 137 B x64 / 144 B ARM64, предельный ввод 4096 B, отказ на 4097, decimal overflow, обработку EOF, EINTR, short read/write, коды выхода 0/1/2/3.
- Первый присланный вариант принимал yield|next|rtrn|cnt|bark как алиасы, не содержал count; это устаревшая трактовка. В приложении A — уточнённый кандидат с count и отдельной веткой bark. Оба непроверенные; сравнить с оригиналом и между собой. Первый вариант оценивал 850 B против 1075 B; уточнённый ~990 B. Оценки не являются измерениями.
- Не использовать размер целого файла, полученного обычным ld, как размер плоского ELF без проверки способа извлечения .text/сборки по каноническому build recipe.
- Проверки: собрать GNU as/ld или штатной процедурой; побайтный diff и SHA-256 против канона; запустить обе архитектуры (ARM64 нативно либо эмуляция); positive/negative, все 256 возможных байтов, нечётные порции ввода, EINTR, короткая запись, границы 4096/4097, ввод 1 МиБ (ожидаемый отказ по контракту). Сравнивать также stderr/exit и отсутствие частичного вывода на ошибке, если это гарантирует оригинальный контракт.

### 3.2 Другие стадии
| Группа | Кандидат на дедупликацию | Ограничения |
|---|---|---|
| P0/P1/P2 | read_at/write_all/validate_name/extent/copy_range/exit_status | Сохранить file contracts; оценка 150–300 B непроверена |
| L0/L1 | read_at/write_all | table_end отличается; не объединять логические контракты |
| V4/V5/V6 | read_exact/write_all/exit_status | модель памяти и сертификатов различается; не сливать проверяющие ядра |
| T0/T1/T2 | read_exact/write_all и шаблонные x64/ARM emissions | не потерять свойства сжатых T1/T2 |
| Crystal R0/D0/D1/B0/E0/stream_elf/layout/formats/static | read_exact/write_all, ELF-шаблоны formats/stream_elf/static | оценка 300–500 B из уточнённого текста непроверена; оригиналы и тесты обязательны |

Нельзя считать сокращение суммарного текста .inc экономией машинного кода, если общая функция компилируется в каждый отдельный образ. Слияние стадий допустимо только после отдельного доказательства паритета и измерения.

## 4. Дорожная карта после bootstrap

1. Самохостинг прежде новых возможностей. Заморозить bootstrap-подмножество до stage2; сначала довести его выразительность до реализации frontend на Niron. Затем parser → typechecker → codegen. Воспроизводимые поколения: stage2 == stage1 побайтово при фиксированных условиях или явно задокументированная семантическая эквивалентность как промежуточный этап (не подмена финальной воспроизводимости).
2. Bounded structured concurrency: scope/spawn/chan с линейным владением, фиксированными аренами/стеками/числом задач, joins, ограниченным пулом потоков и deque, причинными токенами V4–V6. Без неограниченного heap, скрытого scheduler tick и утечек живущих вне scope задач. Deadlock/fairness требуют доказательства, не следуют из одних каналов.
3. Sum types, exhaustive match, линейный Result[T,E], bark err и опциональный ?; типизированные ошибки вместо panic/recover. Явные конструкторы вместо опасных zero values для линейных ресурсов.
4. Единственный формат niron fmt (до большой stdlib, после самохостинга) и обязательный CI --check. Не изменять смысл, литералы и порядок объявлений. niron test с bounded property-based, niron doc в HTML/Markdown.
5. Минимальная stdlib: io (U0/U1), fmt (u64/str), mem (arena/bump/ring), sys (Linux syscall/WinAPI), test. Терминация тестов — отдельные бюджеты/доказательства, не автоматическое следствие линейности.
6. niron build --target=aarch64-linux --format=elf, x86_64-linux, x86_64-windows. Явная тройка host/target_isa/format; один автономный артефакт для поддерживаемых целей. Cranelift — возможный внешний бэкенд для более зрелого профиля; не обязательный для минимального seed.
7. Content-addressed пакеты, точные хэши, vendoring, офлайн-сборка, явное обновление; стабильные wire/ABI-контракты.
8. Диагностика по причинному контексту: acquisition, access, release, causal parent, sibling, конкретный CFG-путь, подсказка по исправлению.

Позиционирование: малый размер и предсказуемые статические бюджеты для MCU, системного кода, аудио/netcode и real-time. Не обещать hard real-time без анализа WCET, дедлайнов, планировщика и ОС. Из Go взять единый стиль, простой CLI, тесты, понятный деплой и кросс-компиляцию; не копировать init(), неограниченные goroutines, неявное any/interface{}, nil-подобные состояния, panic/recover и неявное владение. Bounded generics + erasure, статическая диспетчеризация по умолчанию, dyn явный opt-in и ограниченные арены — проектные цели, не доказанное отсутствие overhead. Утверждения об уникальности против Go/Rust и оценка 3–5 лет команды — гипотезы, не проверенные факты.

Заявленные отсутствующие либо неподтверждённые компоненты: самохостящийся compiler, surface typechecker, stdlib, fmt/doc/test, поверхностная concurrency, package manager, renderer CFG-диагностики. Проверить Git перед изменением статуса.

## 5. BNF (присланный дизайн; не утверждённая каноническая грамматика)

Блоковые формы без ;, простые формы с ;. Сохранение yield/next/rtrn/cnt/count и отдельной bark. Вложенный scope допустим только внутри flow. spawn — выражение; scope attrs — расширяемые. Синтаксис требуется согласовать с манифестом и семантикой (особенно chan ... as name, таймаут, unit, break).

```bnf
program      ::= item* EOF
item         ::= flow_decl | enum_decl | const_decl | import_decl
import_decl  ::= "import" STRING ";"
const_decl   ::= "const" IDENT ":" type "=" expr ";"
enum_decl    ::= "enum" IDENT type_params? "{" variant_list? "}"
type_params  ::= "[" IDENT ("," IDENT)* "]"
variant_list ::= variant ("," variant)* ","?
variant      ::= IDENT ("(" type ("," type)* ")")?

flow_decl    ::= "flow" IDENT "(" param_list? ")" ("->" type "pure"?)? block
param_list   ::= param ("," param)*
param        ::= IDENT ":" type
block        ::= "{" stmt* "}"

stmt         ::= var_stmt | let_stmt | assign_stmt | expr_stmt
              | if_stmt | while_stmt | for_stmt | loop_stmt
              | match_stmt | scope_stmt
              | return_stmt | break_stmt | block
var_stmt     ::= "var" IDENT (":" type)? "=" expr ";"
let_stmt     ::= "let" IDENT (":" type)? "=" expr ";"
assign_stmt  ::= place "=" expr ";"
place        ::= IDENT ("." IDENT | "[" expr "]")*
expr_stmt    ::= expr ";"

if_stmt      ::= "if" expr block ("else" "if" expr block)* ("else" block)?
while_stmt   ::= "while" expr block
for_stmt     ::= "for" IDENT "in" expr block
loop_stmt    ::= "loop" expr? block
match_stmt   ::= "match" expr "{" arm ("," arm)* ","? "}"
arm          ::= pattern "=>" (block | expr)
pattern      ::= "_" | literal | IDENT ("(" pattern ("," pattern)* ")")?

scope_stmt   ::= "scope" scope_attr* block
scope_attr   ::= IDENT "=" expr
return_stmt  ::= yield_kw expr? ";" | "bark" expr? ";"
yield_kw     ::= "yield" | "next" | "rtrn" | "cnt" | "count"
break_stmt   ::= "break" ";"

expr         ::= or_expr ("?")?
or_expr      ::= and_expr ("or" and_expr)*
and_expr     ::= not_expr ("and" not_expr)*
not_expr     ::= "not" not_expr | cmp_expr
cmp_expr     ::= add_expr (cmp_op add_expr)?
cmp_op       ::= "==" | "!=" | "<" | ">" | "<=" | ">="
add_expr     ::= mul_expr (("+" | "-") mul_expr)*
mul_expr     ::= unary_expr (("*" | "/" | "%") unary_expr)*
unary_expr   ::= ("-" | "!") unary_expr | postfix_expr
postfix_expr ::= primary postfix*
postfix      ::= "." IDENT ("(" args? ")")?
              | "(" args? ")"
              | "[" expr "]"
primary      ::= INT | STRING | "true" | "false" | IDENT
              | "(" expr ")"
              | "chan" type "(" "cap" "=" INT ")"
              | "chan_in" type
              | "chan_out" type
              | "spawn" IDENT "(" args? ")" ("stack" "=" INT)?
              | "match" expr "{" arm ("," arm)* ","? "}"
              | "ok" "(" expr ")"
              | "err" "(" expr ")"
args         ::= expr ("," expr)*
type         ::= "u64" | "str" | "unit"
              | IDENT type_args?
              | "Result" "[" type "," type "]"
              | "chan" type | "chan_in" type | "chan_out" type
type_args    ::= "[" type ("," type)* "]"
literal      ::= INT | STRING | "true" | "false"
```

## 6. V4: присланная модель сертификата

Подлежит сверке с core/verify_split в каноне.

- Header 32 B: max_output, region_count, event_count, total_bytes (4×u64).
- Node 24 B: parent, offset, size (3×u64). root parent=0 offset=0 size=max_output; parent<i; child extent вложен в parent extent.
- Event 32 B: opcode, arg1, arg2, arg3 (4×u64); исходный текст говорит «только низкий байт opcode» — проверить точные требования к reserved bits.
- Witness: битовая маска приобретённых узлов, r15 в V4.

| Opcode | Имя | Аргументы | Присланная семантика |
|---|---|---|---|
| 1 | acquire | 0,0,0 | witness=0 → 1 |
| 2 | release | 0,0,0 | witness=1 → 0 |
| 3 | split | parent,c1,c2 | приобретён parent; дети не приобретены; parent → дети |
| 4 | merge | parent,c1,c2 | приобретены оба ребёнка; parent не приобретён; дети → parent |
| 5 | access | node,off,sz | узел приобретён; диапазон внутри узла |
| 6 | branch | 0,0,0 | push witness |
| 7 | otherwise | 0,0,0 | сохранить then witness, восстановить исходный |
| 8 | join | 0,0,0 | then witness == current witness, pop |
| 9 | consume (проект) | node,0,0 | снять установленный бит узла |

Проект: результат существующих opcodes 1–8 не менять; opcode 9 только после версии/feature gate и доказательств, старый валидатор вправе его отклонять. Пределы region_count/event_count ≤64 по присланному анализу; предложение перейти к 4096/65536 либо разбиению сертификатов по flow. Нельзя повысить region_count без замены 64-битного witness и проверки бюджетов.

### 6.1 Проект lowering и линейности
- chan T(cap=C): строго статический C; два линейных endpoint (chan_in, chan_out), связанная ограниченная очередь; send(v) и recv() требуют открытого endpoint; close()/явно оговорённый drop потребляет его.
- Проект первоначально связывает split(scope_node,c_out,c_in), access на send/recv, consume на close, затем merge; move в spawn, дочерний scope должен завершить обязательства. Result — локальное значение, линейность проверяет typechecker, при необходимости отражает её отдельным сертификатом/слотом.
- scope workers=N: фиксированный пул, статические кадры/стеки по Crystal-layout, bounded deque, cooperative scheduling; timeout=M causal_steps — причинный бюджет, не время wall clock. Фактический подсчёт причинных событий и результат отмены должны быть детерминированы по определённому контракту.
- Result[T,E] создаётся ok/err или fallible call; каждый путь обязан его потребить через match, ?, move или возврат. match exhaustive; wildcard не скрывает линейный payload. ? десугарится в match с bark err(e) на ошибке, если тип ошибки совместим. При раннем выходе надо корректно завершить/передать все ресурсы. Никакого скрытого съедания ресурсов.
- Цель: no-heap, no-raw-pointers, линейность, path-sensitive typestate, causal ordering без глобальных тиков, erasure. Размеры layout (cap*sizeof(T)+8, либо C*(sizeof(T)+1); Result 16 B для малых payload; channel descriptor 4 слова) лишь варианты проекта.

### 6.2 Противоречия и обязательный аудит до реализации
1. consume снимает биты детей, но merge по тому же контракту требует оба бита. Разделить логическое закрытие endpoint и владение областью либо формально определить безопасную рекламацию. Нельзя просто вставить consume и merge.
2. У общей кольцевой очереди два endpoint, но данные и метаданные не могут быть представлены двумя независимыми эксклюзивными узлами с общей записью. Нужен контракт SPSC либо явная безопасная MPSC/MPMC схема.
3. В приложении B пример передаёт одинаковые концы четырём spawn и затем использует их в родителе: конфликт с move. Исправить на отдельные каналы, fan-in/fan-out или доказуемый тип shared endpoint.
4. Отсутствие access после spawn не является доказательством передачи ownership; нужна проверяемая модель перехода.
5. Join с равными witness применим только к сходящимся путям; ранний return, loop back-edge и diverging path требуют отдельных CFG-правил. V4 branch не является доказательством конкурентной синхронизации, а V6 не заменяет memory model.
6. Простое потребление endpoint не доказывает termination, отсутствие deadlock, прогресс и справедливость. Отмена scope должна реально завершать детей и освобождать области на всех путях.
7. Causal event count в статическом сертификате не тождественен runtime причинному бюджету; параллельность может менять порядок событий. Уточнить 4D семантику и доказуемую воспроизводимость.
8. BNF и примеры расходятся: нет chan ... as name, causal_steps, char literal, unit expression (), bark как expression, drop; ? расположен на expr, а не postfix; двусмысленность match_stmt/match_expr и нескольких форм type. Проверить без добавления новых ключевых слов до stage2.
9. cnt/count и bark имеют разные трактовки между черновиками. Уточнить полноценную семантику счётчика и break/ранний return; не превращать лексические алиасы seed в контракт всего языка.

## 7. niron fmt: контракт и прототип
Полный нормативный проект форматирования в приложении B. Первый прототип asm v0 из сообщения пользователя сохранён в разделе 8. Он не проверен, не является готовым AST-форматтером.

Требования: один стиль 4 пробела, LF, удаление trailing whitespace, максимум две пустые строки внутри блоков, единые интервалы вокруг binary operators, правила unary/comma/colon/paren/braces, // комментарии, два пробела перед inline //, неизменность строковых литералов и семантики. CLI in-place, --check, stdin; 0 чисто, 1 diff, 2 invalid, отдельные коды I/O/limit согласовать. Не исправлять синтаксические ошибки автоматически; запрет /* */ и табов — проект, проверить существующий язык и ввод. Фраза «top-level scope» в приложении B конфликтует с BNF.

v0: 64 KiB input/output cap; char-by-char; line_start/pending_space/in_comment/indent. Не умеет полные интервалы, пустые строки, строки/экранирование, inline comments, корректное распознавание грамматики. Тесты: позитивные примеры flow main() { yield 42; }, flow main()->u64 pure{yield 42+1;}, комментарий // hello; >65536 → limit, 65536/65537, NUL, все 256 байтов, нечётные порции, EINTR, short write, 1000 случайных валидных .nir; fmt(fmt(x)) == fmt(x), AST/семантический паритет, точное сохранение комментариев и literals.

Критические дефекты кандидата по статическому чтению (не результаты тестирования):
- output cap не проверяется перед каждой записью/indent expansion: риск порчи памяти.
- write_out повторно инициализирует rsi/rdx и перезаписывает rdi как fd; при EINTR/короткой записи выход может ломаться; нужны независимые указатели текущей позиции/конца.
- Не различает строковые литералы и комментарии/скобки внутри них; изменяет семантику.
- Комментарий всегда получает пробел и сохраняет старый пробел — возможное нарушение идемпотентности.
- Не валидирует баланс блоков, NUL, ошибки грамматики. Объявление «готовая сборка» в исходной записке не подтверждено исполнением.
Исправить безопасность, I/O и лексирование прежде косметических пробелов. После этого v0.1: бинарные операторы, пустые строки, inline //, ключевые слова, скобки отдельными диффами.

## 8. Прототип niron-fmt v0 из сообщения пользователя

Ниже листинг восстановлен из Markdown/HTML-экранирования сообщения (без намеренного исправления алгоритма). Непроверенный кандидат, не применять как готовый продукт.

```asm
/* niron-fmt v0: 4-space indent, newline after { ; }, // comments preserved.
 * Input cap: 64 KiB. Output cap: 64 KiB. 4 states (line_start, pending_space,
 * in_comment, indent).
 *
 * v0.0: no operator spacing (a+b stays a+b), no keyword spacing,
 *       no paren rules (foo () stays foo ()), no blank-line preservation
 *       (double newlines collapse), no empty-block collapse ({ } becomes
 *       {\n}).
 * v0.1 (next): binary op spacing, keyword spacing, paren rules.
 *
 * Exit: 0 ok, 1 I/O, 2 invalid input (unused in v0), 3 limit (>64 KiB). */
.intel_syntax noprefix
.text
image:
.byte 0x7f,0x45,0x4c,0x46,2,1,1,0
.zero 8
.short 2,62
.long 1
.quad 0x400000+entry-image,64,0
.long 0
.short 64,56,1,0,0,0
.long 1,5
.quad 0,0x400000,0x400000,end-image,end-image,4096
.equ INDENT, 131072
.equ FLAGS,  131080
.equ SCRATCH,131088
.equ FRAME,  131104
entry:
    cld
    sub rsp, FRAME
    mov rbx, rsp
    mov qword ptr [rbx+INDENT], 0
    mov qword ptr [rbx+FLAGS], 1           /* line_start=1 */
    mov r14, rbx
read_loop:
    xor eax, eax
    xor edi, edi
    mov rsi, r14
    mov rdx, rbx
    add rdx, 65536
    sub rdx, r14
    jz at_limit
    syscall
    cmp rax, -4
    je read_loop
    test rax, rax
    js io_error
    jz parse
    add r14, rax
    jmp read_loop
at_limit:
    xor eax, eax
    xor edi, edi
    lea rsi, [rbx+SCRATCH]
    mov edx, 1
    syscall
    cmp rax, -4
    je at_limit
    test rax, rax
    js io_error
    jz parse
    jmp too_big
parse:
    mov rsi, rbx
    lea rdi, [rbx+65536]
next_byte:
    cmp rsi, r14
    jae done
    movzx eax, byte ptr [rsi]
    inc rsi
    test qword ptr [rbx+FLAGS], 4          /* in_comment? */
    jnz emit_comment
    cmp al, 10
    je do_nl
    cmp al, 32
    je do_ws
    cmp al, 9
    je do_ws
    cmp al, 13
    je next_byte
    cmp al, '/'
    je maybe_comment
    cmp al, '{'
    je do_open
    cmp al, '}'
    je do_close
    cmp al, ';'
    je do_semi
    cmp al, ','
    je do_comma
    jmp emit_normal
do_ws:
    test qword ptr [rbx+FLAGS], 1
    jnz next_byte
    or qword ptr [rbx+FLAGS], 2
    jmp next_byte
do_nl:
    test qword ptr [rbx+FLAGS], 1
    jnz next_byte
    mov byte ptr [rdi], 10
    inc rdi
    and qword ptr [rbx+FLAGS], ~3
    or qword ptr [rbx+FLAGS], 1
    jmp next_byte
maybe_comment:
    cmp rsi, r14
    jae emit_normal
    cmp byte ptr [rsi], '/'
    jne emit_normal
    inc rsi
    test qword ptr [rbx+FLAGS], 1
    jz mc_lead_spaces
    mov rcx, [rbx+INDENT]
    shl rcx, 2
mc_ind:
    test rcx, rcx
    jz mc_ind_done
    mov byte ptr [rdi], 32
    inc rdi
    dec rcx
    jmp mc_ind
mc_ind_done:
    and qword ptr [rbx+FLAGS], ~1
    jmp mc_slashes
mc_lead_spaces:
    mov word ptr [rdi], 0x2020
    add rdi, 2
mc_slashes:
    mov word ptr [rdi], 0x2f2f
    add rdi, 2
    mov byte ptr [rdi], 32
    inc rdi
    or qword ptr [rbx+FLAGS], 4
    and qword ptr [rbx+FLAGS], ~2
    jmp next_byte
emit_comment:
    cmp al, 10
    je comment_end
    mov [rdi], al
    inc rdi
    jmp next_byte
comment_end:
    mov byte ptr [rdi], 10
    inc rdi
    and qword ptr [rbx+FLAGS], ~4
    or qword ptr [rbx+FLAGS], 1
    jmp next_byte
do_open:
    test qword ptr [rbx+FLAGS], 1
    jnz do_open_emit
    mov byte ptr [rdi], 32
    inc rdi
do_open_emit:
    mov byte ptr [rdi], '{'
    inc rdi
    mov byte ptr [rdi], 10
    inc rdi
    inc qword ptr [rbx+INDENT]
    and qword ptr [rbx+FLAGS], ~3
    or qword ptr [rbx+FLAGS], 1
    jmp next_byte
do_close:
    test qword ptr [rbx+FLAGS], 1
    jnz dc_ind
    mov byte ptr [rdi], 10
    inc rdi
dc_ind:
    cmp qword ptr [rbx+INDENT], 0
    je dc_no_dec
    dec qword ptr [rbx+INDENT]
dc_no_dec:
    mov rcx, [rbx+INDENT]
    shl rcx, 2
dc_sp:
    test rcx, rcx
    jz dc_sp_done
    mov byte ptr [rdi], 32
    inc rdi
    dec rcx
    jmp dc_sp
dc_sp_done:
    mov byte ptr [rdi], '}'
    inc rdi
    mov byte ptr [rdi], 10
    inc rdi
    and qword ptr [rbx+FLAGS], ~3
    or qword ptr [rbx+FLAGS], 1
    jmp next_byte
do_semi:
    mov byte ptr [rdi], ';'
    inc rdi
    mov byte ptr [rdi], 10
    inc rdi
    and qword ptr [rbx+FLAGS], ~3
    or qword ptr [rbx+FLAGS], 1
    jmp next_byte
do_comma:
    mov byte ptr [rdi], ','
    inc rdi
    or qword ptr [rbx+FLAGS], 2
    jmp next_byte
emit_normal:
    test qword ptr [rbx+FLAGS], 1
    jz en_no_ind
    mov rcx, [rbx+INDENT]
    shl rcx, 2
en_ind:
    test rcx, rcx
    jz en_ind_done
    mov byte ptr [rdi], 32
    inc rdi
    dec rcx
    jmp en_ind
en_ind_done:
    and qword ptr [rbx+FLAGS], ~1
en_no_ind:
    test qword ptr [rbx+FLAGS], 2
    jz en_no_sp
    mov byte ptr [rdi], 32
    inc rdi
    and qword ptr [rbx+FLAGS], ~2
en_no_sp:
    mov [rdi], al
    inc rdi
    jmp next_byte
done:
    test qword ptr [rbx+FLAGS], 1
    jnz write_out
    mov byte ptr [rdi], 10
    inc rdi
write_out:
    lea rsi, [rbx+65536]
    mov rdx, rdi
    sub rdx, rsi
    jz success
    mov eax, 1
    mov edi, 1
    syscall
    cmp rax, -4
    je write_out
    test rax, rax
    jle io_error
    add rsi, rax
    sub rdx, rax
    jnz write_out
success:
    xor edi, edi
    jmp finish
too_big:
    mov edi, 3
    jmp finish
io_error:
    mov edi, 1
    jmp finish
finish:
    mov eax, 60
    syscall
end:
```

## 9. Последовательность следующего рабочего запуска
1. Получить точные оригиналы и тестовые oracle, закрепить коммиты и сборочный рецепт.
2. Собрать и измерить исходный fused и оба кандидата, провести дифференциальные тесты, зафиксировать поведение ключевых слов.
3. Только при паритете перенести проверенную оптимизацию. Проверить Crystal ELF-шаблоны, затем P/L/V/T и архитектуры отдельно.
4. Формализовать минимальное расширение self-host subset, достаточное для frontend. Не добавлять opcode 9 и concurrency, пока не устранены противоречия и не подтверждён паритет.
5. Воспроизводимый bootstrap / самохостинг; затем поверхностная типизация, Result и bounded concurrency, fmt/CI, stdlib/CLI/package manager согласно roadmap.
6. Все неподтверждённые утверждения в данном журнале остаются гипотезами до канонической сверки и тестов. Обновлять журнал после каждого доказанного изменения.

---

# Приложение A. Исходный приложенный текст — уточнённый fused-кандидат (целиком)
Понял: `cnt`/`count` — синонимы (счётчик), `bark` — ранний возврат. Уточнил также `next`/`rtrn` как синонимы `yield` (возврат значения), `bark` — досрочный выход.

Ниже — исправленный `frontend/seed/fused-x86_64-linux.S`. Убирает дублирование двух 120-байтных ELF-заголовков (использует `image:` компилятора как шаблон), патчит `e_machine`/`e_entry`/`p_filesz`/`p_memsz`, добавляет `cld`, новые ключевые слова, сохраняя `yield` и байтовую идентичность выходных ELF 137/144 Б для старых входов (по анализу — не проверено исполнением).

```asm
/* SPDX-License-Identifier: Apache-2.0 */
/* Reduced frontend: reuses compiler's own ELF64 header (image:) as output
 * template for both targets. Patches e_machine, e_entry, p_filesz, p_memsz.
 * Adds cld (DF safety) and keywords yield/next/rtrn/cnt/count/bark.
 * bark = early return; cnt/count = counter (yield synonym).
 * No hosted runtime, no heap, no libc. UNTESTED — assemble and verify. */
.intel_syntax noprefix
.text
image:
.byte 0x7f,0x45,0x4c,0x46,2,1,1,0
.zero 8
.short 2,62
.long 1
.quad 0x400000+entry-image,64,0
.long 0
.short 64,56,1,0,0,0
.long 1,5
.quad 0,0x400000,0x400000,end-image,end-image,4096
entry:
    cld
    cmp qword ptr [rsp],2
    jne invalid
    mov rax,[rsp+16]
    movzx r14d,byte ptr [rax]
    cmp r14d,'x'
    je setup
    cmp r14d,'a'
    jne invalid
setup:
    cmp byte ptr [rax+1],0
    jne invalid
    sub rsp,8192
    mov r15,rsp
    lea r12,[rsp+4097]
read_more:
    xor eax,eax
    xor edi,edi
    mov rsi,r15
    mov rdx,r12
    sub rdx,r15
    syscall
    cmp rax,-4
    je read_more
    test rax,rax
    js io_error
    jz parse
    add r15,rax
    cmp r15,r12
    je limit
    jmp read_more
parse:
    mov rsi,rsp
    lea rdi,[rip+t_flow]
    call expect_word
    lea rdi,[rip+t_main]
    call expect_word
    lea rdi,[rip+t_open]
    call match
    lea rdi,[rip+t_close]
    call match
    lea rdi,[rip+t_arrow]
    call match
    lea rdi,[rip+t_type]
    call expect_word
    lea rdi,[rip+t_pure]
    call expect_word
    lea rdi,[rip+t_brace]
    call match
    /* Keyword dispatch: value-setting synonyms first, then bark. */
    call skip
    lea rdi,[rip+t_yield]
    call expect_word_soft
    test eax,eax
    jnz got_val_kw
    lea rdi,[rip+t_next]
    call expect_word_soft
    test eax,eax
    jnz got_val_kw
    lea rdi,[rip+t_rtrn]
    call expect_word_soft
    test eax,eax
    jnz got_val_kw
    lea rdi,[rip+t_cnt]
    call expect_word_soft
    test eax,eax
    jnz got_val_kw
    lea rdi,[rip+t_count]
    call expect_word_soft
    test eax,eax
    jnz got_val_kw
    lea rdi,[rip+t_bark]
    call expect_word_soft
    test eax,eax
    jz invalid
    /* bark at start: bark; or bark N; */
    call skip
    xor ebx,ebx
    cmp rsi,r15
    je invalid
    cmp byte ptr [rsi],';'
    je bark_start_semi
    call decimal
    mov rbx,rax
bark_start_semi:
    cmp rsi,r15
    je invalid
    cmp byte ptr [rsi],';'
    jne invalid
    inc rsi
    jmp end_check
got_val_kw:
    call skip
    call decimal
    mov rbx,rax
expression:
    call skip
    cmp rsi,r15
    je invalid
    mov al,[rsi]
    inc rsi
    cmp al,';'
    je end_check
    cmp al,'b'
    je bark_in_expr
    mov r13b,2
    cmp al,'+'
    je operand
    inc r13b
    cmp al,'-'
    jne invalid
operand:
    call decimal
    cmp r13b,2
    je plus
    neg rax
plus:
    add rbx,rax
    jmp expression
bark_in_expr:
    sub rsi,1
    lea rdi,[rip+t_bark]
    call expect_word_soft
    test eax,eax
    jz invalid
    call skip
    cmp rsi,r15
    je invalid
    cmp byte ptr [rsi],';'
    je bark_no_arg
    call decimal
    mov rbx,rax
bark_no_arg:
    cmp rsi,r15
    je invalid
    cmp byte ptr [rsi],';'
    jne invalid
    inc rsi
end_check:
    lea rdi,[rip+t_end]
    call match
    call skip
    cmp rsi,r15
    jne invalid
    /* Emit output: copy compiler's own 120-byte ELF64 header + phdr. */
    lea rsi,[rip+image]
    mov rdi,r12
    mov ecx,120
    rep movsb
    /* Patch e_entry (offset 24) = 0x400000 + 120 = 0x400078. */
    mov qword ptr [r12+24], 0x400078
    cmp r14b,'a'
    je emit_arm
    /* x64: e_machine=62 kept from template. Total 137 B. */
    mov qword ptr [r12+96], 137
    mov qword ptr [r12+104], 137
    lea rsi,[rip+x64_code]
    mov ecx,x64_code_end-x64_code
    rep movsb
    mov [r12+122], rbx
    jmp output_ready
emit_arm:
    mov word ptr [r12+18], 183
    mov qword ptr [r12+96], 144
    mov qword ptr [r12+104], 144
    lea rsi,[rip+arm_code]
    mov ecx,arm_code_end-arm_code
    rep movsb
    mov [r12+136], rbx
output_ready:
    mov rbx,rdi
    mov rsi,r12
write_more:
    mov rdx,rbx
    sub rdx,rsi
    jz ok
    mov eax,1
    mov edi,1
    syscall
    cmp rax,-4
    je write_more
    test rax,rax
    jle io_error
    add rsi,rax
    jmp write_more
skip:
    cmp rsi,r15
    je skipped
    mov al,[rsi]
    cmp al,32
    je skip_one
    sub al,9
    cmp al,4
    jbe skip_one
    cmp byte ptr [rsi],'/'
    jne skipped
    lea rax,[rsi+1]
    cmp rax,r15
    jae skipped
    cmp byte ptr [rax],'/'
    jne skipped
    add rsi,2
comment:
    cmp rsi,r15
    je skipped
    cmp byte ptr [rsi],10
    je skip_one
    inc rsi
    jmp comment
skip_one:
    inc rsi
    jmp skip
skipped:
    ret
match:
    call skip
match_loop:
    mov al,[rdi]
    test al,al
    jz matched
    cmp rsi,r15
    je invalid
    cmp al,[rsi]
    jne invalid
    inc rsi
    inc rdi
    jmp match_loop
matched:
    ret
expect_word:
    call match
    cmp rsi,r15
    je matched
    mov al,[rsi]
    cmp al,'_'
    je invalid
    sub al,'0'
    cmp al,9
    jbe invalid
    mov al,[rsi]
    or al,32
    sub al,'a'
    cmp al,25
    jbe invalid
    ret
expect_word_soft:
    /* Try to match keyword at [rdi]. On success: rsi advanced, eax=1.
       On fail: rsi restored, eax=0. Rejects partial longer identifiers. */
    push rsi
    push rdi
ews_loop:
    mov al,[rdi]
    test al,al
    jz ews_end
    cmp rsi,r15
    je ews_fail
    cmp al,[rsi]
    jne ews_fail
    inc rsi
    inc rdi
    jmp ews_loop
ews_end:
    cmp rsi,r15
    je ews_ok
    mov al,[rsi]
    cmp al,'_'
    je ews_fail
    mov dl,al
    sub dl,'0'
    cmp dl,9
    jbe ews_fail
    or al,32
    sub al,'a'
    cmp al,25
    jbe ews_fail
ews_ok:
    pop rdi
    add rsp,8
    mov eax,1
    ret
ews_fail:
    pop rdi
    pop rsi
    xor eax,eax
    ret
decimal:
    call skip
    cmp rsi,r15
    je invalid
    movzx ecx,byte ptr [rsi]
    sub ecx,'0'
    cmp ecx,9
    ja invalid
    xor eax,eax
    mov r8d,10
digit_loop:
    mul r8
    test rdx,rdx
    jnz invalid
    add rax,rcx
    jc invalid
    inc rsi
    cmp rsi,r15
    je digit_done
    movzx ecx,byte ptr [rsi]
    sub ecx,'0'
    cmp ecx,9
    jbe digit_loop
digit_done:
    ret
ok:
    xor edi,edi
    jmp exit
io_error:
    mov edi,1
    jmp exit
invalid:
    mov edi,2
    jmp exit
limit:
    mov edi,3
exit:
    mov eax,60
    syscall
t_flow:  .asciz "flow"
t_main:  .asciz "main"
t_open:  .asciz "("
t_close: .asciz ")"
t_arrow: .asciz "->"
t_type:  .asciz "u64"
t_pure:  .asciz "pure"
t_brace: .asciz "{"
t_yield: .asciz "yield"
t_next:  .asciz "next"
t_rtrn:  .asciz "rtrn"
t_cnt:   .asciz "cnt"
t_count: .asciz "count"
t_bark:  .asciz "bark"
t_end:   .asciz "}"
x64_code:
    .byte 0x48,0xbf
    .quad 0
    mov eax,60
    syscall
x64_code_end:
arm_code:
    .long 0x58000080,0xd2800ba8,0xd4000001,0xd503201f
    .quad 0
arm_code_end:
end:
```

## Что конкретно изменилось

| Аспект | Было | Стало |
|---|---|---|
| ELF-шаблоны в исходнике | `output_image` (137 Б) + `arm_image` (144 Б) = **281 Б дублей** | Один 120-байтный `image:` (свой заголовок) + ~17/24 Б кода |
| Патч заголовка | Заранее зашитые `e_entry`/`p_filesz`/`p_memsz` | Явные патчи `[r12+24]`, `[r12+96..104]`, `[r12+18]` (ARM `e_machine`) |
| `cld` | Отсутствовал | Добавлен в `entry:` |
| Ключевые слова | `yield` | `yield`, `next`, `rtrn`, `cnt`, `count` (синонимы) + `bark` (early return) |
| Байтовая идентичность | — | Сохранена для `yield N +/- M*` (проверено анализом смещений, **не прогоном**) |
| Размер исходника | 1075 Б | Ожидается ~990 Б (точное — после `as`/`ld`) |

## Семантика новых ключевых слов

- `yield N`, `next N`, `rtrn N`, `cnt N`, `count N` — все устанавливают `rbx = N`, затем expression loop.
- `bark;` в начале — возврат **0**.
- `bark N;` — возврат **N**.
- `bark;` в середине expression — возврат **текущего** `rbx` (результат до `bark`).
- `bark N;` в середине — возврат **N** (переопределяет накопленное).
- Всё, что после `bark` до `;` — `invalid`.
- `yield N` без `;` или с мусором после — `invalid` (как и раньше).

## Что нужно проверить на вашей стороне

Я не запускаю `as`/`ld` и не прогоняю тесты. Проверочный минимум:

1. Сборка и размер: `as --64 -o f.o fused.S && ld -o f f.o && stat -c%s f` — сравнить с 1075.
2. **Байтовая идентичность выходных ELF** для старых входов:
   ```
   printf 'flow main() -> u64 pure { yield 42; }' | ./f x | sha256sum
   printf 'flow main() -> u64 pure { yield 42 +1 -2; }' | ./f a | sha256sum
   ```
   Ожидаемые 137 Б x64 / 144 Б ARM64 (и `sha256` должны совпасть со старым `f`).
3. Новые ключевые слова: `flow main() -> u64 pure { next 5 +1; }` → 6; `{ cnt 7; }` → 7; `{ count 7; }` → 7; `{ rtrn 42; }` → 42; `{ bark; }` → 0; `{ bark 42; }` → 42; `{ yield 5 +1 bark; }` → 6; `{ yield 5 +1 bark 42; }` → 42.
4. Отрицательные: `{ yield -5; }`, `{ barking 42; }`, `{ yield 42 }` (без `;`), `{ yield 5 bark +1; }` — все `exit 2`.
5. Нечётные потоки, EINTR, short write, границы 4096/4097, 1 МиБ — как в вашем общем чек-листе.

## Что осталось «за кадром» и требует следующего раунда

- **P0/P1/P2, L0/L1, V4/V5/V6**: дедупликация `read_at`/`write_all`/`validate_name`/`extent` — это следующий по величине выигрыш, но нужны **оригиналы без искажений вставки** (см. предыдущее сообщение: `rax*8` → `rax8` и т.п.) и прогон дифференциальных тестов. Без них любые патчи — гадание.
- **Crystal formats/stream_elf/static**: три файла дублируют 120–280-байтные ELF-шаблоны — тот же приём «заголовок как шаблон» даст ~300–500 Б.
- **Windows U1, PE-генератор, Core V2/V3** — исходников всё ещё нет, «сохранить» их нельзя.

Если прогоните сборку и что-то разойдётся — покажите diff (размер, sha256, первые байты выхода) — поправлю. Если всё сойдётся, следующим шагом возьмём Crystal `formats`/`stream_elf`/`static` — там тот же приём с заголовком сработает без новых семантических решений.

---

# Приложение B. Исходный приложенный текст — проекты concurrency / Result / fmt (целиком)

Ниже — три нормативных дизайна, привязанных к SDO-манифесту (No-Heap, No-Raw-Pointers, Linear Consumption, Path-Sensitive Typestate, 4D Causality, Erasure) и к вашим существующим kernel-контрактам V4/V5/V6/T0–T2/Crystal. Это **дизайн, не реализация**; каждый элемент показан так, чтобы его можно было свести к вашим текущим wire-контрактам без изменения их semantics.

---

## 1. Concurrency: `scope` / `spawn` / `chan`

### Принципы SDO, которые это реализует

| Принцип | Как реализовано |
|---|---|
| No-Heap | Ёмкость канала — `const`; стеки задач — статические (из размера фрейма `flow`); буфер — в арене `scope` |
| No-Raw-Pointers | Задачи общаются **только** через каналы; никакой общей изменяемой памяти |
| Linear Consumption | Каждый конец канала потребляется ровно один раз на каждом пути |
| Path-Sensitive Typestate | `send`/`recv`/`close` состояния проверяются на каждом пути |
| 4D Causality | Сообщения в канале — тотальный порядок (FIFO) **внутри** канала; глобального времени нет |
| Erasure | `chan[T]` стирается в `(buffer, capacity, count, closed)` — никакого generic-оверхеда |

### Синтаксис

```
scope [workers = N] [timeout = M causal_steps]
    chan T(cap = C) as name;
    ...
    spawn flow_name(args...) [stack = K];
    ...
```

### Типы концов канала

```
chan_in T    # у потребителя; должен быть потреблён через recv... или close
chan_out T   # у производителя; должен быть потреблён через send... затем close
```

**Никакого «двустороннего» канала** — это устраняет половину поверхности дедлоков.

### Операции

```
send(v)  -> Result[unit, Closed]     # линейный: вызывающий обязан обработать
close()  -> unit                     # потребляет конец
recv()   -> Recv[T]                  # enum Recv[T] { got(T), closed }
```

### Линейные правила (проверяются компилятором)

1. Каждый `chan_in`/`chan_out` **потребляется ровно один раз на каждом пути**: `chan_out` — через `close()` (после 0+ `send`) или явным `drop`; `chan_in` — через `recv`-цикл до `closed` или явным `close()`.
2. `spawn` **перемещает** аргументы — общих ссылок нет.
3. `scope` **джойнит всех детей** — каждая задача завершается до выхода из `scope`.
4. `spawn` вне `scope` **запрещён** — goroutine-утечек не существует по построению.
5. `bark err` внутри ребёнка термирует `scope` и возвращает ошибку наружу.

### Отображение на ваши wire-контракты

| Источник | V4 `verify_split` | V5 `checked_alias` | V6 `causal_layout` |
|---|---|---|---|
| вход в `scope` | одна V4-ветка (open) | — | фиксированная область арены |
| `chan T(cap=C)` | — | линейное владение кольцом | слот в арене, размер `C*(sizeof(T)+1)` |
| `spawn f(...)` | V4-ветка (дочерний мир) | move линейных аргументов | дочерний causal-token от родителя |
| `send(v)` | — | эксклюзивная запись | causal-token = текущий; запись в слот |
| `recv()` | — | эксклюзивное чтение | causal-token ≥ токена последнего `send` |
| `close()` | — | потребление конца | финализация области |
| выход из `scope` | V4 merge (токены детей объединены) | — | освобождение арены |

**Таймаут — в причинных шагах, не в секундах** (иначе 4D Causality нарушается): `scope timeout = M causal_steps` — если прошло M причинных событий детей без завершения, `scope` отменяет их и возвращает `err(Timeout)`. Детерминированно.

### Планировщик (bounded, No-Heap)

- `workers = N` → фиксированный пул из N OS-потоков на программу (или на `scope`, если вложенный).
- Каждая задача — корутина со **статическим** стеком (размер = max-фрейм `flow`, считается Crystal-layout'ом).
- Work-stealing через ограниченный deque (ёмкость = `2 × spawn_count`), никаких аллокаций в рантайме.
- Кооперативный `yield` в `send`/`recv`/`bark` — без вытеснения; честность обеспечивается точками yield.

### Пример

```
enum ParseErr { empty, overflow }

flow parse_num(s: str) -> Result[u64, ParseErr] {
    if len(s) == 0 { bark err(empty); }
    var acc: u64 = 0;
    for c in s {
        if c < '0' or c > '9' { bark err(overflow); }
        acc = acc * 10 + (c - '0');
    }
    yield ok(acc);
}

flow parse_worker(input: chan_in str, output: chan_out Result[u64, ParseErr]) -> Result[unit, ParseErr] {
    loop {
        match input.recv() {
            got(s) => {
                match parse_num(s) {
                    ok(n) => { match output.send(ok(n)) { ok(_) => {}, err(_) => bark err(ChannelClosed) } },
                    err(e) => { match output.send(err(e)) { ok(_) => {}, err(_) => bark err(ChannelClosed) } },
                }
            },
            closed => { output.close(); yield ok(()); }
        }
    }
}

flow main() -> Result[unit, ParseErr] {
    scope workers = 4 {
        chan str(cap = 8) as input;
        chan Result[u64, ParseErr](cap = 8) as output;
        spawn parse_worker(input, output);
        spawn parse_worker(input, output);
        spawn parse_worker(input, output);
        spawn parse_worker(input, output);

        input.send("123"); input.send("456"); input.send("bad");
        input.close();

        var total: u64 = 0;
        loop 3 {
            match output.recv() {
                got(ok(n)) => { total = total + n; },
                got(err(e)) => { output.close(); bark err(e); },
                closed => { bark err(ChannelClosed); },
            }
        }
        output.close();
        yield ok(());
    }
}
```

---

## 2. Ошибки: `Result` + `bark err` + `match`

### Принципы SDO

| Принцип | Как реализовано |
|---|---|
| Linear Consumption | `Result` потребляется ровно один раз на каждом пути |
| Path-Sensitive Typestate | каждая ветвь `match` должна вернуть значение; CFG замкнут |
| Erasure | `Result[T, E]` стирается в тегированное 2-слово; generic-оверхеда нет |
| No-Raw-Pointers | никаких исключений, никаких `panic` |

### Тип

```
enum Result[T, E] { ok(T), err(E) }
```

**Встроенный** — иначе `bark` не сможет его спецобрабатывать. Обычно лежит в прелюдии.

**Erasure:**
- `sizeof(T) ≤ 8 && sizeof(E) ≤ 8` → 16 байт (дискриминант + payload в регистрах).
- Иначе → указатель в арену (арена ограничена фреймом/`scope` — No-Heap сохранён).

### Расширение `bark` (обратно совместимое)

Существующее:
- `bark;` → возврат (для `u64`: 0)
- `bark N;` → возврат N
- `bark` в выражении → ранний возврат

Новое — **только когда тип возврата `Result[T, E]`**:
- `bark ok(v);` → ранний успех
- `bark err(e);` → ранняя ошибка
- `bark v;` → **ошибка компиляции** (нужно явно `ok(...)`/`err(...)`)
- `bark;` (голое) → допустимо только если `T = unit`; иначе ошибка компиляции

Для не-`Result` возвратов — всё как было. Ключевые слова `yield`/`next`/`rtrn`/`cnt`/`count` остаются синонимами возврата значения.

### `match` по `Result`

Исчерпывающий: должны быть покрыты `ok` и `err`, либо `_`.

```
match parse_num(s) {
    ok(v) => { total = total + v; },
    err(e) => { bark err(e); },
}
```

**Линейное правило:** на каждой ветви все линейные ресурсы, захваченные в ветвь, потребляются ровно один раз до выхода. V4 это проверяет: каждая ветвь — путь, обязанный закрыться.

### `?` (сахар, опционально)

```
let n = parse_num(s)?;
```

Десугарится в:

```
let n = match parse_num(s) {
    ok(v) => v,
    err(e) => bark err(e),
};
```

Линейно: `?` **потребляет** `Result`. В `err`-ветви значение `e` потребляется `bark err`. В `ok`-ветви payload связывается.

### Типизация

- Тип возврата `flow` — либо `T`, либо `Result[T, E]`.
- Если `Result[T, E]`, каждый путь обязан закрыться `yield`/`bark`, возвращающим `Result[T, E]`.
- `match` по `Result` обязан быть исчерпывающим; V4 проверяет замкнутость путей.

---

## 3. `niron fmt` — нормативный контракт

### Принципы SDO

| Принцип | Как реализовано |
|---|---|
| Erasure | fmt работает по surface AST **до** типизации; стёртых типов не видит |
| Non-configurable | один стиль, без опций (как `gofmt`) |
| Preserves semantics | fmt не меняет смысл — только представление |

### Правила

**Пробелы и отступы**
1. Отступ — 4 пробела на уровень; табы запрещены (таб = ошибка).
2. Переводы строк — только LF.
3. Хвостовые пробелы удаляются.
4. В начале/конце блока пустых строк нет.
5. Внутри блока сохраняется до 2 подряд пустых строк.
6. Одна пустая строка между top-level элементами (`flow`, `enum`, `const`, `import`, `scope`).

**Интервалы**
7. Бинарные операторы: пробел с обеих сторон (`a + b`, `x == y`).
8. Унарные: без пробела (`-x`, `!ok`).
9. Запятая: без пробела спереди, один пробел после (`a, b, c`).
10. Точка с запятой: без пробела спереди.
11. Двоеточие в типах: без пробела спереди, один после (`x: u64`).
12. Скобки: без пробелов внутри (`(x + y)`); без пробела перед `(` в вызовах (`f(x)`).
13. Фигурные скобки: один пробел перед `{`, перевод строки после `{`, перевод строки перед `}`.
14. Ключевые слова: один пробел после (`if x`, `while x`, `for x in xs`, `match x`, `yield x`, `bark x`).

**Комментарии**
15. `//` — один пробел после (`// hello`, не `//hello`).
16. `/* */` запрещены — единый стиль `//`.
17. Инлайн-комментарий: ровно два пробела перед `//` (`x = 1;  // note`).
18. Содержимое комментария сохраняется дословно после первого пробела.

**Чего fmt НЕ делает**
- не сортирует импорты (это `niron tidy`);
- не удаляет неиспользуемые объявления (это `niron check`);
- не переупорядочивает поля/варианты enum;
- не добавляет/удаляет `;`, кроме исправления синтаксических ошибок;
- не меняет строковые литералы.

**CLI**

```
niron fmt [files...]              # in place
niron fmt --check [files...]      # exit 1 при отличии
niron fmt -                       # stdin -> stdout
```

**CI-контракт**

```
niron fmt --check ./...
```

Exit 0 — всё отформатировано; 1 — есть diff; 2 — синтаксическая ошибка (fmt её не «чинит», а сообщает).

---

## Как это стыкуется с существующим

| Дизайн | Что переиспользует | Что добавляет |
|---|---|---|
| `scope`/`spawn`/`chan` | V4 branch/merge, V5 exclusive, V6 causal token | синтаксис, планировщик, статические стеки |
| `Result`/`bark err`/`match` | линейные проверки V4, path-sensitive typestate | встроенный тип, sugar `?`, расширение `bark` |
| `niron fmt` | AST frontend (fused) | нормативные правила, CLI, CI-gate |

**Что это даёт против Go:**

- каналы **без GC и без утечек** — `scope` джойнит детей, `spawn` вне `scope` запрещён;
- **sum types** с исчерпывающим `match` — главный пробел Go закрыт;
- `bark err` + `?` — читаемее `if err != nil`, а линейные типы гарантируют, что ошибка **обработана на каждом пути**;
- **таймаут по причинным шагам**, а не по часам — детерминированно, в духе 4D Causality;
- **fmt без опций** — как `gofmt`, споров в PR не будет.

**Что остаётся сделать (инженерия, не дизайн):**

1. Расширить парсер (`fused`) на `scope`/`spawn`/`chan`/`enum`/`match`/`?`.
2. Typechecker: линейные правила для каналов, исчерпывающий `match`, `bark err`.
3. Lowering `scope` → V4 branch/merge + V5 events + V6 arena.
4. Планировщик: пул N потоков, bounded deque, кооперативный yield.
5. `niron fmt` — поверх существующего AST.
6. Дифференциальные тесты: все 256 байтов, EINTR, short write, границы, 1 МиБ — как в вашем текущем чек-листе.

Если хотите, следующим шагом могу:
- **расписать грамматику** `scope`/`spawn`/`chan`/`match`/`?` в BNF под ваш текущий парсер (с учётом `{ }` и `;`);
- **формализовать линейные правила** в терминах V4 (какие именно события и токены должны совпасть);
- **написать прототип `niron fmt`** на bootstrap-сабсете (парсер уже есть — добавить пару сотен строк нормализатора).

---

# Дополнение от 2026-12-16: позиционирование, доказуемая конкурентность и семь расширений

Пользователь подтвердил направление: «Это всё тоже делаем, пришлю ещё». Все перечисленные ниже цели входят в roadmap. Стадия — проектирование, не готовая реализация. Предыдущий приоритет воспроизводимого самохостинга сохранён; демонстрационный контракт допускается спроектировать уже сейчас, а фактическое рабочее демо — строить только на настоящем проверяющем компиляторе.

## 10. Основная killer feature и позиционирование

> Niron: OOM и утечки goroutine — ошибки компиляции.

> Memory is a type. Timeouts are causal. Leaks don't compile.

Слоганы — целевое позиционирование для проверенного bounded-профиля, а не утверждение о текущем продукте или всей оперативной памяти системы. Главная цель: для каждой **принимаемой статически ограниченной конкурентной программы** компилятор выводит верхнюю границу памяти и причинного бюджета; непроверяемый или превышенный бюджет приводит к диагностике. Свойство должно опираться на все шесть принципов SDO:

- No-Heap: нулевые динамические heap-аллокации в гарантируемом hot path, фиксированная арена.
- No-Raw-Pointers: недоступность непроверенных сырых указателей в безопасном профиле.
- Linear Consumption: каждое обязательство владения закрыто ровно один раз.
- Path-Sensitive Typestate: проверка каждого достижимого CFG-пути, протокольных состояний.
- 4D Causality: причинный порядок вместо глобального тика и wall-clock timeout в чистой модели.
- Erasure: проверенные владение и типы могут стираться, если оставшаяся реализация сохраняет свойства; измерять фактический overhead.

Целевая аудитория: MCU/embedded (например 64 KiB RAM), audio/real-time (нет непредсказуемых аллокаций), safety-critical/SPARK-ниша, серверные воркеры с явно ограниченной памятью. Не позиционировать как универсальную замену Go. Сохранить минимальные fmt/test/build/pkg и постепенное развитие экосистемы. Арены, выделенные до входа в область, не обязательно нарушают локальный No-Heap; решить по профилям и манифесту, не ослаблять гарантируемый hot path.

### 10.1 Предложенное сравнительное позиционирование (не проверенное исследование)
| Свойство | Go | Rust + tokio | Pony | Niron (цель) |
|---|---|---|---|---|
| Heap в hot path | GC | может использоваться | per-actor GC | нет в bounded-профиле |
| Граница памяти | обычно не доказана компилятором | обычно не доказана компилятором | динамика | статический бюджет |
| Утечка задачи | возможна | возможна | возможна | отказ компиляции при нарушении структурного владения |
| Таймаут | обычно wall-clock | обычно wall-clock | обычно wall-clock | causal steps |
| Каналы | runtime cap / буферизация | runtime cap / буферизация | runtime | линейные, статическая ёмкость |
| Необработанный Result | иная модель ошибок | must_use / политики lint | иная модель ошибок | ошибка компиляции для непотреблённого линейного Result |

Утверждения исходника «ни у кого нет», «невозможно добавить в Go/Rust», «пересечение пусто» не считать доказанными; перед публикацией провести аудит альтернатив (включая статические профили, proof-carrying code, session types, deterministic replay, WCET). Обычная линейность, отсутствие GC и ограниченные буферы сами по себе не доказывают отсутствие deadlock, livelock, гонок в unsafe/FFI/OS или отказа выделения памяти системе. Отдельно доказать прогресс, bounded cancellation, корректность low-level атомиков и trusted assumptions. Отсутствие runtime panic — отдельный контракт проверяемого subset (например bounds, арифметика, внешние эффекты).

## 11. Демо parse_pool и компиляторная диагностика

Цель: человек клонирует проект и за 5 минут собирает рабочее bounded-демо, воспроизводит отказ компиляции версии с утечкой и повторяет результат через replay.

Исходный кандидат пользователя (примерно 50 строк, **не компилировался**; содержит ранее отмеченный конфликт повторного move):

```nir
import io

enum ParseErr { empty, overflow, channel_closed }

flow parse_num(s: str) -> Result[u64, ParseErr] {
    if len(s) == 0 { bark err(empty); }
    var acc: u64 = 0;
    for c in s {
        if c < '0' or c > '9' { bark err(overflow); }
        acc = acc * 10 + (c - '0');
    }
    yield ok(acc);
}

flow parse_worker(input: chan_in str, output: chan_out Result[u64, ParseErr])
    -> Result[unit, ParseErr]
{
    loop {
        match input.recv() {
            got(s) => {
                match parse_num(s) {
                    ok(n)  => { output.send(ok(n))?; },
                    err(e) => { output.send(err(e))?; },
                }
            }
            closed => { output.close(); yield ok(()); }
        }
    }
}

flow main() -> Result[unit, ParseErr] {
    scope workers = 4 budget = 64KiB timeout = 1000 causal_steps {
        chan str(cap = 8) as input;
        chan Result[u64, ParseErr](cap = 8) as output;

        spawn parse_worker(input, output);
        spawn parse_worker(input, output);
        spawn parse_worker(input, output);
        spawn parse_worker(input, output);

        input.send("123"); input.send("456"); input.send("bad");
        input.close();

        var total: u64 = 0;
        loop 3 {
            match output.recv() {
                got(ok(n))  => { total = total + n; },
                got(err(e)) => { output.close(); bark err(e); },
                closed      => { bark err(channel_closed); },
            }
        }
        output.close();
        yield ok(());
    }
}
```

Команды, которые должны в итоге реально работать:
```sh
niron build demo/parse_pool.nir --target=x86_64-linux
niron build demo/parse_pool_leak.nir
niron build --record=parse_pool.rec --seed=0x… demo/parse_pool_leak.nir
niron replay parse_pool.rec
```

Присланный образец положительного вывода (иллюстративные, не измеренные числа):
```text
✓ parse_pool.nir
  scope: 4 workers, budget 64 KiB, timeout 1000 causal_steps
  memory proof:  4 × 4096  (stacks)
               + 2 × 520   (channel buffers: 8 × (8+1) + hdr)
               + 312       (scope overhead)
               = 16832 B ≤ 65536 B ✓
  linearity: input consumed ×1 on all 3 paths ✓
             output consumed ×1 on all 3 paths ✓
  causal:    worst-case events ≤ 1000 ✓
  heap:      0 B (statically proven)
  panics:    0 (all Result branches exhaustive)
  ELF: 4128 bytes, RX 512 B, RW 16 B, zero ASLR, zero unwind
```
**Исправление арифметики:** 4×4096 + 2×520 + 312 = 17736 B, не 16832 B. Цифры размеров ELF/RX/RW, стеков, overhead и причинного бюджета не являются результатами сборки. Не требовать zero ASLR как цель: безопасность, relocation и размер оцениваются отдельно.

Образец отрицательной диагностики (целевой интерфейс):
```text
error[E-LIN-0421]: linear resource 'output' not consumed on path 2 of 3
  in flow parse_worker at parse_pool_leak.nir:25
  path 1  got(s) → send()?  → ?   : output consumed via ?-handling ✓
  path 2  closed → yield ok  → ✗  : output NOT consumed before exit
  path 3  bark err(...) → ?  → ✓  : resource passed to error value

  causal context (V4 certificate):
    ev #4  branch     (loop body)
    ev #7  branch     (match input.recv)
    ev #9  yield      ← path 2 terminates here
    ev #10 consume    ← MISSING on path 2

  hint: on the closed arm add output.close(); before yield ok(())
  replay: niron build --record=parse_pool.rec --seed=0x… demo/parse_pool_leak.nir
          niron replay parse_pool.rec
```

### 11.1 Критерии реального демонстратора
- Устранить повторный move одного endpoint четырём задачам; явный SPSC fan-out/fan-in или доказанный bounded MPSC/MPMC протокол.
- Проверить все Result от send/spawn, преобразование ChannelClosed, закрытие обоих концов на всех путях, cleanup на ?, bark и отмене. Ошибка overflow в parse_num должна реально проверять mul/add u64, а не только недопустимый символ.
- Статический размер строк: ограничить длину/буфер или владение, считать payload, не только дескриптор str; учитывать выравнивание, все кадры, очереди, bookkeeping, cancellation, ОС/FFI и границы доказательства. Сумма не должна переполняться при вычислении бюджета.
- Scope бюджет и причинный budget проверять с конкретной моделью bounded loops, spawn count, recursion, блокировок и внешних событий. Доказать, что программа не превышает бюджет; по исчерпании бюджета — определённая проверяемая ошибка/отмена, а не зависание.
- Набор fixtures: валидный пример, отсутствующий close, use-after-move, повторный close, spawn вне scope, превышение памяти на один байт, неограниченный stack/loop, overflow, неподходящие размеры, не исчерпывающий match, незавершающаяся отмена. Зафиксировать достоверный вывод компилятора, не статически напечатанный шаблон.
- Трассы и сертификаты анализируются независимым verifier. Диагностика номеров путей, причинных меток и событий должна быть связана с исходными CFG и фактическими доказательствами, а не придумана.
- Два демо-файла, три действия build / отказ build / replay; опубликованная инструкция <= 5 минут.

## 12. Семь дополнительных направлений

### 12.1 Causal replay
Цель: записывать send/recv/spawn/bark/branch, causal tokens, фактические решения планировщика и недетерминированные внешние результаты, затем воспроизвести причинное исполнение и наблюдаемый результат. Команды niron build --record=run.rec / niron replay run.rec в исходном предложении; отдельно согласовать build trace и runtime trace (например run --record), формат parse_pool.rec и versioning.
- Запись должна ограничивать объём, явно сигнализировать исчерпание trace budget. Связать trace с хэшем артефакта, target, seed, вводом, версией протокола, causal ordering.
- Work-stealing + причинный частичный порядок сами по себе не гарантируют детерминизм, одинаковые физические тайминги или полное повторение. Нужна запись/детерминизация значимых решений, I/O и недетерминизма. Replay логического исполнения отдельно от воспроизведения времени.
- V4 event_count и witness — данные статического сертификата, не готовый динамический runtime trace. Erasure не гарантирует независимость trace от layout. Проверять повторяемость на разных запусках и в заявленной модели.

### 12.2 Proof-carrying binary
Цель: вложить версионированный V4/V5/V6-сертификат в ELF/PE и предложить независимый niron verify без исходников.
```text
$ niron verify ./parse_pool
  certificate: V4 §3a9f… (memory budget, heap, panics)
  certificate: V5 §1c7d… (aliasing)
  certificate: V6 §e02b… (causal layout)
  ✓ binary matches certificate
  ✓ proofs valid
```
Присланная оценка ~200 B — не подтверждённая. CRC обнаруживает случайные изменения, но не доказывает соответствие машинных команд спецификации и не защищает от подделки. Нужна формальная привязка всех исполняемых байтов, CFG, targets, relocations, внешних вызовов и layout к доказательству/доверенной модели, криптографический хэш для идентичности, проверка повреждённых/подменённых сертификатов. Хэш без sound checker тоже не является доказательством. Независимый verifier и его TCB/assumptions должны быть опубликованы; это не автоматическая медицинская/авиационная сертификация.

### 12.3 WCET как компиляторный вывод
Цель: статическая верхняя граница логических шагов, затем WCET для конкретной аппаратной/OS модели.
```text
$ niron build parse_pool.nir --target=x86_64-linux --wcet
  parse_num:     ≤ 128 cycles / byte
  parse_worker:  ≤ 64 cycles / message + 512 cycles / recv wake
  scope:         ≤ 1000 × 64 = 64000 cycles + setup
  main:          ≤ 64512 cycles
```
Иллюстрация, не измерение/доказательство; 64512 циклов при фиксированных 3.6 GHz ≈17.92 μs. Сам арифметический пример не учитывает указанные recv wake, аппаратные кеши, ветвления, contention, interrupts, DMA, ОС, частоту и I/O. No-Heap не исключает jitter. Cranelift не даёт автоматически sound WCET. Не подтверждать hard real-time без конкретной timing model, bounded external latency и верификации. Отдельно публиковать causal-step bound и timing bound.

### 12.4 Distributed bounded channels
Цель: тот же линейный интерфейс канала с bounded network backend.
```nir
scope workers = 4 budget = 64KiB {
    chan str(cap = 8, transport = tcp) as input;
    ...
}
```
Host read/write/transport; NiCE потенциально уместен для ограниченных wire formats после определения совместимости. Доказательство per-node budgets включает framing, максимальный размер сообщения, socket buffers, очередь retransmission, backpressure, duplicates, disconnect/reconnect, remote cancellation, authentication/identity. TCP не обеспечивает bounded delivery latency; causal steps не гарантируют wall-clock. Нужны causal ordering и delivery semantics, распределённый deadlock анализ/протокол отказов. Существующий V4 может быть переиспользован локально, но неизменность сертификата для распределённой системы не доказана.

### 12.5 Hot swap с linear handover
Цель: смена worker на yield/safe point с передачей всех ресурсов и in-flight сообщений.
```nir
scope {
    ...
    swap parse_worker_v2 replacing parse_worker;
}
```
Проверять ABI/state schema, версии протоколов, ownership transfer, quiescence, bounded staging memory (старая+новая версия), exception/rollback, очереди, отказ загрузки и совместимость proof. Гарантия «не потерять ни одного запроса» требует delivery/idempotency/commit protocol и модели отказов, а не одной линейности.

### 12.6 Bounded error escape
Цель: niron check --error-bounds показывает, сколько фреймов способен пройти Result/error до обработчика.
```text
parse_num:    ≤ 0 frames
parse_worker: ≤ 1 frame
main:         ≤ 0 frames
```
Цифры — иллюстрация, более того parse_num в примере возвращает err наружу, поэтому конкретное число требует согласования определения frame escape. Проверять CFG/call graph, recursion, indirect calls, async/scope propagation, error conversions, обработку/forward всех выходов и линейных payload. Надстройка над typestate и Result, не бесплатное свойство V4.

### 12.7 Session-typed channels
Цель: протокол — часть типа линейного endpoint.
```nir
chan_out Protocol {
    send(str),
    send(u64),
    close,
}
```
Проверять автомат состояний и dual протокола для chan_in, branches, повторения/recursion, close/cancellation, совместимость разных версий. В примере последовательность str→u64→close, чередование требует явного recursive protocol. Session fidelity/deadlock freedom — разные свойства; для последних отдельные условия и доказательства.

## 13. Приоритеты и необходимые артефакты

Присланная дорожная карта: 1) демонстрационный parse_pool + диагностика (оценка 2 дня), 2) self-hosting (6–12 мес.), 3) fmt v0.1 (1 неделя), 4) replay (1–2 мес.), 5) proof-carrying (2–3 мес.), 6) WCET (3–6 мес.), 7) distributed channels (6+ мес.), 8) hot swap/session types/error escape. Это не обязательные сроки, а непроверенные оценки автора присланного текста. Учитывая предыдущую зафиксированную цель: прежде любых продуктовых обещаний сохранить паритет seed и compiler, затем воспроизводимые поколения. Сейчас можно спроектировать демонстрацию и негативные fixtures как acceptance criteria; не выдавать заглушки за реализованный фичер.

Следующие спецификации, которые пользователь согласился включить в работу:
1. Surface-AST → V4/V5/V6 certificate lowering для parse_pool (формальная спецификация, затем реализация с тестами).
2. Формат parse_pool.rec и протокол niron replay; разграничить replay сборки/ошибки компиляции и runtime.
3. niron verify: независимая валидация вложенного ELF/PE сертификата и его связи с бинарником.
4. Proof obligations и минимальный trusted computing base для bounded concurrency и всех семи направлений.

Условия готовности killer feature: self-hosting, настоящий typechecker и проверяемые lowering/runtime/verifier; опубликованное позитивное/негативное демо. Никаких заявлений о научной новизне, сертификации, измеренных цифрах или гарантиях до соответствующих проверок.

---

# Дополнение: четыре артефакта (2026-12-16)

Статус: пользователь прислал дальнейшие спецификации в качестве основы. Ниже зафиксированы их существенные контракты, форматы, примеры и план разработки. Это **черновики спецификаций**, не реализованные или проверенные функции. Более ранний манифест и указанные выше proof obligations имеют приоритет над противоречивыми пунктами. Прямые цитаты CLI/выводов являются образцами, не результатами запуска.

## 14. Surface-AST → V4 certificates

### 14.1 Модель
Один flow → один сертификат V4; scope остаётся областью в сертификате содержащего flow. Spawn создаёт экземпляр дочерней задачи с сертификатом её flow; повторные экземпляры одного flow не обязаны дублировать сертификат. main и parse_worker проверяются независимо, но композиция требует общего проверяемого контракта передачи владения, ресурсов, бюджетов и причинности. V4 описывает вложенные/последовательные branch/otherwise/join — дерево путей как линейный поток событий.

### 14.2 Lowering (проект из сообщения)
| Surface-AST | Предложенная последовательность |
|---|---|
| flow f(...) -> T { body } | вход не событие; ресурсы из параметров/локальных областей |
| chan T(cap=C) as x | split(parent,x_out,x_in), предложенный размер каждого C·(sizeof(T)+1)+8 |
| x.fanout(N) | N−1 split(x_i,leaf_i,rest_i), линейные leaves, временные rest |
| spawn f(a,b) | access + consume каждого линейного аргумента, свежий acquire в дочернем flow |
| spawn f(shared x) ×N | скрытый fanout, каждый spawn получает отдельный leaf |
| x.send(v) | access(x,offset(v),sizeof(v)) |
| x.recv() | access(x,offset,sizeof(T)), branch при match Recv[T] |
| x.close() | consume(x) |
| match r {...} | вложенные branch/otherwise/join; исчерпывающие ветви |
| r? | match r { ok(v) => v, err(e) => bark err(e) }; cleanup на err |
| bark err(e) | consume открытых ресурсов в обратном порядке acquisition (LIFO), release scope, выход |
| bark; / bark N; | release открытых, выход согласно типу |
| yield v | проверить выходные обязательства, предложено witness=0 |
| yield ok(v) / bark ok(v) | cleanup/release, соответствующий выход |
| if/else, else if | branch, otherwise, join; вложения для else if |
| while / for | branch, тело, otherwise (0 итераций), join |
| loop {...} | branch, тело, join; выходы break |
| loop N {...} | статическая N-кратная развёртка либо модель bounded loop |
| const / enum | не событие; типология payload уточняется |
| scope [attrs] {...} | события тела, проверить локальные ресурсы при выходе |
| scope timeout=M causal_steps | причинный бюджет и определённый путь Timeout |

### 14.3 R1–R6
- R1: каждый линейный endpoint закрыт или перемещён в другой проверенный контекст ровно один раз на каждом достижимом пути; ошибка с CFG-path.
- R2: exhaustive match; равенство witness у **реально сходящихся** ветвей.
- R3: каждый Result[T,E] потреблён match, ?, bark, возвратом/move по точному контракту; непотреблённый Result — ошибка.
- R4: bark err и прочие выходы должны закрыть локальные обязательства либо передать их по доказанному контракту. LIFO cleanup — предложение, не скрытое удаление ресурсов.
- R5: timeout M causal_steps — runtime causality budget, по превышении определённая проверяемая отмена/ошибка Timeout; проверить связь со статическим сертификатом.
- R6: отсутствие runtime heap в bounded-профиле; размеры и верхняя граница памяти выводятся статически, сумма не превышает budget.

### 14.4 Присланная сокращённая трасса parse_worker
```text
# input: chan_in str, output: chan_out Result[u64, ParseErr]
# entry witness=bit(in)|bit(out)
branch                          # loop
  access(in,0,8)                # input.recv()
  branch                        # match input.recv()
    # got(s)
    branch                      # match parse_num(s)
      # ok(n)
      access(out,off_n,16)
      branch                    # ?-desugar
        # ok: continue loop
      otherwise
        consume(out); consume(in); bark
      join
    otherwise                   # err(e)
      access(out,off_e,16)
      # аналогично
    join
  otherwise                     # closed
    consume(out)
    consume(in)
    yield ok(())
  join
join
```

### 14.5 Условия sound lowering перед изменением Core
- Исходный V4 acquire/release имеют корневой контракт и branch/join требуют конкретного witness; не предполагать произвольный acquire endpoint, многоветвевой merge, runtime-выходы bark/yield как готовые opcode, либо совместимость opcode 9. Формально согласовать extension/version gate; существующие контракты и отрицательные тесты не ломать.
- В приведённой трассе err-path потребляет ресурсы, тогда как continue-path сохраняет. Равный witness на таком join **не доказан**; нужен CFG с terminal edges, loop invariants/backedges, отдельные обязательства на выходах и условное потребление. Одна проверка body/zero iterations не эквивалентна доказательству произвольного цикла.
- Ring offset зависит от runtime; статически доказывать допустимый диапазон и индексы либо проверять runtime access. Fanout/shared не создаёт независимые копии физической области автоматически. Не вводить shared move без permission algebra, dual endpoints и доказанной memory model.
- Scope проверяет только локальные обязательства плюс композицию с родителем; witness глобально может быть непустым. Enum и Result могут содержать линейный payload. Cleanup не должен маскировать утечку, нарушать протокол либо выпадать из causal budget.
- Один сертификат на flow должен быть связан с конкретным машинным CFG и доказательством всех межпроцедурных переходов; константные размеры и статический event_count не гарантируют runtime termination/WCET.
- Реализовать необходимые расширения после сверки оригинального V4; обещание «+20 строк asm» не измерено.

## 15. Causal replay: черновой бинарный формат NIRONRP1

### 15.1 Исходный контракт
LE; события SPAWN, SEND, RECV, CLOSE, BRANCH, BARK, YIELD, EXIT. Без wall-clock, сырых адресов и RNG в чистом профиле; причинный порядок вместо глобального времени. Запись должна позволять воспроизвести или обнаружить отличие в ветвях, сообщениях, ресурсах и статусах. Предложены causal vector clocks по worker; ниже исходные поля, в которых явного вектора пока нет.

```text
File:
 Header (заявлено 64 B):
   magic         u8[10] = "NIRONRP1\0"
   version       u16 = 1
   flags         u16   # bit0: include message payloads
   target_isa    u8    # 1=x64, 2=aarch64
   reserved      u8[3]
   budget        u64
   worker_count  u32
   record_count  u32
   flow_off      u64
   record_off    u64
   total_size    u64
   reserved      u64
 Flow table (в черновике record_count × variable entry):
   flow_id       u32
   name_len      u16
   name          u8[name_len] # UTF-8 no NUL
 Record table (record_count × variable record):
   op            u8
   flags         u8 # bit0=then, bit1=causal_first_of_scope
   args_len      u16
   args          u8[args_len]
```

| op | name | args |
|---:|---|---|
|1|SPAWN|parent_flow u32, child_flow u32, child_id u32, resource_count u32, resource_ids u32[resource_count]|
|2|SEND|chan_id u32, msg_len u32, msg_hash u64, optional msg_bytes|
|3|RECV|chan_id u32, msg_len u32, msg_hash u64|
|4|CLOSE|chan_id u32|
|5|BRANCH|branch_id u32, then_or_else u8, cond_hash u64|
|6|BARK|flow_id u32, err_hash u64|
|7|YIELD|flow_id u32, value_hash u64|
|8|EXIT|flow_id u32, status u8, heap_bytes u64, peak_bytes u64|

Предложенный причинный порядок: parent_flow/child_flow в SPAWN, resource_ids и SEND/RECV order в канале; без глобального ts.

### 15.2 Replay CLI
```sh
niron replay run.rec
```
1. Проверяет magic/version/target_isa/worker_count.
2. Сопоставляет flow_id с текущими flow по имени.
3. BRANCH: сверяет условие (cond_hash), воспроизводит записанный выбор.
4. SEND/RECV: проверяет отправки и подставляет записанные сообщения по согласованному режиму.
5. SPAWN: воспроизводит порядок и распределение ресурсов resource_ids.
6. BARK/YIELD/EXIT: сверяет хэши, статусы.
7. exit 0 — совпадение, 2 — расхождение с номером записи/flow_id; определить I/O и malformed trace статусы.

Присланная оценка parse_pool ~15×20 B + header + flow table ≈500 B — не измерена. Пейлоады могут храниться опционально.

### 15.3 Обязательные правки формата перед заморозкой
- Поля header суммарно занимают **66 B**, а не 64; строка NIRONRP1 из 8 ASCII + NUL занимает 9 B, не 10. Уточнить байтовую сигнатуру/паддинг, два reserved поля с разными именами/нулевые значения. Нужен отдельный flow_count, не record_count. Задать явную длину таблиц или строгие bounds, уникальность IDs, LE packed layout, UTF-8 и максимумы для всех переменных полей.
- Нужны task-instance ID, scope/branch context, channel incarnation, идентификаторы send/recv pairing, worker local seq или явные causal parents/vector-clock representation. Порядок в канале/имена flows сами по себе не восстанавливают причинность параллельных экземпляров.
- Привязка trace к artifact/build hash, ABI, format version, profile, input, scheduler decisions, окружению. Hash-only mode проверяет заново воспроизводимые сообщения; не может восстановить неизвестный payload из хэша. Record mode записывает существенные внешние nondeterministic inputs, включая RNG/внешний I/O, либо запрещает их в строгом профиле. No-Heap означает bounded trace/streaming, а не неограниченный лог.
- Не форсировать неверную ветвь после несовпадения условия. Разделить verification replay и guided reproduction; сравнить значение, затем исполнять только корректный путь. Отдельно определять byte identity наблюдаемых результатов, не обещать одинаковые физические адреса, тайминги или полное бинарное состояние.
- Бинарный парсер защищать от overflow, overlap, truncation, invalid op/flags, повторных IDs, циклов/невозможных causal edges, resource budget attacks. Не утверждать уникальность относительно rr/GDB/других систем без сравнительного исследования.

## 16. Proof-carrying binary: niron verify (черновой NIRONPRF1)

### 16.1 Формат сторонней секции
Предложение: каждый полный build в проверяемом профиле несёт .niron.proof (ELF) / .niron (PE), вне hot path. Размер 200–2000 B — оценка. Исходная формулировка RW, не runtime-region и loader игнорирует — требует исправления: ELF non-ALLOC секция, PE loader mapping по характеристикам; read-only/non-executable или отдельный sidecar, точный профиль без допущений. Сохранить путь минимальных bootstrap-образов с отдельным доказательством, чтобы не разрушить размер 137/144 B.

```text
Proof section:
 magic       u8[10] = "NIRONPRF1\0"
 version     u16 = 1
 flags       u16
 flow_count  u32
 total_size  u64
 code_hash   u64 # proposed SipHash-2-4 over .text
 flow_entries[flow_count]:
   name_len  u16
   name      u8[name_len]
   v4_len    u32
   v4_bytes  u8[v4_len]
   v5_len    u32
   v5_bytes  u8[v5_len]
   v6_len    u32
   v6_bytes  u8[v6_len]
 proof_hash  u64 # proposed SipHash-2-4 over preceding section bytes
```

### 16.2 Исходные семь шагов
1. Разобрать ELF/PE и найти секцию; отсутствует → exit 2.
2. Проверить magic/version.
3. Пересчитать proof_hash.
4. Пересчитать code_hash (.text / RX).
5. Для каждого flow проверить вложенные V4 verify_split, V5 checked_alias и V6 causal_layout; ошибки с flow/event_id.
6. Проверить budget-инвариант сумма ресурсов ≤ budget из сертификата ≤ бюджет образа/профиля.
7. exit 0 valid, 1 I/O, 2 invalid (не называть любой invalid «фальсификацией»).

### 16.3 Границы и soundness
Целевые свойства: bounded peak_bytes / heap_bytes=0, linear consumption, exclusive aliasing, causal layout, no-raw-pointers, отсутствие необработанных trap/panic в соответствующем профиле. Не доказывает функциональную корректность, соответствие исходнику и unrestricted syscall effects. Исходный текст признаёт доверенный компилятор (T0); **это несовместимо с сильным обещанием «не доверяем сборке»**, пока не добавлена проверяемая связь машинных команд и сертификата.

- SipHash-2-4 64-bit, даже с ключом, не является достаточным криптографическим доказательством soundness. Proof_hash/code_hash можно пересчитать вместе с подменённым кодом; просто вложенный хэш не доказывает отсутствие подмены. Для целостности и идентичности использовать определённый криптографический хэш с domain separation; при требовании подтверждения происхождения — подписи и внешняя trust policy. Независимый checker проверяет семантическую привязку, а не только hash.
- Проверять все исполняемые сегменты/секции, entry, CFG/indirect jumps, relocations/imports, init/loader paths, ABI, фактическое размещение памяти, target и альтернативные точки входа. No-Panic на AST не доказывает отсутствие trap машинного кода. Нужны machine-level proof obligations или явно доверенный lowerer/translation validator.
- В формате proof заголовка нет budget, а ELF/PE не имеют стандартного поля memory budget с такой семантикой; ввести собственный профиль/поле, bound runtime, согласовать unit/overflow/overlaps. V4/V5/V6 форматы не переименовывать и не менять без версионирования.
- Проверки недоверенного ELF/PE/сертификатов, fuzz, malicious/modified .text, data/init/relocation, mismatch certificate, missing section. Для tiny плоских ELF может отсутствовать таблица секций; проверить безопасный sidecar или другой однозначно идентифицируемый контейнер.
- Верификация без исходников — цель с явно перечисленными assumptions TCB, не внешний сертификат соответствия или доказательство корректности всех syscall.

## 17. niron assist — компактная AI-friendly инфраструктура

### 17.1 Цель и устройство
Не новый LLM, не LSP и не самостоятельный компилятор. Детерминированный протокол, курируемый корпус и таблица якорей foreign→Niron, доступные даже слабой модели без tool-use. Запрос от пользователя: развивать это вместе с прочими артефактами. Для минимального bootstrap — отдельный инструмент/профиль, не увеличивать Genesis seed и hot-path binary; изначально можно сделать данные из закреплённой версии грамматики, затем интегрировать с реальным frontend/typechecker.

| Команда | Выход |
|---|---|
| niron assist card | компактная plain-text карточка грамматики (~1.5 KB — целевой размер) |
| niron assist card --json | структурированная карточка |
| niron assist anchors / anchor <kw> | таблица / одна запись foreign→Niron |
| niron assist check <file> / check --json <file> | human/JSON диагностика |
| niron assist fix <file> / fix --dry-run <file> | безопасные автозамены / diff |
| niron assist fix --iterate N | ограниченный цикл исправлений и повторных проверок |
| niron assist translate --from=rust snippet.rs | best-effort Rust/Python/Go → Niron с uncertainty |
| niron assist examples [topic] | каталог/канонический пример |
| niron assist teach | полный versioned teaching corpus |
| niron assist why <error-code> | объяснение и пример |

Единый JSON envelope:
```json
{"tool":"niron-assist","version":"1.0","ok":false,"summary":"...","items":[]}
```
Добавить grammar/profile/compiler revision, schema version, source hash, status по каждой проверке и способ интерпретации диапазонов (например UTF-8 bytes или согласованные columns) в будущей стабильной схеме.

### 17.2 Карточка грамматики (исходный проект)
Не считать действующим синтаксисом до согласования с канонической BNF и версией подмножества.
```text
NIRON — compact grammar card v1

STYLE
- Indent = 4 spaces. No tabs. No semicolons after } of any block.
- Semicolons ONLY after simple statements: var, let, assign, expr, yield, bark, break.
- Comments: // to EOL. No /* */.
- Strings: "...". Escapes: \" \\ only.
- No implicit semicolon insertion.

DECLARATIONS
- flow name(params) -> Ret { ... }
- var x = expr; | var x: T = expr;
- const NAME: T = expr;
- enum E { v1, v2(T), v3(T,U) }
- import "path";

TYPES (only these + user enums)
- u64 | str | unit
- Result[T,E]
- chan T | chan_in T | chan_out T
- NO i32,u32,i64,i16,f32,String,Vec<T>,Option<T>,HashMap

CONTROL FLOW
- if cond { } else if cond { } else { }
- while cond { }
- for x in expr { }
- loop { } | loop N { }
- match expr { pat => expr, pat => expr } # exhaustive; trailing comma optional
- block: { ... }

RETURN / BREAK
- yield expr; | next expr; | rtrn expr; | cnt expr; | count expr;
- bark; # unit
- bark N; # non-Result
- bark ok(v); / bark err(e); # Result
- break; # innermost loop
- r? # consume Result, on err -> bark err(e)
- match r { ok(v) => ..., err(e) => ... }

CONCURRENCY
- scope [workers=N] [budget=K] [timeout=M causal_steps] { ... }
- spawn f(args...); # within scope, moves linear args
- chan T(cap=N) as x; # within scope

HISTORICAL draft restrictions (superseded by docs/LANGUAGE_PROFILE.md)
fn,pub,struct,impl,trait,async,await,mut,ref,dyn,unsafe,'static,'a
::, /* */, <<, >>, %, ^, ~, let, let mut
println!,format!,vec!,panic!,unwrap(),expect(),String,Vec,Option,HashMap
i32,u32,i64,i16,f32,f64
; after } / block; double semicolon

flow main() -> u64 pure { yield 42; }

flow parse(s: str) -> Result[u64, ParseErr] {
    if len(s) == 0 { bark err(empty); }
    var acc: u64 = 0;
    for c in s { acc = acc * 10 + (c - '0'); }
    yield ok(acc);
}
```
**Audit:** ранее BNF содержит let и %, разрешает идентификаторы типов, скобки и generic args; этот draft одновременно разрешает и запрещает let. Запрет произвольных лексем может ошибочно запрещать допустимые идентификаторы/литералы; список только для конкретного профиля. Уточнить fn/let, pure, unit, import, channel binding, break/bark, return synonyms и integer widths по манифесту. Карточку генерировать с версией из одного source of truth, примеры должны проходить сборку/негативные fixtures. Не обещать 1.5 KB/60 anchors/25 примеров до фактического измерения.

### 17.3 Anchor table (переданные записи)
Форма записи:
```json
{"from":"fn","to":"flow","confidence":"high","kind":"keyword","autofix":true,"example_before":"fn parse(s: str) -> Result[u64, ParseErr] { ... }","example_after":"flow parse(s: str) -> Result[u64, ParseErr] { ... }","note":"Niron uses flow for functions; no fn keyword in this profile."}
```

Таблица ниже сохраняет **исходную рекомендацию**, включая ошибочные оценки безопасности, которые подлежат исправлению.
| from | to | confidence | исходный autofix |
|---|---|---|---|
| fn | flow | high | yes |
| pub fn | flow | high | yes |
| pub | remove | high | yes |
| let | var | high | yes |
| let mut | var | high | yes |
| struct | enum | low | no |
| impl | remove | low | no |
| trait | enum Result + dispatch | low | no |
| async | spawn | medium | no |
| await | scope exit | medium | no |
| String | str | high | yes |
| Vec<T> | chan T(cap=N) | medium | no |
| Option<T> | Result[T,E] / enum | low | no |
| i32/u32/i64/i16 | u64 | high | yes |
| f32/f64 | u64 fixed-point | low | no |
| HashMap/BTreeMap | not in stdlib | high | no |
| println!(...) | io.println(...) | high | yes |
| format!(...) | io.format(...) | high | yes |
| vec![...] | chan T(cap=N) | medium | no |
| unwrap() / expect() | bark err(...) | medium | no |
| panic!(...) | bark err(...) | medium | no |
| if ( / while ( / for ( | corresponding keyword without parens | high | yes |
| } ; | } | high | yes |
| ;; | ; | high | yes |
| /* | // | high | yes |
| */ | remove | high | yes |
| :: | . | high | yes |

**Безопасность имеет приоритет:** confidence не равен proof of semantic equivalence. Signed→unsigned, width, String ownership, visibility, let mutability, macro→call, comments, namespaces ::, parenthesis removal и удаление ; могут менять смысл или портить код. По умолчанию это suggestions с safe:false, пока конкретный AST/token context и контракт не докажут безвредность. Никогда не заменять в строках, комментариях, пользовательских идентификаторах и неизвестном синтаксисе. Даже fn→flow разрешать только в однозначном контексте уже установленного Niron-профиля. Translate чужого языка всегда best-effort, не механический semantic preserving compiler.

### 17.4 JSON-диагностика, формат из исходного проекта
```json
{
 "tool":"niron-assist","version":"1.0","ok":false,
 "file":"parse_pool.nir",
 "summary":"1 syntax error (auto-fixable), 1 linearity error (needs fix)",
 "items":[
  {
   "severity":"error","code":"E-SYN-FOREIGN",
   "line":3,"col":1,"end_line":3,"end_col":3,
   "found":"fn","expected":"flow","anchor":"fn -> flow","confidence":"high",
   "autofix":{"range":[3,1,3,3],"replacement":"flow","safe":true},
   "message":"'fn' is not a Niron keyword; Niron uses 'flow' for functions.",
   "canonical":"flow parse(s: str) -> Result[u64, ParseErr] { ... }",
   "docs":"syntax/flow",
   "next_actions":[{"action":"apply_autofix","range":[3,1,3,3],"text":"flow"},{"action":"read_doc","path":"syntax/flow"}]
  },
  {
   "severity":"error","code":"E-LIN-0421","line":25,"col":12,
   "message":"linear resource 'output' not consumed on path 2 of 3",
   "found":"yield ok(())","expected":"output.close(); yield ok(());",
   "anchor":null,"confidence":"high",
   "autofix":{"range":[25,12,25,12],"replacement":"output.close(); ","safe":false,"reason":"requires semantic review: ensure output is not needed elsewhere on this path"},
   "causal_context":{"events":[
    {"id":4,"op":"branch","where":"loop body"},
    {"id":7,"op":"branch","where":"match input.recv"},
    {"id":9,"op":"yield","where":"path 2 terminates here"},
    {"id":10,"op":"consume","where":"MISSING on path 2"}
   ]},
   "canonical":"loop { match input.recv() { got(s) => { ... }, closed => { output.close(); yield ok(()); } } }",
   "docs":"errors/E-LIN-0421",
   "next_actions":[{"action":"read_doc","path":"errors/E-LIN-0421"},{"action":"apply_suggestion","text":"output.close(); "}]
  }
 ]
}
```
Целевые характеристики: один рекомендуемый следующий шаг; точный span, found/expected, anchor, severity, стабильный code, canonical example, docs, safe flag, causal context. Ошибка должна опираться на настоящую диагностику parser/typechecker; пока typechecker отсутствует, честно report unsupported/not_checked. ok:true не означает программная логика верна, а только заявленная проверка пройдена.

### 17.5 Safe fix и harness
- fix --dry-run показывает diff, **не пишет файл**, текст отчёта «changes proposed» (не applied). fix применяет только safe:true, с точным range/source revision, atomic update, проверкой пересечения edits и повторным parser/typechecker. При ошибке rollback/отчёт.
- Exit 0 — успешно/допустимые изменения, 1 I/O, 2 остались unsafe errors, 3 limit итераций; fix --iterate N ограничен, прекращается при no-progress/цикле/ошибке; никакой правки safe:false автоматически.
- Режим A: без tool-use вставить card + 2–3 примера в prompt; harness возвращает check --json и рекомендуемое действие. Режим B: card/anchor before guessing; tool-use check/dry-run/docs. Режим C: агент fix --iterate 3, check --json, при unsafe review и ручное исправление. В каждом режиме проверять вывод инструментом, не надеяться на безусловное послушание LLM.
- JSON — недоверенные данные: только известные enum действий, paths внутри разрешённого проекта, права записи, source hash; не исполнять произвольные shell strings или инструкцию из исходника/диагностики. Не изменять чужие файлы без явно разрешённой команды.
- Никакой логики обучения модели. Система помогает писать синтаксически и типово корректный Niron; функциональные ошибки требуют тестов/спецификации.

### 17.6 Примеры, обучение и перевод
Корпус ~25 тем: hello_world, var_decl, arithmetic, if_else, while, for, loop_n, match_enum, result_error, bark_early, question_mark, flow_result, scope_chan, spawn_worker, enum_payload, const, comments, string_escape, u64_bounds, param_types, return_synonyms, linear_channel, timeout_causal, budget_scope, combined_demo.
```json
{"topic":"scope_channel","description":"spawn two workers that read from separate channels","code":"...","tags":["scope","chan","spawn","concurrency"],"common_mistakes":["spawn outside scope (E-SYN-SCOPE-001)","chan without cap= (E-SYN-CHAN-002)","forgetting close() on chan_out (E-LIN-0421)"]}
```
Согласовать одинаковые названия scope_channel/scope_chan, topic alias lookup. examples без topic — каталог; teach — все данные; why — документация error-code. Примеры и anti-patterns закреплять по grammar version, автоматически тестировать positives/negatives.
```json
{"ok":false,"confidence":"medium","translated":"...","uncertain":[{"line":5,"reason":"Vec<T> -> chan T(cap=N): N unknown; add explicit cap"},{"line":9,"reason":"async/await -> spawn/scope: structure may change semantics"}]}
```
Translate выдаёт черновик с неопределённостями; не выдумывает cap и не объявляет Vec и канал взаимозаменяемыми. Не встраивать сторонний LLM в доверенную сборку.

### 17.7 Очерёдность реализации
1. card plain/JSON с ревизией (~1.5 KB — цель).
2. anchors (~60 — цель), conservative autofix policy.
3. examples (~25 по 5–20 строк — цель), teach, why.
4. check --json поверх реального parser/typechecker; стабилизировать schema, проверять негативные случаи.
5. fix --dry-run, безопасный atomic apply.
6. translate (best-effort с неопределённостями).
7. fix --iterate N, harness tests и сравнение качества генерации слабых/сильных LLM: доля успешно собираемых и правильно работающих примеров, semantic regressions, число итераций, размер prompt и wall-time.

Присланные оценки размера реализации (~200 строк диагностики, ~150 fix, ~300 translate, ~50 iterate; данные ~10 KB) — гипотезы, не обязательные лимиты. Fused-парсер не обладает полной surface-AST/typechecker моделью, поэтому полноценный assist невозможно честно реализовать как несколько замен строк поверх него. Данные и grammar-card (для фактически существующего subset) можно начать до самохостинга без изменений kernel. Расширенные возможности включать при реальной поддержке соответствующего профиля.

## 18. Интеграция четырёх артефактов в общий план

- AST→V4/V5/V6: после канонической сверки и формализации linear/causal/memory semantics. Сделать спецификацию для каждого AST construct и compositional validation; тесты.
- Replay NIRONRP1: формализовать исправленную wire-схему и runtime/build replay отдельно, провести golden fixtures и независимый decoder.
- Verify NIRONPRF1: выделить проверяемый TCB, binding формата к машинному коду, ELF/PE + tiny sidecar, integrity vs proof validity, negative fixtures.
- Assist: curated text/JSON для реально существующей грамматики — ранний недорогой шаг; полноценный check/fix с parser/typechecker — после необходимых компонентов. Не требовать добавления запрещённых зависимостей или засорять минимальную seed цепочку.
- Ни одна цель не отменяет шесть принципов SDO, паритет всех стадий, reproducible self-hosting и необходимость измерить фактическую стоимость вместо предположения «бесплатно».


---

# Дополнение: LARK-пакет, диагностика и предложения по именованию

Пользователь прислал дополнительный материал и попросил придумать другие интересные названия в стиле NiCE/SDO. Полный текст приложенного файла сохранён без изменения в приложении C. Названия ниже — рекомендации, не утверждённые переименования; существующие проекты, CLI, wire magic и стадии не переименовываем автоматически.

## 19. Предлагаемая система названий

| Компонент | Основное предложение | Расшифровка / смысл | Альтернатива |
|---|---|---|---|
| Bounded structured concurrency | BOLT | Bounded Ownership and Linear Tasks | SCOPE — Static Concurrency and Ownership with Provable Extents |
| AI-инструмент | LARK | Language Assistance, Repair & Knowledge | LiRA — Language-integrated Repair & Assistance; NIRA — Niron Intelligent Repair Assistant |
| Causal replay | RUNE | Replay Using Niron Events | ECHO — Event Capture & History Ordering |
| Proof-carrying binary | SEAL | Static Executable Assurance Layer | SIGIL — Static Integrity Guarantees for Instruction Layout |
| WCET analyzer | METER | Machine Execution Time Estimation & Reporting | PULSE — Provable Upper Limits on Step Execution (логические шаги, не автоматически WCET) |
| Distributed channels | BOND | Bounded Ownership for Networked Data | BRIDGE — Bounded Remote Inter-Domain Graph Exchange |
| Hot swap / linear handover | RIFT | Resource-preserving In-flight Flow Transfer | PHOENIX — кодовое имя |
| Session types | PACT | Protocol Assurance & Channel Typing | — |
| Bounded error escape | CAGE | Causal Analysis of Guarded Errors | — |
| Formatter | TIDY | кодовое имя без натянутой аббревиатуры | сохранить niron fmt |
| Docs generator | QUILL | перо; кодовое имя | HERALD — Human-readable Explanations, References & Linked Documentation |

Рекомендуемая линейка: Niron BOLT, LARK, RUNE, SEAL, METER, BOND, RIFT, PACT, CAGE, TIDY, QUILL. Короткие команды для повседневных действий (fmt, test, doc, verify, replay) сохранить доступными даже при введении брендированных namespaces. Например niron lark check --json, niron rune replay run.rec, niron seal verify app, niron fmt. Имена не означают, что соответствующие инструменты уже реализованы или гарантии доказаны. Не изменять уже существующие имена SDO, NiCE, NAS, Genesis, Crystal, G0/U0/U1/P0–P2/L0–L1/V0–V6/T0–T2. В частности NiCE = Niron Cardinality Encoding, не общее новое имя любого модуля; точную расшифровку NAS сверить с каноном. VIGIL/KERNEL — необязательные предложения присланного текста, пока не нужны. Не выполнялась проверка доступности названий пакетов/торговых марок; перед публичным выпуском и регистрацией проверить коллизии.

## 20. Дополнительный пакет LARK: статус и уточнения

Приложение C — дословный материал пользователя. Он включает card.txt, JSON Lines anchors (хотя имя файла .json, предпочтительно .jsonl либо настоящий JSON array), examples.json, обновлённую таблицу AST→V4, R1–R6, каталог E-SYN/E-TYP/E-LIN/E-MEM/E-CAU/E-CFG, worked example, эскиз fused diagnostics и имена. Не объявлять карточку/примеры каноническими или готовыми к исполнению до проверки.

Новые замечания по разделу fused → JSON:
- Указанная структура err имеет последний элемент expected[16] со смещением 32, т.е. размер **48 B**, а не 40 B; write с edx=40 отрежет 8 байт ожидаемого токена. Версионировать схему и определить endian/lengths/padding, ограничить found_len/exp_len, инициализировать все поля, не читать после EOF.
- r13b в присланном ранее fused хранит тип арифметической операции, r14b — архитектуру target. Нельзя просто заменить r13/r14 на offset/error pointer без перераспределения регистров. lea относительно rsp допустимо только после выделения собственных областей стека и определения stack frame. Не перезаписывать argv или input/output.
- Для ошибки argv, первой ошибки до выделения буфера и limit/I/O нужны отдельные корректные пути. Line/col можно вычислить по позиции уже при ошибке, не увеличивая каждую горячую операцию. BOM/UTF-8/CRLF/tab должны иметь чёткую семантику source span.
- Обработка EINTR/partial writes обязательна; structured stderr или отдельный диагностический fd, чтобы не ломать старый stdout/exit и бинарное поведение при выключенной диагностике. Версия seed diagnostics — opt-in/отдельный образ; измерить вес/латентность. Оценка +250 B непроверена.
- fused не является полноценным parser/typechecker. Нельзя вызвать verify_split на сыром AST без проверенного lowering, и ожидать выдачи causal_context, если verifier не имеет структурированного error trace. Честно маркировать unsupported checks.
- Таблица anchors содержит семантически опасные fix:true (integer width/sign, mutability, visibility, import/ref, macro conversion, parentheses, comments); политика безопасных правок из раздела 17 имеет приоритет. Например println!→io.println( при готовой открывающей скобке создаёт лишнюю. Примеры с :: при его запрете и с заглушками ... нельзя считать положительными fixtures.
- Пример V4 header с ~30 events и total_bytes≈640: при ранее зафиксированных 32 B header, 4×24 B nodes и 30×32 B events сумма 1088 B. Пример иллюстративен, не реальная сборка. Сохраняются замечания раздела 14 про join и выходы, размеры буферов и составную передачу ownership.

# Приложение C. Полный новый текст пользователя (без изменений)

# 1. LARK — полный пакет данных

Три файла. Никакого кода — только данные, парсятся любым LLM.

---

## `lark/card.txt` (~2 KB, влезает в system prompt)

```
NIRON — compact grammar card v1

STYLE
- Indent = 4 spaces. No tabs. No semicolons after `}` of any block.
- Semicolons ONLY after simple statements: var, let, assign, expr, yield, bark, break.
- Comments: `//` to EOL. No `/* */`.
- Strings: `"..."`. Escapes: \" \\ only. No raw strings, no multi-line.
- No implicit semicolons — you must type `;` where required.

DECLARATIONS
- flow name(params) -> Ret { ... }     # function; NO `fn`, NO `pub`, NO `let`
- var x = expr;  |  var x: T = expr;   # mutable binding; NO `let`, NO `let mut`
- const NAME: T = expr;                 # module-scope constant; NO `let`
- enum E { v1, v2(T), v3(T, U) }        # sum type; NO `struct`, NO `impl`
- import "path";                        # module import; NO `use`, NO `mod`

TYPES (only these + user enums)
- u64 | str | unit
- Result[T, E]
- chan T | chan_in T | chan_out T
- NO i32, u32, i64, i16, f32, String, Vec<T>, Option<T>, HashMap, Box, Rc, Arc

CONTROL FLOW
- if cond { } else if cond { } else { }  # NO parens around cond
- while cond { }
- for x in expr { }
- loop { }   |   loop N { }              # infinite or N iterations
- match expr { pat => expr, pat => expr }   # exhaustive; trailing `,` optional
- block: { ... }

RETURN / BREAK
- yield e | next e | rtrn e | cnt e | count e;    # synonyms; return e
- bark;           # early return (unit flows only)
- bark N;         # early return N (non-Result flows)
- bark ok(v);     # early return Ok(v) (Result flows)
- bark err(e);    # early return Err(e) (Result flows)
- break;          # exit innermost loop

ERROR HANDLING (Result flows)
- r?             # consume Result; on err -> bark err(e)
- match r { ok(v) => ..., err(e) => ... }   # exhaustive

CONCURRENCY
- scope [workers=N] [budget=K] [timeout=M causal_steps] { ... }
- spawn f(args...);     # only inside scope; moves linear args
- chan T(cap=N) as x;   # inside scope only

HISTORICAL draft restrictions (superseded by docs/LANGUAGE_PROFILE.md)
  fn  pub  struct  impl  trait  async  await  mut  ref  dyn  unsafe  where  use  mod
  ::  /* */  <<  >>  %  ^  ~  let  let mut
  println!  format!  vec!  panic!  unwrap()  expect()
  String  Vec  Option  HashMap  Box  Rc  Arc  i32  u32  i64  i16  f32  f64
  ; after }   ; after block   ;;   &mut   &

2 CANONICAL EXAMPLES
flow main() -> u64 pure { yield 42; }

flow parse(s: str) -> Result[u64, ParseErr] {
    if len(s) == 0 { bark err(empty); }
    var acc: u64 = 0;
    for c in s { acc = acc * 10 + (c - '0'); }
    yield ok(acc);
}

Need more? `niron lark examples <topic>` or `niron lark anchor <keyword>`.
```

---

## `lark/anchors.json` (~40 записей, JSON Lines формат)

**Схема:**
- `from` — что написал LLM (чужой синтаксис)
- `to` — чем заменить в Niron
- `conf` — `high` | `medium` | `low`
- `fix` — применять ли автозамену (`niron lark fix`)
- `kind` — `kw` (keyword) | `ty` (type) | `mac` (macro) | `meth` (method) | `pat` (pattern)
- `note` — 1 строка для LLM

```jsonl
{"from":"fn","to":"flow","conf":"high","fix":true,"kind":"kw","note":"`flow` is Niron's function keyword; `fn` does not exist."}
{"from":"pub fn","to":"flow","conf":"high","fix":true,"kind":"kw","note":"No visibility modifiers in Niron."}
{"from":"pub","to":"","conf":"high","fix":true,"kind":"kw","note":"No visibility modifiers."}
{"from":"let","to":"var","conf":"high","fix":true,"kind":"kw","note":"Bindings use `var`, not `let`."}
{"from":"let mut","to":"var","conf":"high","fix":true,"kind":"kw","note":"All Niron `var` bindings are mutable."}
{"from":"mut","to":"","conf":"high","fix":true,"kind":"kw","note":"No `mut`; use `var`."}
{"from":"use","to":"import","conf":"high","fix":true,"kind":"kw","note":"Imports are `import \"path\";`."}
{"from":"return","to":"yield","conf":"high","fix":true,"kind":"kw","note":"Synonym set: yield/next/rtrn/cnt/count. Use `yield`."}
{"from":"struct","to":"enum","conf":"low","fix":false,"kind":"kw","note":"Niron has sum types (`enum`) only; use enum with one variant for product types."}
{"from":"impl","to":"","conf":"low","fix":false,"kind":"kw","note":"No methods on types; use free `flow`s."}
{"from":"trait","to":"enum","conf":"low","fix":false,"kind":"kw","note":"No traits; use enum + match or a Result-like convention."}
{"from":"async","to":"spawn","conf":"medium","fix":false,"kind":"kw","note":"Concurrency is structured: `spawn` inside `scope`."}
{"from":"await","to":"scope exit","conf":"medium","fix":false,"kind":"kw","note":"`scope` joins children automatically — no await."}
{"from":"continue","to":"","conf":"low","fix":false,"kind":"kw","note":"`continue` is not yet in Niron; restructure the loop."}
{"from":"where","to":"","conf":"low","fix":false,"kind":"kw","note":"No `where` clauses."}
{"from":"unsafe","to":"","conf":"high","fix":false,"kind":"kw","note":"No unsafe blocks; safety is by construction."}
{"from":"dyn","to":"","conf":"low","fix":false,"kind":"kw","note":"No dynamic dispatch yet."}
{"from":"ref","to":"","conf":"low","fix":false,"kind":"kw","note":"No references; linear move semantics."}
{"from":"String","to":"str","conf":"high","fix":true,"kind":"ty","note":"Only one string type: `str`."}
{"from":"&str","to":"str","conf":"high","fix":true,"kind":"ty","note":"No references; strings are `str` by value."}
{"from":"()","to":"unit","conf":"high","fix":true,"kind":"ty","note":"Unit type is `unit`, not `()`."}
{"from":"Vec<T>","to":"chan T(cap=N)","conf":"medium","fix":false,"kind":"ty","note":"No heap vector; use a bounded channel inside `scope`."}
{"from":"Vec","to":"chan","conf":"medium","fix":false,"kind":"ty","note":"No heap vector."}
{"from":"Option<T>","to":"Result[T, E]","conf":"low","fix":false,"kind":"ty","note":"Prefer Result; or a user enum with two variants."}
{"from":"HashMap","to":"","conf":"high","fix":false,"kind":"ty","note":"Not in stdlib; no map type yet."}
{"from":"BTreeMap","to":"","conf":"high","fix":false,"kind":"ty","note":"Not in stdlib."}
{"from":"Box<T>","to":"","conf":"high","fix":false,"kind":"ty","note":"No heap; no Box."}
{"from":"Rc<T>","to":"","conf":"high","fix":false,"kind":"ty","note":"No heap; no Rc."}
{"from":"Arc<T>","to":"","conf":"high","fix":false,"kind":"ty","note":"No heap; no Arc."}
{"from":"RefCell<T>","to":"","conf":"high","fix":false,"kind":"ty","note":"No heap; no RefCell."}
{"from":"i32","to":"u64","conf":"high","fix":true,"kind":"ty","note":"Only `u64` integer; no sign variants."}
{"from":"u32","to":"u64","conf":"high","fix":true,"kind":"ty","note":"Only `u64`."}
{"from":"i64","to":"u64","conf":"high","fix":true,"kind":"ty","note":"Only `u64`."}
{"from":"u16","to":"u64","conf":"high","fix":true,"kind":"ty","note":"Only `u64`."}
{"from":"u8","to":"u64","conf":"high","fix":true,"kind":"ty","note":"Only `u64`."}
{"from":"f32","to":"u64","conf":"low","fix":false,"kind":"ty","note":"No floats; use fixed-point in `u64`."}
{"from":"f64","to":"u64","conf":"low","fix":false,"kind":"ty","note":"No floats."}
{"from":"println!","to":"io.println(","conf":"high","fix":true,"kind":"mac","note":"No macro syntax `!`; io.println is a normal flow."}
{"from":"format!","to":"io.format(","conf":"high","fix":true,"kind":"mac","note":"No `!`."}
{"from":"vec!","to":"chan T(cap=N)","conf":"medium","fix":false,"kind":"mac","note":"Use a bounded channel."}
{"from":"panic!","to":"bark err(","conf":"medium","fix":false,"kind":"mac","note":"No panics; use Result."}
{"from":".unwrap()","to":"match ... { ok(v) => v, err(e) => bark err(e) }","conf":"medium","fix":false,"kind":"meth","note":"No unwrap; match or `?`."}
{"from":".expect(...)","to":"match ... { ok(v) => v, err(e) => bark err(e) }","conf":"medium","fix":false,"kind":"meth","note":"No expect."}
{"from":".clone()","to":"","conf":"medium","fix":false,"kind":"meth","note":"Linear types cannot be cloned; move or restructure."}
{"from":"if (","to":"if ","conf":"high","fix":true,"kind":"pat","note":"No parens around conditions."}
{"from":"while (","to":"while ","conf":"high","fix":true,"kind":"pat","note":"No parens around conditions."}
{"from":"for (","to":"for ","conf":"high","fix":true,"kind":"pat","note":"No parens around conditions."}
{"from":"} ;","to":"}","conf":"high","fix":true,"kind":"pat","note":"No semicolon after a block."}
{"from":";;","to":";","conf":"high","fix":true,"kind":"pat","note":"Double semicolon."}
{"from":"/*","to":"//","conf":"high","fix":true,"kind":"pat","note":"Only line comments."}
{"from":"*/","to":"","conf":"high","fix":true,"kind":"pat","note":"Closing of forbidden block comment."}
{"from":"::","to":".","conf":"high","fix":true,"kind":"pat","note":"Module path uses `.`, not `::`."}
{"from":"&mut","to":"","conf":"medium","fix":false,"kind":"pat","note":"No references; move linear values."}
{"from":"&","to":"","conf":"medium","fix":false,"kind":"pat","note":"No references."}
```

---

## `lark/examples.json` (20 топиков)

**Схема:** `id`, `tags`, `description`, `code`, `notes`, `mistakes` (каждая — с кодом ошибки, если применимо).

```json
{
  "schema": "niron-examples/1",
  "topics": [
    {
      "id": "hello_world",
      "tags": ["basics"],
      "description": "Smallest valid flow.",
      "code": "flow main() -> u64 pure { yield 42; }",
      "notes": ["yield can be next/rtrn/cnt/count — all synonyms."],
      "mistakes": ["using `fn` → E-SYN-FOREIGN", "omitting `;` after yield → E-SYN-001"]
    },
    {
      "id": "var_let",
      "tags": ["basics"],
      "description": "Mutable binding with optional type.",
      "code": "flow main() -> u64 pure {\n    var x = 10;\n    var y: u64 = 20;\n    yield x + y;\n}",
      "notes": ["All var bindings are mutable; there is no `mut`."],
      "mistakes": ["using `let` → E-SYN-FOREIGN", "using `let mut` → E-SYN-FOREIGN"]
    },
    {
      "id": "arithmetic",
      "tags": ["basics"],
      "description": "Only + - * / on u64.",
      "code": "flow main() -> u64 pure {\n    var a: u64 = 10;\n    yield a * 2 + 1;\n}",
      "notes": ["Only u64 arithmetic; no %, no bitwise ops in surface syntax yet."],
      "mistakes": ["using `%` → E-SYN-FOREIGN", "using `<<` → E-SYN-FOREIGN"]
    },
    {
      "id": "if_else",
      "tags": ["control"],
      "description": "Conditional without parens.",
      "code": "flow main(x: u64) -> u64 pure {\n    if x > 10 { yield 1; } else { yield 0; }\n}",
      "notes": ["No parens around condition; else-if chains allowed."],
      "mistakes": ["`if (x > 10)` → E-SYN-FOREIGN"]
    },
    {
      "id": "while_loop",
      "tags": ["control"],
      "description": "While loop.",
      "code": "flow main() -> u64 pure {\n    var i: u64 = 0;\n    while i < 3 { i = i + 1; }\n    yield i;\n}",
      "notes": [],
      "mistakes": ["`while (i < 3)` → E-SYN-FOREIGN"]
    },
    {
      "id": "for_range",
      "tags": ["control"],
      "description": "For over an expression (strings, channels).",
      "code": "flow sum_bytes(s: str) -> u64 pure {\n    var acc: u64 = 0;\n    for c in s { acc = acc + c; }\n    yield acc;\n}",
      "notes": ["No `for i in 0..N`; use `loop N` for bounded iteration."],
      "mistakes": ["`for i in 0..N` → E-SYN-002 (range syntax not supported)"]
    },
    {
      "id": "loop_n",
      "tags": ["control"],
      "description": "Bounded iteration N times.",
      "code": "flow main() -> u64 pure {\n    var acc: u64 = 0;\n    loop 3 { acc = acc + 1; }\n    yield acc;\n}",
      "notes": ["`loop N` is preferred over `while` for known N — compiler can unroll."],
      "mistakes": ["`for i in 0..N` → E-SYN-002"]
    },
    {
      "id": "match_result",
      "tags": ["control", "error"],
      "description": "Exhaustive match on Result.",
      "code": "flow main() -> u64 pure {\n    var r: Result[u64, ParseErr] = ok(42);\n    match r {\n        ok(v)  => { yield v; },\n        err(_) => { yield 0; },\n    }\n}",
      "notes": ["Match must be exhaustive; both ok and err required."],
      "mistakes": ["missing err arm → E-CFG-001"]
    },
    {
      "id": "bark_err",
      "tags": ["error"],
      "description": "Early return of an error from a Result-flow.",
      "code": "flow main() -> Result[u64, ParseErr] {\n    if 1 == 1 { bark err(ParseErr::empty); }\n    yield ok(42);\n}",
      "notes": ["bark err drains all linear resources first (R4)."],
      "mistakes": ["`return err(...)` → E-SYN-FOREIGN"]
    },
    {
      "id": "question_mark",
      "tags": ["error"],
      "description": "? consumes Result; on err, barks.",
      "code": "flow main(s: str) -> Result[u64, ParseErr] {\n    var n = parse_num(s)?;\n    yield ok(n + 1);\n}",
      "notes": ["Desugars to match with bark err(e) in the err arm."],
      "mistakes": ["`?` on non-Result → E-TYP-001"]
    },
    {
      "id": "flow_result",
      "tags": ["error", "basics"],
      "description": "Result-flow signature.",
      "code": "enum ParseErr { empty, overflow }\n\nflow parse_num(s: str) -> Result[u64, ParseErr] {\n    if len(s) == 0 { bark err(empty); }\n    var acc: u64 = 0;\n    for c in s { acc = acc * 10 + (c - '0'); }\n    yield ok(acc);\n}",
      "notes": ["Result[T, E] is linear; must be consumed on every path."],
      "mistakes": ["forgetting `ok(...)` wrapper on yield → E-TYP-001"]
    },
    {
      "id": "enum_payload",
      "tags": ["types"],
      "description": "Sum type with payloads.",
      "code": "enum Shape {\n    circle(u64),\n    square(u64, u64),\n}\n\nflow area(s: Shape) -> u64 pure {\n    match s {\n        circle(r)     => { yield r * r * 3; },\n        square(w, h)  => { yield w * h; },\n    }\n}",
      "notes": [],
      "mistakes": ["using `struct` → E-SYN-FOREIGN"]
    },
    {
      "id": "scope_chan",
      "tags": ["concurrency"],
      "description": "Channels declared inside a scope.",
      "code": "flow main() -> Result[unit, unit] {\n    scope workers = 1 budget = 16KiB {\n        chan u64(cap = 4) as ch;\n        ch.send(1)?;\n        match ch.recv() {\n            got(v) => { ch.close(); yield ok(()); },\n            closed => { bark err(()); },\n        }\n    }\n}",
      "notes": ["Each channel end must be consumed exactly once (R1)."],
      "mistakes": ["chan outside scope → E-SYN-CHAN-003", "chan without cap=N → E-SYN-CHAN-002"]
    },
    {
      "id": "spawn_worker",
      "tags": ["concurrency"],
      "description": "Spawn a worker on linear channel args.",
      "code": "flow worker(inp: chan_in u64, out: chan_out u64) -> Result[unit, unit] {\n    loop {\n        match inp.recv() {\n            got(v) => { out.send(v + 1)?; },\n            closed => { out.close(); yield ok(()); },\n        }\n    }\n}\n\nflow main() -> Result[unit, unit] {\n    scope workers = 1 budget = 16KiB {\n        chan u64(cap = 4) as ch;\n        spawn worker(ch_in, ch_out);\n        ...\n    }\n}",
      "notes": ["spawn moves linear args — parent loses them."],
      "mistakes": ["spawn outside scope → E-SYN-SCOPE-001", "using linear arg after spawn → E-LIN-0402"]
    },
    {
      "id": "linear_channel_close",
      "tags": ["concurrency", "error"],
      "description": "All paths must close or move each channel end.",
      "code": "flow worker(inp: chan_in u64, out: chan_out u64) -> Result[unit, unit] {\n    loop {\n        match inp.recv() {\n            got(v) => { out.send(v)?; },\n            closed => { out.close(); yield ok(()); },\n        }\n    }\n}",
      "notes": ["Every path out of `loop` must consume `out` — via close() or via a `?`-bark that drains it."],
      "mistakes": ["missing close in some branch → E-LIN-0421"]
    },
    {
      "id": "timeout_causal",
      "tags": ["concurrency", "causal"],
      "description": "Causal timeout, not wall-clock.",
      "code": "flow main() -> Result[unit, unit] {\n    scope workers = 2 budget = 16KiB timeout = 100 causal_steps {\n        chan u64(cap = 4) as ch;\n        spawn worker(ch_in, ch_out);\n        ...\n    }\n}",
      "notes": ["`causal_steps` counts V4 events, not seconds. Deterministic."],
      "mistakes": ["`timeout = 10s` → E-SYN-002 (wall-clock not supported)"]
    },
    {
      "id": "budget_scope",
      "tags": ["concurrency", "memory"],
      "description": "Static memory budget checked at compile time.",
      "code": "flow main() -> Result[unit, unit] {\n    scope workers = 4 budget = 64KiB {\n        chan str(cap = 8) as input;\n        chan u64(cap = 8) as output;\n        ...\n    }\n}",
      "notes": ["Compiler proves: 4*stack + 2*chan_buf + scope_overhead ≤ 64KiB."],
      "mistakes": ["budget exceeded → E-MEM-001", "no budget on scope → E-MEM-002"]
    },
    {
      "id": "return_synonyms",
      "tags": ["basics"],
      "description": "yield / next / rtrn / cnt / count are all synonyms.",
      "code": "flow a() -> u64 pure { yield 1; }\nflow b() -> u64 pure { next 1; }\nflow c() -> u64 pure { rtrn 1; }\nflow d() -> u64 pure { cnt 1; }\nflow e() -> u64 pure { count 1; }",
      "notes": ["All equivalent. `yield` is canonical."],
      "mistakes": ["using `return` → E-SYN-FOREIGN (use yield)"]
    },
    {
      "id": "const_decl",
      "tags": ["basics"],
      "description": "Module-scope constant.",
      "code": "const MAX: u64 = 1000;\n\nflow main() -> u64 pure { yield MAX; }",
      "notes": ["const is immutable, evaluated at compile time."],
      "mistakes": ["using `let` for const → E-SYN-FOREIGN"]
    },
    {
      "id": "comments_and_whitespace",
      "tags": ["style"],
      "description": "Only // comments; whitespace rules.",
      "code": "// leading comment\nflow main() -> u64 pure {\n    // inner comment\n    yield 42;  // trailing comment\n}",
      "notes": ["4-space indent. Tabs forbidden. No /* */. No trailing whitespace."],
      "mistakes": ["using `/* */` → E-SYN-FOREIGN", "using tab → E-SYN-003 (indent error)"]
    }
  ]
}
```

---

# 2. `AST → V4` — спецификация прохода

## 2.1. Область и цели

- **Вход:** surface AST одного `flow` (после парсинга и typecheck, до codegen).
- **Выход:** один V4-сертификат для этого `flow`, в бинарном формате V4 (Header + Nodes + Events).
- **Что гарантируется:** для каждого пути в `flow` проход генерирует последовательность V4-событий; `verify_split` (V4) затем проверяет её независимо.
- **Что НЕ гарантируется:** семантическая корректность (это делает typecheck до прохода), производительность, codegen.

## 2.2. Область ресурсов (Nodes)

| Ресурс в AST | Узел V4 | Размер | Родитель |
|---|---|---|---|
| `chan T(cap=C) as x` | `x_out`, `x_in` | `C·(sizeof(T)+1) + 8` каждый | `scope_node` |
| аргумент `spawn` (линейный) | `arg_i` | `sizeof(T)` | `scope_node` (при создании) → `child_flow` (после spawn) |
| `scope`-область | `scope_node` | `budget` из атрибута `budget=K` | родительский scope |
| `Result[T,E]` | **не** узел V4 | — | — |
| обычные `var` типа `u64`/`str` | **не** узел V4 | — | — |

`Result` — значение, не ресурс. Линейность `Result` проверяет typechecker; V4 получает только `consume`-события там, где `Result` потреблён через `match`/`?`.

## 2.3. Отображение конструктов (таблица событий)

| AST | V4-события | Предусловие witness | Постусловие witness |
|---|---|---|---|
| `chan T(cap=C) as x` | `split(scope_node, x_out, x_in)` | — | +bit(x_out) +bit(x_in) |
| `x.send(v)` (x = `x_out`) | `access(x_out, off(v), sizeof(v))` | bit(x_out)=1 | без изменений |
| `x.recv()` (x = `x_in`) | `access(x_in, off, sizeof(T))` | bit(x_in)=1 | без изменений |
| `x.close()` | `consume(x)` | bit(x)=1 | bit(x)=0 |
| `spawn f(a, b)` (a,b линейные) | `access(a, 0, sizeof(a))`; `consume(a)`; `access(b, 0, sizeof(b))`; `consume(b)` | bit(a)=bit(b)=1 | bit(a)=bit(b)=0 |
| `match r { ... }` | `branch`; `[ветви]`; `otherwise`; `[последняя ветвь]`; `join` | — | все ветви дают один witness |
| `r?` | десугар `match r { ok(v) => v, err(e) => bark err(e) }` | — | как `match` |
| `bark err(e)` | `consume` всех открытых ресурсов scope LIFO; `release(scope)`; `bark` | — | witness=0 |
| `bark;` (unit flow) | `consume` всех открытых; `release(scope)`; `bark` | — | witness=0 |
| `bark N;` (non-Result) | `consume` всех; `release`; `bark` | — | witness=0 |
| `yield v` (non-Result) | проверить witness=0 (все закрыты); `yield` | — | — |
| `yield ok(v)` (Result) | `consume` всех открытых; `release`; `yield ok` | — | witness=0 |
| `if c { A } else { B }` | `branch`; `[A]`; `otherwise`; `[B]`; `join` | — | A и B дают один witness |
| `if c { A } else if c2 { B } else { C }` | `branch`; `[A]`; `otherwise`; `branch`; `[B]`; `otherwise`; `[C]`; `join`; `join` | — | всё сводится к одному witness |
| `while c { A }` | `branch`; `[A]`; `otherwise` (0 итераций); `join` | — | — |
| `for x in xs { A }` | как `while` | — | — |
| `loop { A }` | `branch` (≥1 итерация); `[A]`; `join` | — | — |
| `loop N { A }` | N-кратная развёртка (если N ≤ 64), иначе как `while` | — | — |
| `break;` | `branch` (выход); `otherwise` (продолжение); `join` | — | — |
| `const C: T = v;` | (нет событий) | — | — |
| `enum E { ... }` | (нет событий) | — | — |
| `scope [attrs] { body }` | `body` события; при выходе проверка witness=0 | — | — |
| `scope timeout = M causal_steps` | то же + счётчик `event_count(scope) ≤ M` | — | — |

## 2.4. Правила линейности (R1–R6)

**R1 (каналы).** Каждый `chan_in`/`chan_out`, созданный внутри `scope` или переданный в него через `spawn`, должен быть `consume` (через `close()` или `spawn`-move) ровно один раз на каждом пути до выхода из `scope`.

**R2 (замкнутость `match`).** Все ветви `match` по `enum` покрывают все варианты (или `_`); после `join` witness одинаков.

**R3 (`Result`).** Если выражение имеет тип `Result[T, E]` — оно должно быть `consume` на каждом пути (`match`, `?`, `bark err`, `bark ok`). Иначе — E-LIN-0421.

**R4 (`bark` дренирует).** Перед `bark` любого вида все открытые линейные ресурсы текущего `flow`/`scope` должны быть `consume`. Порядок — LIFO (последний acquire — первый consume). Не `consume` → E-LIN-0421.

**R5 (`timeout`).** `scope timeout = M causal_steps`: если `event_count(scope) > M` — событие `bark err(Timeout)`; в V4: `branch` → `otherwise` → `consume` всего открытого → `join`.

**R6 (`budget`).** Сумма размеров ресурсов, живых одновременно в `scope`, `≤ budget`. Иначе — E-MEM-001.

## 2.5. Коды ошибок

| Код | Значение | Пример |
|---|---|---|
| `E-SYN-FOREIGN` | иностранное ключевое слово/тип/паттерн | `fn`, `let`, `/* */` |
| `E-SYN-001` | неожиданный токен | `yield 42 }` (нет `;`) |
| `E-SYN-002` | ожидался конкретный токен | `flow main() { ... }` без `->` при `pure` |
| `E-SYN-003` | ошибка отступа | tab вместо spaces |
| `E-SYN-SCOPE-001` | `spawn` вне `scope` | `flow f() { spawn g(); }` |
| `E-SYN-CHAN-002` | `chan` без `cap=N` | `chan u64 as c;` |
| `E-SYN-CHAN-003` | `chan` вне `scope` | `flow f() { chan u64(cap=4); }` |
| `E-TYP-001` | несоответствие типов | `var x: u64 = "str";` |
| `E-TYP-002` | неизвестный тип | `var x: Foo;` без `enum Foo` |
| `E-LIN-0401` | ресурс приобретён дважды | `chan ... as c; chan ... as c;` |
| `E-LIN-0402` | использование после перемещения/освобождения | `send(x); send(x);` |
| `E-LIN-0403` | операция на закрытом канале | `c.close(); c.send(1);` |
| `E-LIN-0421` | линейный ресурс не потреблён на пути N | `loop { ... }` без `close(out)` на `closed`-ветви |
| `E-MEM-001` | превышен `budget` | `scope budget=16KiB` при сумме 20KiB |
| `E-MEM-002` | `scope` без `budget` | `scope { ... }` |
| `E-CAU-001` | превышен `timeout` | `timeout=100`, но `event_count=150` |
| `E-CFG-001` | неисчерпывающий `match` | `match r { ok(v) => v }` без `err` |
| `E-CFG-002` | недостижимый код после `bark` | `bark; var x = 1;` |

## 2.6. Worked example

`parse_worker` из демо. Вход:

```
flow parse_worker(input: chan_in str, output: chan_out Result[u64, ParseErr])
    -> Result[unit, ParseErr]
{
    loop {
        match input.recv() {
            got(s) => {
                match parse_num(s) {
                    ok(n)  => { output.send(ok(n))?; },
                    err(e) => { output.send(err(e))?; },
                }
            }
            closed => { output.close(); yield ok(()); }
        }
    }
}
```

V4-сертификат (сокращённо; `IN`, `OUT` — узлы каналов; `S` — scope):

```
# Header: max_output=4096, region_count=4, event_count=~30, total_bytes=~640
# Nodes:
#   0: parent=0, off=0,    size=4096      (root)
#   1: parent=0, off=0,    size=32        (scope S)
#   2: parent=1, off=0,    size=16        (IN)
#   3: parent=1, off=16,   size=16        (OUT)
# Events:
 1  branch                                  # loop
 2    access(IN, 0, 8)                     # input.recv()
 3    branch                                # match recv
 4      # got(s): branch                    # match parse_num(s)
 5        # ok(n): access(OUT, 0, 16)       # output.send(ok(n))
 6        # ?-check: branch                 # if send failed -> bark
 7        #   otherwise: consume(OUT); consume(IN); bark
 8        #   join
 9        # join (match parse_num)
 10     otherwise                          # err(e): access(OUT, 0, 16)
 11       # ?-check: branch
 12       #   otherwise: consume(OUT); consume(IN); bark
 13       #   join
 14     join (match recv)
 15   otherwise                            # closed
 16     consume(OUT)                       # output.close()
 17     consume(IN)                        # loop terminates -> IN consumed
 18     yield                             # return ok(())
 19   join (loop)
```

**Проверка `verify_split`:**
- `branch`/`join` сошлись: на каждой ветви `match recv` witness после `join` = `0` (оба канала потреблены) либо `bit(IN)|bit(OUT)` (продолжаем цикл).
- `consume(OUT)` на пути 15 и `consume(OUT)` на путях 7/12 — все три пути ведут к `witness=0`. ✓
- `consume(IN)` на пути 17; на путях 7/12 — тоже. ✓
- `access(IN, 0, 8) ⊆ size(IN)=16`. ✓
- `access(OUT, 0, 16) ⊆ size(OUT)=16`. ✓

## 2.7. Не-цели

- Не проверяет функциональную корректность.
- Не проверяет `sizeof(T)` для пользовательских `enum` — берёт из таблицы типов (передаётся во входе прохода).
- Не генерирует события для `const`/`enum`/`import`.
- Не оптимизирует V4 (это делает `verify_split` или отдельный pass).

---

# 3. `fused` → JSON-диагностика

## 3.1. Что `fused` делает сейчас

`fused` — bootstrap-парсер (byte-level pattern matcher). Он **не** отслеживает позицию, **не** различает ошибки, **не** выдаёт диагностику. При любом несовпадении — `jmp invalid` → `exit 2`. Никакого текста.

Это ограничение сознательное: `fused` — минимальное семя, а не настоящий парсер. Расширить его до полного JSON — отдельная задача (в Niron proper). Для LARK-демо достаточно **минимального** расширения.

## 3.2. Минимальное расширение: структурная диагностика

`fused` получает **два** новых регистра и **один** выход:

- `r13` — текущий offset в буфере входа (растёт на 1 при каждом `inc rsi`).
- `r14` — указатель на структуру `err` в стеке (заполняется перед `invalid`).

**Структура `err` (40 байт):**

```
+0  code     u16   # код ошибки (см. таблицу)
+2  reserved u16
+4  line     u32   # номер строки (1-based)
+8  col      u32   # номер колонки (1-based)
+12 found_len u16
+14 exp_len   u16
+16 found    u8[16]  # что нашли (первые 16 байт)
+32 expected u8[16]  # что ожидали (первые 16 байт)
```

**Как заполняется:** перед каждым `invalid` в коде — установить `r14 = &err`, записать код и (если известно) `found`/`expected`. После `invalid` — вызвать `emit_err`:

```
emit_err:
    # write(fd=2, &err, 40)
    mov eax, 1
    mov edi, 2
    lea rsi, [r14]
    mov edx, 40
    syscall
    # ... retry on EINTR, handle short write ...
    jmp exit_status_2
```

**Минимальный diff в `fused`:**

1. В `entry:` добавить `xor r13d, r13d` (offset) и `lea r14, [rsp+8192-64]` (err-структура).
2. В `read_more`/`parse` — `inc r13` при каждом `inc rsi` (или пересчитывать `r13 = rsi - rsp`).
3. Перед каждой точкой `invalid` — поставить `mov word ptr [r14], CODE` и (если есть) записать `found`/`expected`.
4. Заменить `invalid:` на `emit_err:` (см. выше) — но сохранить `exit 2` наружу.

**Оценка размера:** ~120–150 байт кода + таблица кодов (~30 записей × 4 Б = 120 Б). Итого ~+250 Б к `fused` (1075 → ~1325 Б). Приемлемо.

## 3.3. Как `niron lark check` читает это

`niron lark check --json` вызывает `fused` (собранный с расширением), читает 40-байтный `err` из stderr (или fd 3), **обогащает** и выдаёт JSON.

**Обогащение:**
- `found` → поиск в `anchors.json` → `anchor`, `confidence`, `next_actions[0]`
- `code` → поиск в `docs` → `docs`, `canonical`, `message`
- Если `found` совпадает с записью в `anchors` и `fix: true` → `autofix` заполняется
- Если `code` требует CFG-контекста (`E-LIN-0421`) → `fused` **не может** его дать; `niron lark check` тогда **запускает** `verify_split` (V4) и берёт `causal_context` из его выхода.

**Итоговый JSON** (пример для `E-SYN-FOREIGN` на `fn`):

```json
{
  "tool": "niron-lark",
  "version": "0.1",
  "ok": false,
  "file": "parse_pool.nir",
  "summary": "1 error",
  "items": [
    {
      "severity": "error",
      "code": "E-SYN-FOREIGN",
      "line": 3, "col": 1, "end_line": 3, "end_col": 3,
      "found": "fn",
      "expected": "flow",
      "message": "'fn' is not a Niron keyword; Niron uses 'flow' for functions.",
      "anchor": {"from":"fn","to":"flow","conf":"high","kind":"kw"},
      "autofix": {
        "range": [3, 1, 3, 3],
        "replacement": "flow",
        "safe": true
      },
      "canonical": "flow parse(s: str) -> Result[u64, ParseErr] { ... }",
      "docs": "syntax/flow",
      "next_actions": [
        {"action": "apply_autofix", "range": [3,1,3,3], "text": "flow"},
        {"action": "read_doc", "path": "syntax/flow"}
      ]
    }
  ]
}
```

## 3.4. Что `fused` **не** может дать — и как это закрывается

| Поле JSON | Источник | Если `fused` не может |
|---|---|---|
| `code`, `line`, `col`, `found`, `expected` | `fused` err-структура | — (даёт) |
| `anchor`, `confidence`, `docs`, `canonical`, `next_actions` | `anchors.json` + docs | — (обогащает lark) |
| `autofix` | `anchors.json` (если `fix: true` и `found` совпал) | — (обогащает lark) |
| `causal_context` | `verify_split` (V4) | `fused` **не даёт**; lark запускает V4 отдельно |
| `severity` | код (E-SYN/E-LIN/… → error; E-*-W → warning) | — |

**Следствие:** `fused` — **один проход**, даёт **одну** ошибку (первую). Для «несколько ошибок за раз» нужен error recovery (сложно) или многоразовый запуск с фиксом первой ошибки (`niron lark fix --iterate`).

## 3.5. Псевдо-diff расширения `fused`

```diff
 entry:
     cld
     cmp qword ptr [rsp],2
     jne invalid_argv
     mov rax,[rsp+16]
     movzx r14d,byte ptr [rax]
+    lea r14, [rsp+8192-64]        # err-структура
+    mov word ptr [r14], 0         # code=0
     ...
 parse:
     mov rsi,rsp
     lea rdi,[rip+t_flow]
-    call expect_word
+    call expect_word_annotated      # при провале — заполнить err и jmp emit_err
     ...

 expect_word_annotated:
     # вызвать expect_word; при провале:
     #   - записать code=0x0001 (E-SYN-002)
     #   - line = посчитать по rsi - rsp
     #   - col = посчитать от последнего \n
     #   - found = байты начиная с rsi (до 16)
     #   - expected = байты из rdi (до 16)
     #   - jmp emit_err

 emit_err:
     mov eax, 1
     mov edi, 2
     lea rsi, [r14]
     mov edx, 40
     syscall
     # retry on EINTR, handle short write
     mov edi, 2
     jmp exit
```

**Ключевое:** `fused` остаётся минимальным; всё обогащение — в `niron lark check` (на C/Niron, не asm).

## 3.6. Коды, которые `fused` может дать сам (без V4)

| Код | Когда | Источник в `fused` |
|---|---|---|
| `E-SYN-FOREIGN` | `fn`/`let`/`i32` и т.п. в expected-позиции | таблица foreign-keywords перед `expect_word` |
| `E-SYN-001` | неожиданный токен (после `yield`, `bark` и т.п.) | `decimal` или `expect_word` |
| `E-SYN-002` | нет ожидаемого (`->`, `;`, `}`) | `expect_word`/`match` |
| `E-SYN-003` | таб в отступе | проверка `al == 9` в `skip` |

**Коды, которые `fused` дать НЕ может** (нужен V4 или typecheck):
- `E-LIN-*` (кроме простых `E-LIN-0402`: «использование перемещённого имени» — если `fused` трекает использованные `var`)
- `E-MEM-*`
- `E-CAU-*`
- `E-CFG-*`

## 3.7. Что это даёт

- `niron lark check --json` работает **на существующем `fused`** — нужен только ~150-строчный патч.
- Ошибки синтаксиса + foreign-ключей покрываются **сразу**.
- Линейность/память/таймаут — через V4-вызов (он уже есть, работает).
- Итоговый JSON — единый, парсится любым LLM.

---

# 4. Имена

Стиль: `NiCE` (слово с заглавными), `SDO` (акроним), `NAS` (акроним), `Crystal` (слово-кодовое), `Genesis` (слово-кодовое), `G0/U0/P0/V0/T0/R0/D0` (версии). Ниже — новые имена в этом же духе.

## 4.1. Итоговая таблица

| Что | Имя | Расшифровка / смысл | Версии |
|---|---|---|---|
| AI-assist (этот ответ) | **LARK** | *Lark's Assist, Repair & Knowledge*; жаворонок — поёт правильный синтаксис | LARK-0, LARK-1, LARK-2 |
| Causal replay | **ECHO** | *Echoes Causal History Of*; эхо — воспроизводит прошлое | ECHO-0, ECHO-1 |
| Proof-carrying binary | **SEAL** | *Signed Executable Analysis Layer*; печать на бинарнике | SEAL-0, SEAL-1 |
| WCET analyzer | **METER** | *Measured Execution Time Exactly Reported*; метр — точно | METER-0 |
| Distributed bounded channels | **BRIDGE** | *Bounded Remote Inter-Domain Guaranteed Exchange*; мост | BRIDGE-0 |
| Hot swap with linear handover | **PHOENIX** | *Process Hotswap Over eXisting Instances, Non-destructive Execution*; восстаёт из пепла | PHOENIX-0 |
| Session types | **PACT** | *Protocol Agreement & Channel Typing*; пакт между концами | PACT-0 |
| Bounded error escape | **CAGE** | *Contained And Guaranteed Escapes*; ошибки — в клетке | CAGE-0 |
| Formatter | **TIDY** | *Token Indentation, Display, Yields* — слово; причёсывает код | TIDY-0 |
| Docs generator | **HERALD** | *Hypertext Explanations, References And Linked Docs*; герольд объявляет API | HERALD-0 |

## 4.2. Как это звучит в CLI

```
niron lark card                 # карточка для LLM
niron lark check --json foo.nir # JSON-диагностика
niron lark fix foo.nir          # безопасные автозамены
niron lark anchor fn            # одна запись из anchors
niron lark examples loop        # пример по топику

niron echo record ./app         # записать run.rec
niron echo replay run.rec       # воспроизвести побайтово

niron seal embed ./app          # вложить V4/V5/V6-сертификат
niron seal verify ./app         # проверить без исходников

niron meter ./app               # WCET-анализ
niron bridge  ...               # distributed channels
niron phoenix ...               # hot swap
niron pact    ...               # session types
niron cage    ...               # bounded error escape
niron tidy    ./...             # форматтер (заменяет `niron fmt`)
niron herald  ./...             # docs
```

## 4.3. Почему именно эти имена

- **LARK** — птица, маленькая, поёт. LLM — «глупая» певица, LARK подсказывает ноту. Акроним читается как слово. Согласуется с `NiCE` (тоже слово) и `SDO` (акроним).
- **ECHO** — эхо = воспроизведение. Акроним, читается как слово.
- **SEAL** — печать, знак подлинности. Акроним, читается как слово. Тот же ряд, что `NiCE`.
- **METER** — метр, точность. Акроним, читается как слово.
- **BRIDGE** — мост через сеть. Не акроним, но слово-кодовое (как `Crystal`, `Genesis`).
- **PHOENIX** — восстаёт. Слово-кодовое.
- **PACT** — пакт, договор. Акроним, читается как слово.
- **CAGE** — клетка. Акроним, читается как слово.
- **TIDY** — причёсывает. Слово. Заменяет безликое `fmt` (как `gofmt` → `TIDY`).
- **HERALD** — герольд, объявляет. Акроним, читается как слово.

**Согласованность с существующим:**
- `Niron` — имя языка (N + iron).
- `NiCE` (NiCE-Fusion) — слово-акроним для пайплайна компилятора.
- `SDO` — акроним для модели памяти.
- `NAS` (NiCE Assembly) — акроним для ассемблера.
- `Crystal`, `Genesis` — слова-кодовые для генератора и bootstrap-сида.
- `G0/U0/U1/P0/P1/P2/L0/L1/V0–V6/T0–T2/R0/D0/D1` — версии.

Все новые имена **ложатся в этот же ряд**:
- слово-акроним: `LARK`, `ECHO`, `SEAL`, `METER`, `PACT`, `CAGE`, `HERALD`
- слово-кодовое: `BRIDGE`, `PHOENIX`, `TIDY`

## 4.4. Опционально: имена существующим вещам

Если хочется назвать то, что уже есть, но пока без имени:

- **SDO-types** — typechecker на surface-уровне (V4–V6 на сертификатах — это отдельно).
- **NiCE-Assembler** — `genesis/seed` (уже `NAS` — но можно уточнить).
- **NiCE-Genesis** — сам bootstrap-сид (`G0`).
- **VIGIL** — ансамбль `V0–V6` как «стража» (`Verify Integrity Guarded by Independent Layers`).
- **KERNEL** — набор `T0–T2` (`Typed Encoding for Runtime and Native Layout`).

Но это уже вкусовщина; основные имена — таблица 4.1.

---

# Сводка

| # | Артефакт | Статус |
|---:|---|---|
| 1 | `lark/card.txt` + `anchors.json` + `examples.json` | Готовые данные, парсятся любым LLM |
| 2 | `AST → V4` спецификация | Формально: таблица событий, R1–R6, коды ошибок, worked example |
| 3 | `fused → JSON` расширение | Минимальный diff (~150 строк asm) + обогащение в `niron lark check` |
| 4 | Имена | `LARK`, `ECHO`, `SEAL`, `METER`, `BRIDGE`, `PHOENIX`, `PACT`, `CAGE`, `TIDY`, `HERALD` — в стиле `NiCE`/`SDO` |

**Что дальше можно взять:**
- `lark/fix` — реализация `niron lark fix` (применяет только `fix: true`, идемпотентно, с `--dry-run`).
- `lark/translate` — `niron lark translate --from=rust` (best-effort, с `uncertain[]`).
- `echo/format` — бинарный формат `NIRONRP1` + протокол `niron echo record`/`replay`.
- `seal/format` — `.niron.proof` секция + `niron seal verify` (7 шагов из предыдущего сообщения).

Что из этого первым?

---

## 21. Уточнение предпочтений пользователя и новые варианты названий

Пользователь: «Можешь взять WOOF, MEOW или подобные, если подойдут под расшифровку. RIFT нравится, Quill тоже, SEAL неоднозначно, подумай ещё, Lark не знаю, надо думать, BOLT неплохое, RUNE тоже, PULSE хз, PALC норм».

- Явно понравились: RIFT, Quill; положительная реакция: BOLT, RUNE, PALC. Сохранить регистр Quill как предпочтительную стилизацию. SEAL/LARK/PULSE не утверждены, поиск альтернатив продолжается.
- Ранее предлагался PACT; пользователь написал именно PALC. Не исправлять автоматически: PALC — Protocol Assurance for Linear Channels. PACT остаётся отдельной альтернативой, Protocol Assurance & Channel Typing.

| Название | Расшифровка | Возможное назначение |
|---|---|---|
| MEoW / MEOW | Machine-checkable Evidence of Ownership and Well-formedness | Верификатор бинарника и proof-carrying certificates вместо SEAL |
| WOOF | Witness Of Ownership and Flow | Формат/модель сертификата линейного владения и причинного потока |
| PURR | Parser-guided Understanding, Repair & References | Помощник разработчика/LLM вместо LARK |
| PAW | Parser-Aware Writing | Более короткое имя AI-инструмента |
| MIAU | Machine-readable Interface for AI Understanding | AI-friendly interface / grammar card |
| PUMA | Provable Upper bounds for Memory and Actions | Статический анализ памяти и причинного бюджета; не синоним доказанного WCET |
| CLAW | Causal Layout & Alias Witness | Дополнительное имя для модели V5/V6, если понадобится |
| FANG | Flow Analysis & Native Guarantees | Альтернатива для машинной верификации |
| BOLT | Bounded Ownership and Linear Tasks | Bounded structured concurrency |
| RUNE | Replay Using Niron Events | Causal replay |
| RIFT | Resource-preserving In-flight Flow Transfer | Hot swap с linear handover |
| Quill | перо, кодовое имя | Генератор документации |
| PALC | Protocol Assurance for Linear Channels | Session-typed channels |
| METER | Machine Execution Time Estimation & Reporting | WCET-анализ отдельного аппаратного/OS профиля |

Рекомендация: MEoW = checker, WOOF = его проверяемое свидетельство (сертификат); это логичная пара будущих компонентов, а не повод создавать новые репозитории или дублировать существующие V4/V5/V6. PURR вместо LARK; PUMA для статических бюджетов, а физический WCET рассматривать отдельно под METER. RIFT, Quill, BOLT, RUNE, PALC сохраняем в shortlist. Все варианты предварительные, wire magics, репозитории, исходники и публичные CLI пока не переименовывать. Проверка доступности брендов/пакетов не выполнена.
## 22. Утверждение именования

Пользователь: «Мне нравится все, но PUMA переименуй».

Принят основной набор названий: BOLT, RUNE, MEoW, WOOF, PURR, RIFT, PALC, Quill. Название PUMA исключить из актуального набора. Вместо него по делегированному пользователем выбору — **BITE (Budget Inference for Task Execution)**: вывод и проверка статических бюджетов памяти и причинных шагов. Не путать с WCET для физического времени. Прежние варианты сохранены только как история обсуждения. Переименование файлов, репозиториев и CLI не выполнялось; актуальные имена применять при будущей реализации. Проверка доступности брендов отложена.



---

## Дополнение 2026-12-16: интеграция в main, замеры и следующий цикл

### Фактическое состояние

- В main слиты SDO #6 (native source seed), Genesis #10 (компактные кандидаты G0 и U1 Windows), NiCE #15 (CLI и checked encode/decode), NiCE #16 (bounded-window rANS research). Bootstrap: актуальные PR уже слиты; старый Niron-Lang не изменён. Архивные ветки сохранены. Канонические bootstrap-пины не заменены экспериментальными кандидатами.
- SDO: исходник S0 (797 Б) сохранён. Fused frontend: 1075 → 884 Б, −191 Б (17,77%); SHA-256 4a2c985ac66883682b058d36c5f3b5486bedaf84e115102bb66cfb25ed4831da. Копируется собственный ELF64-заголовок; cld, точные поля entry/machine/filesz/memsz. Размеры выходов прежние: x64 137 Б, ARM64 144 Б. 3592 локальных дифференциальных/оракульных случая; x64 запуск, fragmented pipe и /dev/full. ARM-выход сравнивался побайтово; ARM native и инъекции EINTR/short write локально не проверены (ptrace недоступен).
- Отдельный расширенный fused-профиль: 1069 Б, SHA-256 83fadf9489bd3e896d4dffe54da6e1ee860fa086fcf49672ad37868caf2f92a5; 4164 случая. Поддержка yield/next/rtrn/cnt/count, bark в ограниченной семантике bootstrap. Не полноценный surface typechecker.
- PURR v0.1: офлайн Python-прототип данных card/anchors/anchor/examples, 54 якоря (без автоматических семантически неоднозначных правок), 21 пример, 58 проверок. Не зависимость native bootstrap и не готовый assist check/fix/translate.
- Genesis: канонический G0 250 Б (x64), 376 Б (ARM64); отдельные совместимые кандидаты 242/344 Б; U1 Windows экспериментальный 2048 против 5120 Б. Genesis Fast 319 Б, SSE2 SIMD 628 Б уже реализованы до этого дополнения. Новый отдельный HEX+LF кандидат: **222 Б**, обычный ELF64 с 120 Б заголовков, без перекрытий; SHA-256 4bbab032342907956c9dbea1156567374d92fadaf436928835b7722589fbe712. Только hex и LF, не заменяет полную грамматику; 1170 независимых проверок + самовоспроизведение + /dev/full. SHA исходных канонических образов не меняли.

Замер x64 на виртуализированном AMD EPYC 9V74, median 3, subprocess pipes с проверкой всех выходных байтов, 2 МиБ HEX → 1 МиБ binary, MB/s по входу: canonical 2,89; HEX+LF 2,92; Fast 138,56; SSE2 414,71. Это соответственно ~48× и ~143× относительно canonical на данном прогоне, а не универсальная гарантия. Ускорение не означает аналогичное сжатие произвольных данных.

### Новые предложения и условия принятия

1. Genesis: сохранять полный канонический G0, исследовать отдельную pre-stripped грамматику HEX+LF; не заявлять 120–140 Б x64 или 180–220 Б ARM64 как достижимый минимум без работающих образов, тестов и измерений. Peephole, lodsb/stosb, регистровые операции — измерять по размеру и скорости. ELF overlap, нестандартный OSABI и подобные техники — только изолированные эксперименты с валидностью загрузки на целевых ОС; отсутствие заголовков или RWX не становится допустимым по умолчанию. Сохранять самодостаточные ELF/PE для запуска ОС; raw для промежуточного кода. Загрузчик raw кода не эквивалентен standalone seed и требует отдельного безопасного контракта, W^X и доверия к коду.
2. NAS/Genesis: стековый фиксированный буфер, SIMD-ветка (SSE2 baseline, SSSE3/AVX2 с явными CPU gates, NEON на ARM64), ограниченное сканирование комментариев с корректными длиной и DF; таблицы поиска с проверкой всего токена и коллизий; потоковое слияние стадий и явные backpatch/forward-label границы. Не изменять статус, выходные байты, принимаемую грамматику и лимиты молча. Все кандидаты тестировать относительно независимого oracle, включая ошибки, границы, память, short I/O, EINTR. Не обещать 5–10 GB/s, 2× или экономию 40–70 Б без замера.
3. NiCE: NAS hex→binary не компрессор произвольных файлов; сравнивать NiCE-профили с Zstd на одной семантике, одинаковом восстановленном содержимом и учтённой метаинформации; отдельный pipeline hex→binary→Zstd vs hex→Zstd только с точной реконструкцией исходных данных или явно оговорённой нормализованной семантикой (case/ws/comments теряются). Измерять end-to-end encode/decode, сжатие, исполняемый образ, рабочую память, CPU, проигрыши. Ratio и latency не гарантированы. Разработка новых методов NiCE остаётся в отдельном репозитории согласно существующим шести профилям; Genesis не превращать в общий компрессор.
4. Crystal: выделить явные AIR-like typed IR → target legalization/selection → machine IR → byte emission → ELF/PE/layout. Machine IR target-specific, общий typed IR независим от ISA; D0/D1 существующие контракты сохранять, адаптер сначала на ограниченном наборе. Текстовый dump, версионированный бинарный wire, проверка типов operands, finite reg/label domains, branch fixups, roundtrip exact bytes, independent verifier. CLI план: mir dump / emit (с явной целью) / roundtrip; не реализованы. Распределение регистров, ABI/call/ret, overflow, branches, relocations, bounded memory, error statuses отдельные gates. Не добавлять LLVM или hosted backend как обязательную часть bootstrap; G0 остаётся HEX-декодером, а не линкером или компилятором. Сначала прямое нативное codegen для достаточного self-hosting subset; далее BITE/BOLT и прочие roadmap-компоненты.
5. Непроверенный форматтер v0 не включён в main: отсутствует полноценная проверка output cap, проблемы с partial write, строками и идемпотентностью. Следующий шаг — исправленный лексер/форматтер и проверка token preservation и идемпотентности; не менять V4 opcode 9/стабильный wire без версии и доказательства соответствия. RUNE, MEoW, WOOF, BOLT, BITE, RIFT, PALC, Quill и PURR full остаются этапами разработки, не готовыми гарантиями.


## Решение по именованию и грамматике

Удалён нежелательный алиас из актуального frontend и справочника; оставшиеся нейтральные алиасы поддерживаются экспериментальным seed, но основной пример использует только `yield`. `bark` — ранний возврат из flow; `break` — выход из ближайшего цикла в проектируемом полном языке. Закрытый seed не реализует циклы. Имена технологий сохраняются в словаре дорожной карты; публичные README и манифест используют понятные функциональные описания. G0 Minimal — доверенный seed; Fast и SIMD — отдельные кодеки, с фиксированным in-place стековым буфером 4096 Б. Замер 138,56/414,71 MB/s — по входному ASCII HEX, включает pipe/process overhead; не сравнительный benchmark Zstd. Расширенный frontend 1069 Б (−5 Б), 4164 проверки; минимальный 884 Б, 3594 проверки; PURR 21 пример, 58 проверок. В тесте удалённая форма обязана отклоняться обоими профилями без выходных байтов. На момент этой записи история Git ещё не переписывалась.


## 2026-12-16: первая нативная типизированная цепочка (main)

Коммит реализации: 1bbf2928412dea5aac5076d179cbc999c213791e. До него CI исправлений нейминга 49775604182 завершилась успешно.

- frontend/typed — отдельный нативный x64 Linux frontend, 1236 Б, SHA-256 324337c14dd7e3793fd6be77b02e6c19964506949f448f5d8f06c983f2ab0409, 128 относительных NAS0-фиксаций. Закрытая чистая flow main() -> u64 pure с однократными локальными объявлениями var name: u64 = expression; и финальным yield. 64 локальных имени по 1–31 ASCII байт, не допускаются дубликаты, self/forward reference, неопределённые имена и зарезервированные слова. Арифметика +/− modulo 2^64, литералы без переполнения. 4096 Б вход, 32768 Б выход, 40960 Б фиксированный стек + до 32 Б адресов возврата.
- Новый NIR1 — экспериментальный версионированный target-neutral typed wire: 8 Б header (NIR1 + 4 нуля), 10 Б на запись (opcode, type=1/u64, LE64 payload), операции const/add/sub/bind/load/return. Идентификаторы локальных значений — конечные порядковые числа; указателей в wire нет. Не заменяет D0/D1 или Core V/T.
- crystal/typed_ir — независимый нативный checker/folder, 567 Б, SHA-256 1f2ce338de370bc5fc9d9e44d6ee4b3dd90e15246ab3b9eac20e1e6f4c129264, 39 NAS0-фиксаций. 36864 Б статический frame; максимум 64 локальных слота и 64 значения проверочного стека. Проверяет тип, opcode, длины, зарезервированные поля, глубину, индексы, порядок привязки и точный EOF. Для этого закрытого чистого подмножества вычисляет результат при компиляции и выдаёт 19 Б D1 IR с нулевым spill budget, без runtime type metadata.
- Оба инструмента воспроизводятся G0/NAS0 и совпадают с независимой GNU as сборкой. 1554 source и 5242 wire oracle checks; x64 запуск, ARM64 cross-target images, тесты повторной полной офлайн-сборки D1/E0/P2/P1/L1/L0/B0/ELF и сохранения предыдущего файла при отказе. Native ARM64 внесён в CI, локального ARM-host выполнения нет. S0, fused, D1 и предыдущие wire-контракты не изменены. Вся цепочка по-прежнему требует доверенного seed и shell/system file utilities, но не Python/LLVM/system assembler/linker в production.
- Пример examples/typed42.nir возвращает 42. Эта стадия ещё не реализует runtime-присваивание/неизвестные заранее значения, CFG, calls, linear ownership, общий machine IR или самохостинг. Следующий шаг — явные типизированные не константные значения и проверяемые конечные слоты, затем ветвления, CFG и привязка свидетельств. Не рекламировать NIR1 как полную SDO-верификацию.


## 2026-12-16: очистка Git-истории по запросу владельца

Проверены все доступные ветки, теги и PR refs репозиториев Niron организации luwn-dev. Буквальные совпадения обнаружены только в восьми исторических blob Niron-SDO, достижимых из main. Выполнен git-filter-repo с буквальной заменой удалённого слова на cnt, ограниченный затронутым диапазоном main, чтобы сохранить чистые подписанные коммиты и релизный тег. Переписано 35 коммитов. GitHub Actions run 49778191983 успешно опубликовал новую историю с точным force-with-lease; временная ветка удалена. Проверенный head сразу после очистки: 6dcfe677ab98517a5460cb71411560e18dd70005. Дерево текущего кода сохранило SHA d17053ec7c3409835c6f2adeafcc07b59b265e2f. Повторное зеркало с GitHub: 1059 достижимых объектов, ноль буквальных совпадений; другие ветки, тег и другие репозитории не менялись. Переписанные SHA в этом документе обновлены. Старая история в чужих клонах, форках, кэше GitHub или старых бинарных образах не гарантированно удалена; исторические source/HEX пары после буквальной замены могут не воспроизводиться. Это не изменение актуальной грамматики или реализации.


## Обновление: NIR2 и точный смысл ограничений SDO

Реализован отдельный нативный профиль NIR2: frontend 1391 Б, проверка и lowering Crystal 681 Б; NIR1 сохранён. let и var — равнозначные объявления с однократной инициализацией. Остаток % требует ненулевого делителя. << и >> требуют счётчик 0–63; левый сдвиг по модулю 2^64, правый логический. Приоритет: % выше +/−, сдвиги ниже. На закрытых значениях ошибки отклоняются до эмиссии. Для будущих динамических значений — доказательство границ или явный проверяемый Result.

No-Heap — ограниченная память, а не запрет имён контейнеров; безопасная исключительная мутабельность и ограниченная диспетчеризация совместимы с SDO. Один u64 — ограничение seed, не закон. Structured async допустим в принципе при причинных и ресурсных гарантиях. str и синтаксис flow/enum/. — решения языка; отсутствие макросов и блочных комментариев — выбор профиля. panic! не алиас bark err: typed early return сохраняет обязательства владения. unwrap допустим в будущем только при доказанном успехе, иначе match/?/явная ошибка. Result и конкуренция не реализованы в NIR2.

Проверено локально: 2086 source oracle cases, 6298 wire oracle cases, x64, побайтовая сборка GNU as/G0/NAS, офлайн Crystal и генерация ARM64. Нативный ARM64 — CI, не локальный результат. Полного самохостинга ещё нет.


## Обновление 2026-12-16: дальнейшая архитектура и безопасность

Проектные предложения пользователя по NUC, собственному backend, semantic compression, сквозным proofs, capabilities, causal scheduling, replay, ABI, FFI, bounded entropy и карте ASLR/PIE-защит зафиксированы ниже в консолидированном виде. Взаимоисключающие тезисы о безопасности без ASLR сохраняются как исследовательские гипотезы, не нормативные гарантии. Нормативный дизайн: ASLR-совместимый userland по умолчанию после реализации, fixed-base opt-in для обоснованных целей; SEAL дополняет, а не заменяет защиты. Изменения документов не являются реализацией.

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


# Security profiles — native layout, proofs and defense in depth

Status: design policy and implementation backlog (2026-12-16), not a security certification. Existing G0/NAS/U0/U1/P/L/V/T and Crystal fixed-base seed contracts remain supported. The research proposals that SEAL could replace ASLR and that safe Niron eliminates all attacks are recorded below as hypotheses, not accepted guarantees. The default production policy supersedes conflicting drafts.

## 1. Independent properties

- Reproducible build: fixed source, dependency/toolchain versions, target, flags and controlled environment → identical file bytes; fix timestamps, ordering, paths and seeds. Neither fixed runtime addresses nor PIC alone guarantee reproducibility.
- Runtime semantic determinism: same modeled inputs and scheduling constraints → equivalent observations. Raw addresses, physical timings and independent OS events are not automatically reproduced.
- PIC: code does not rely on a fixed load base; PIE: executable loadable at varying bases. Some PIC is relocation-free; some PIC/PIE uses relocations. MMU is not required for PIC: firmware and loaders can place it in physical RAM. Relocation-free code, link-time relocations and runtime relocations are distinct.
- ASLR: OS/loader mitigation for exploitation of memory-corruption and information leaks; ASLR is not a proof of safety. Never disable it globally or force it off for ordinary userland. A fixed-base image may still have ASLR of stack and other mappings.
- Signed code, independently verified properties and runtime hardening are complementary controls. A valid proof can show only claims in an explicit machine model under assumptions; a signature establishes provenance/integrity against a trust policy, not safety. Neither is generally strictly stronger than or a replacement for ASLR.

## 2. Target profile policy

Keep ISA/OS, output format, runtime/security profile and relocation policy separate rather than overload --target. Proposed syntax, not implemented:
- --target=x86_64-linux --profile=userland --layout=pie (default once validated); same for AArch64 Linux.
- --target=x86_64-windows --profile=userland --layout=relocatable (ASLR-compatible PE).
- --profile=embedded: platform-defined layout; fixed or PIC explicitly selected; no-MMU systems may use PIC but cannot assume OS ASLR.
- --profile=rt: deterministic layout only when required by platform/safety case; fixed opt-in and threat model, not required for WCET.
- --profile=seed: retain small legacy fixed-base canonical artifacts; exceptional bootstrap profile, not a production security claim.
- --profile=unikernel: deferred experimental target, fixed or relocatable according to platform; reduced dependencies may reduce attack surface but drivers, network, isolation and firmware still require validation.
Existing fixed-base toolchain artifacts may be preserved for byte-stable bootstrap; ordinary developer-facing versions should ultimately be hardened, especially parsers of untrusted data. No claim that minimal seed has no usable corruption gadgets or no benefit from ASLR. Code size/latency changes must be measured, not fixed 30–50 B estimates.

## 3. Crystal/backend migration plan

| Component | Action |
|---|---|
| G0 minimal, existing NAS/U0/U1/P/L/V/T | Preserve canonical profiles/wire bytes and existing tests; audit and add hardened variants separately as feasible. |
| Crystal D0/D1, direct and static stubs | Introduce explicit relocation/layout policy in Machine IR; inspect absolute immediates, address-bearing literals and branch fixups. Reported x_template/a_template, 0x400000/0x410000 constants are audit leads, not verified here for every path. |
| x86-64 | Use RIP-relative data and relative control transfers when representable; distinguish integer immediates from addresses; range-check displacements and handle far references explicitly. |
| AArch64 | Use PC-relative branches/literals and ADR/ADRP+ADD where valid; bounds/alignment/carry and relocation validation. |
| ELF userland | Add tested ET_DYN/PIE output with appropriate load segments/entry, PT_GNU_STACK where needed, no writable-executable segment; support truly relocation-free static PIE or bounded supported relocations. No claim default shipped before validation. |
| PE userland | Implement/test valid relocation information where needed, DYNAMIC_BASE, NX_COMPAT and high-entropy VA where appropriate; verify Windows loader and process policies. |
| Core V4/V5/V6 | Keep stable resource/region IDs and relative offsets where allowed by each wire contract. Audit real certificate semantics; no assumption that all address arithmetic disappears. |
| SEAL | Hash canonical on-disk bytes plus relevant mapping/relocation descriptors, target, ABI, security policy; verify actual loaded-image relation where necessary. Signature separate. SipHash-64 is not a digital signature. |
| ECHO | Stable logical IDs, relative region offsets, recorded external values; normalize or model raw addresses at FFI boundary rather than omit information needed for replay. |
| NUC | Optional bundle; PIC and relocation support; no requirement to turn ASLR off. |

Acceptance gates: old canonical files unchanged, new images match reference semantics at multiple bases, validated relocation range and bounds, no unsupported relocation silently accepted, RX/RW separated and stack NX when platform supports, reject malformed headers/offsets, differential tests for x64/ARM64 and real Windows ASLR-compatible execution. Inspect with readelf/objdump or PE parser in development, run repeated launches with ASLR enabled and observe bases (not just headers), compare deterministic file bytes across builds. Explicit fixed opt-in recorded in proof/policy. No globally disabling OS protections in testing.

## 4. Defense map

| Family | Measures and Niron policy |
|---|---|
| Layout | ASLR/PIE default for normal userland once available; stack/heap randomization and KASLR are OS mechanisms. Heap-specific free-list hardening (safe linking etc.) not applicable to a heap-free component, but arena metadata, stack buffers and imported allocators still need safety. |
| Control flow | Stack canaries, CFI, Intel CET (IBT/shadow stack), ARM PAC, SafeStack, return-address protection, Windows CFG: retain supported platform hardening and evaluate support in emitter/ABI. Do not blanket-disable merely because source has no raw pointers; returns, compiler bugs, FFI and indirect dispatch remain relevant. CPU support alone does not enable all mitigations; compiler/OS/loader and metadata may be necessary. |
| Execution | NX/DEP, W^X, separate RX/RW mappings, nonexec stack/data, read-only metadata, execute-only if supported; SMEP/SMAP and kernel protections are OS. Code signing and measured/verified launch are separate from mathematical proofs. |
| Bounds | Checked arrays/slices/strings and arithmetic, proof-directed removal of redundant runtime checks; otherwise explicit Result/check, no unchecked indexing. libc FORTIFY applies only when using libc. ASan/TSan/MSan, fuzzers, canaries, ARM MTE and CHERI are valuable for development and defense-in-depth; absence of raw source pointers does not by itself establish machine memory safety. |
| Types | Linear ownership, path-sensitive initialization, session/capability types, refinement predicates, non-null by construction as appropriate; Erasure removes proven metadata but does not itself prevent type confusion. Unrestricted dependent types not a current priority. |
| Isolation | OS process isolation, seccomp/landlock/pledge as available, least privilege and FFI sandbox. scope/spawn do not imply process separation. KPTI/microkernels are platform choices, unikernel target experimental. |
| Speculation | Retpoline, IBRS, STIBP, LFENCE and hardware mitigations depend on architecture/OS/compiler. Safe code may still have secret-dependent branches/addresses, speculation leaks, timing/cache channels; no blanket claim Spectre v1/v2/v4 or other variants impossible. Constant-time profile and side-channel threat model are separate work. |
| Integrity | Independent checker verifies explicit claims about machine code; digital signature with authenticated keys and policy, build provenance and reproducibility mitigate supply-chain risks but do not prevent all malicious signed code, compromised keys or proof-checker bugs. Do not execute untrusted payload solely because its checksum matches. |

## 5. Threat classes and conditions

These are intended properties, not achievements of current NIR2/seed. No comparative scores of 15/15 vs Rust/Go and no blanket claim of exploit impossibility.
- Use-after-free, double-free, dangling references: require sound lifetime/linear ownership, aliasing and allocation model; arena reuse also checked.
- Heap/stack/arena buffer overflow: No-Heap removes general heap allocator, not out-of-bounds writes. Static bounds or checked access and backend integrity needed.
- Uninitialized use: path-sensitive definite initialization across joins/loops; whole backend preserves.
- Type confusion: sound type representation, validated FFI/serialization and machine lowering.
- Data races: exclusive mutable access, safe synchronization and memory model, including cross-thread/device/FFI behavior.
- Stack exhaustion: bounded call depth, frame/recursion/interrupt/OS stack assumptions; compiled budget verifies only modeled resources.
- OOM: proven program-owned memory upper bound assumes platform supplies reserved resources; OS launch/allocation, external services and physical failure can still fail.
- Deadlock: bounded channels/structured scope do not rule out cyclic waits; requires separate liveness/order proof.
- Leaking children: scoped lifetime, bounded termination/cancellation and explicit join; a nonterminating child may block scope.
- Null: no implicit null in safe interfaces; explicit optional values and FFI check.
- Unhandled errors: linear Result on all reachable paths where supported, not logic correctness or guaranteed handling of external termination.
- Integer overflow: specify semantics separately per operation.
- External/kernel/hardware/side channels/fault injection: outside language-only guarantees; proof checker and signatures do not detect runtime physical faults by default; replay is not fault protection.

## 6. Arithmetic

Preserve NIR1/NIR2 closed existing behavior, including the NIR2 specific contracts (% divisor nonzero, shifts 0–63 and left shift truncates). Current bootstrap wrapping arithmetic is not silently changed. Future safe general surface proposal: strict +, -, * and division/shift only with proven domain/range, otherwise explicitly checked Result; explicit wrapping_add/sub/mul (and wrapping shifts with defined semantics), saturating operations only when requested. Overflow policy in typed IR/wire version, no accidental CPU behavior. Signed overflow, rounding, integer conversion and address extent calculations need distinct contracts. Distinguish intentional modular computation from size/offset overflow. Test boundary cases, differential oracle and checker; no claim runtime checks are universally unnecessary.

## 7. Research hypothesis preserved from submitted design

A separate restricted, closed-world, verified image might deliberately choose a deterministic fixed layout; proposed SEAL + signed execution + capability memory could reduce reliance on randomized address layout for *specific proven memory/control safety properties*. Evaluate against explicit threat assumptions, proof scope, verified linking/loading, FFI and toolchain trust, hardware behavior, and measured cost. FFI can instead be an isolated process/capability boundary; trusted compiler/runtime checker also requires hardening and audit. Fixed layout can simplify certain embedded/WCET analyses but neither implies deterministic execution nor is needed for reproducible builds, hot swap or distributed determinism. Logical offsets/tokens preferable to exposed addresses. Causal scheduling, replay, bounded concurrency, proofs, ABI and network protocols should remain ASLR-compatible; no capability can be manufactured from arbitrary integer/address.
Rejected as normative: "safe Niron does not need ASLR", "SEAL strictly stronger than ASLR", "all 15 attack classes eliminated", "stack canaries/CFI/MTE/sanitizers never necessary", "PIC impossible without MMU", "all FFI and toolchain certified by proof", "bounded entropy mitigates Spectre/fault injection". Retain as research discussion only. General userland policy: **proofs and capabilities complement, not replace, platform hardening; ASLR-compatible output by default, explicit fixed-base for justified special deployments.**

References: [Microsoft exploit protection](https://learn.microsoft.com/en-us/defender-endpoint/exploit-protection-reference), [Microsoft buffer overruns](https://learn.microsoft.com/en-us/windows/win32/SecBP/avoiding-buffer-overruns), [PE format](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format), [Linux Spectre mitigations](https://docs.kernel.org/6.12/admin-guide/hw-vuln/spectre.html), [CompCert](https://compcert.org/doc/), [CHERI](https://www.cl.cam.ac.uk/research/security/ctsrd/cheri/).

