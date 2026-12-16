# Experimental typed source frontend

Native Linux x86-64 host; target-neutral output. 1236-byte ELF, SHA-256
`324337c14dd7e3793fd6be77b02e6c19964506949f448f5d8f06c983f2ab0409`.
Fixed 40960-byte explicit stack frame plus at most 32 bytes return addresses.
No heap, recursion, libc or compiler runtime. Canonical HEX, NAS0 (128
symbolic relative fixups), independent assembler audit.

```niron
flow main() -> u64 pure {
    var x: u64 = 20;
    var y: u64 = x + 2;
    yield x + y;
}
```

This separate profile supports zero or more single-initialization local
u64 declarations and one final yield. Unlike S0, it emits a versioned,
target-neutral typed stream with explicit local binding and load operations.
No variable reassignment, nested scopes, loops, calls, parameters, other
types, input or effects. All computations are closed and pure. The future
language's mutable variables and ownership/type system are not implemented.

```
program = "flow" "main" "(" ")" "->" "u64" "pure" "{"
          { "var" name ":" "u64" "=" expression ";" }
          "yield" expression ";" "}" EOF
expression = atom { ("+" | "-") atom }
atom = decimal | name
name = ASCII_letter_or_underscore { ASCII_letter_or_digit_or_underscore }
decimal = digit { digit }
```

ASCII case-sensitive, whitespace 09–0D/20 and // LF comments between
tokens. Literals fit u64; arithmetic wraps modulo 2^64, left-associative.
Names 1–31 bytes; at most 64 locals, no duplicate, self or forward
reference. Grammar words flow/main/u64/pure/var/yield are reserved.
Input <=4096 bytes; staged wire output <=32768 bytes. Static symbol table
stores source offsets/pointers and lengths only within the trusted compiler.
Binding IDs are declaration ordinals; no identifiers or pointers in output.
Syntax/malformed operands status 2; capacity status 3; I/O status 1;
0 success. No output before complete successful parse. Discard output on
any I/O failure; default SIGPIPE may terminate instead of exit 1.

See [typed IR contract and independent native checker](../../crystal/typed_ir/README.md).
The checker folds this restricted closed program to a D1 constant result,
not a general runtime-variable backend.

```sh
./g0 < frontend/typed/x86_64-linux.hex > frontend-typed
./g0 < crystal/typed_ir/x86_64-linux.hex > lower-typed
chmod +x frontend-typed lower-typed
./frontend-typed < examples/typed42.nir > example.typed
./lower-typed x < example.typed > example.ir
sh frontend/typed/compile.sh x ./g0 examples/typed42.nir app
./app
echo $?
```

The whole offline driver uses native G0, typed frontend/checker, D1,
E0, P2/P1/L1/L0, B0 and streaming ELF, shell/file utilities only.
All stages must succeed before rename; the existing executable survives
rejected source. Target a cross-generates ARM64 Linux. Native frontend
host remains x64 Linux. S0 and independent fused seeds are unchanged.
This is not self-hosting or a general SDO proof.

Audit: `python3 tests/test_typed_frontend.py --output /tmp/typed-audit`.
1554 source and 5242 wire oracle checks; G0/NAS0/GNU as exact images;
x64 runtime; D1 + packer and full binder repeatability and failure
preservation. ARM images are generated and included in native CI.

The separate [NIR2 source profile](../typed_v2/README.md) adds declaration aliases and checked remainder/shifts without changing NIR1.
