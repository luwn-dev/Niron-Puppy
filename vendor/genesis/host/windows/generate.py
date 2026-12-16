"""Generate the PE host source from the current shared x86-64 U0 kernel.

Developer/audit tool only. The released canonical HEX is materialized by G0.
The exact substitutions fail closed if the Linux host boundaries change.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def generate():
    src = (ROOT / "fusion/direct/x86_64-linux.S").read_text()
    start = src.index("    xor edx,edx\n    cmp ecx,97\n")
    end = src.rindex("\nend:")
    kernel = src[start:end]
    assert kernel.count("\n    syscall\n") == 3
    for old, new in (
        ("    sub rsp,139328\n", """    # Probe stack sequentially before reserving the fixed NAS frame.
    mov rax,rsp
    lea r11,[rsp-139328]
win_probe:
    sub rax,4096
    cmp rax,r11
    jbe win_probe_last
    test byte ptr [rax],0
    jmp win_probe
win_probe_last:
    test byte ptr [r11],0
    mov rsp,r11
"""),
        ("    syscall\n    cmp eax,-4\n    je read_more", "    call win_read\n    cmp eax,-4\n    je read_more"),
        ("    syscall\n    cmp eax,-4\n    je write_more", "    call win_write\n    cmp eax,-4\n    je write_more"),
        ("    mov al,60\n    syscall", "    mov al,60\n    jmp win_exit"),
    ):
        assert kernel.count(old) == 1, old
        kernel = kernel.replace(old, new)
    assert "\n    syscall\n" not in kernel
    return (HERE / "pe-header.S.in").read_text() + kernel + "\n" + (HERE / "pe-footer.S.in").read_text()


if __name__ == "__main__":
    sys.stdout.write(generate())
