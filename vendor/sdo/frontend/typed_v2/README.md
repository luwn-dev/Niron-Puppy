# Typed source — operator profile (NIR2)

A separate native x64 Linux frontend, 1391-byte ELF; SHA-256
`f1c9844c8a2ed0f6029903ec15e42bf2b817bc4bd4aff6a93491f43fb668f5bd`.
Fixed 40960-byte explicit stack frame plus at most 64 bytes of nested
return addresses and saved operator registers. No heap, recursion or libc.
Canonical HEX/NAS0 (150 relative fixups), independent assembler audit.

This extends the [NIR1 source profile](../typed/README.md), never its wire
format or canonical bytes. The local declaration keywords `let` and `var`
are exact synonyms in this single-initialization experimental subset.
All NIR1 input, identifier and local-count limits apply; `let` is newly reserved.

```niron
flow main() -> u64 pure {
    let x: u64 = 20;
    var y: u64 = 3;
    yield x + 7 % y << 1;
}
```

Expression precedence (highest to lowest): atom, %, +/-, <</>>.
Each level associates left-to-right. Shift tokens must be contiguous.
Parenthesized expressions, multiplication, runtime values, reassignment
and other program forms are still not implemented in this seed.
Those limitations are not prohibitions of SDO.

The parser stages a typed stream before output. The [NIR2 native
checker/folder](../../crystal/typed_ir_v2/README.md) independently rejects
zero divisors and counts outside 0..63 before publishing D1 IR. Arithmetic
wraps modulo 2^64; logical right shift zero-fills. No target-dependent
hardware masking of shift counts. Arithmetic domain failures exit 2 at
the checker; the shell driver preserves the existing executable.

```sh
sh frontend/typed_v2/compile.sh x ./g0 examples/typed_v2_42.nir app
./app
echo $?
```

Returns 42. Target a cross-generates ARM64 Linux. The full offline
Crystal path is unchanged after the adapter. Old NIR1 frontend/adapter
remain available, as do S0 and the fused seeds. See
[language design decisions](../../docs/LANGUAGE_PROFILE.md).

Audit: `python3 tests/test_typed_frontend_v2.py --output /tmp/typed-v2`.
Independent exact source/wire oracle, G0/NAS0/assembler parity, x64 runtime,
exact declaration alias, wire version rejection, full binder repeatability
and preservation after source or arithmetic failure. ARM64 native execution
is scheduled in CI, not a local ARM host test.
