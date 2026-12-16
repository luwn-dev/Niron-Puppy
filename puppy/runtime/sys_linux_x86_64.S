/* puppy/runtime/sys_linux_x86_64.S — puppy_syscall(n, a, b, c) for SysV AMD64.
 *
 * Apache-2.0 (Niron-Puppy). Development-profile implementation; the bootstrap
 * profile replaces it with a NAS source built by the Genesis toolchain.
 * Input registers: rdi=n, rsi=a, rdx=b, rcx=c. Linux syscall ABI: rax, rdi,
 * rsi, rdx. Result in rax (negative errno on failure).
 */
.text
.globl puppy_syscall
.type puppy_syscall, @function
puppy_syscall:
    mov %rdi, %rax
    mov %rsi, %rdi
    mov %rdx, %rsi
    mov %rcx, %rdx
    syscall
    ret
.size puppy_syscall, .-puppy_syscall

/* Mark the stack as non-executable for the linker. */
.section .note.GNU-stack,"",@progbits
