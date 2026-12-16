# Crystal Fold R0 — native compile-time evaluation

481-byte Linux x86-64 executable, 65568-byte explicit frame + 8-byte
return address, no heap. Maximum 8192 live compile-time u64 values.
G0/NAS0 canonical reproduction, independent .S audit. SHA-256:
65f26a405348003994d77f9b606d17b2fbb97e2dd14a87a1973a7d35c4bfbd24.

Consumes the exact closed, pure D0/D1 binary u64 expression format and
evaluates all operations modulo 2^64 in operand order. Rejects unknown
operations, underflow, unfinished or trailing input, and compiler capacity
overflow. On success emits a 19-byte canonical D1 request: target, zero
explicit runtime operand-stack budget, constant opcode, result u64, end.
The input budget bounds the emitted program, not the evaluator's workspace:
the folded program needs zero operand-stack bytes and therefore fits
any original budget. The unfurled D1 program need not fit that budget.
This pass must precede D1 lowering when used. Compiler budget is separate.
No output on syntax/capacity errors, I/O errors may leave a prefix.
Exit 0 success, 1 I/O, 2 invalid, 3 capacity.

The final D1 payload is a load of the result into the return register
and RET, with no expression, proof, operation stack or metadata at runtime.
19+23 becomes 6 machine bytes on x64 or 8 on AArch64. This is SEC R0 only
for a closed effect-free u64 subset; it does not replace the R1/R2/R3
research oracle. No unsafe assumptions about external effects or gradients.
