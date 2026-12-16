# Puppy C bootstrap dialect (proposed, not implemented)

Puppy Seed supports only the subset required to compile Puppy Core; document constructs with acceptance tests before calling it implemented. Core grows toward freestanding C90: integral types, pointers, arrays, functions, structures, control flow, static/global initialization, declarations and expressions. Extended adds C99 features required for actual downstream source. C11 `_Static_assert` is an explicit extension, not C99.

VLA, complex, wide characters, compound literals, designated initializers and flexible arrays may be explicitly rejected in the early profile; promote them when the selected toolchain requires them. The compiler itself uses fixed checked arenas; this does not forbid heap or raw pointers in hosted output. Unsupported constructs get an explicit diagnostic (e.g. E-C-VLA). Do not silently drop attributes, `typeof`, or inline assembly affecting behavior. Document integer arithmetic according to C; unsigned wraps, signed wrap only in an explicit documented compatibility mode. LP64 Linux and LLP64 Windows are distinct target ABIs.

Outputs are deterministic within fixed version, target and normalized input. Establish parser/macro/input/arena budgets and I/O/error contracts before adding capabilities. No claim of full C conformance, SDO proofs or GCC compatibility until measured against actual sources.
