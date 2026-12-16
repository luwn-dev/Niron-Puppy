# Native Windows NAS host (U0)

The PE32+ host adapter reuses the x86-64 NiCE-Fusion U0 kernel, with Windows Kernel32 imports instead of Linux system calls. No C runtime, heap allocation, WSL or Linux VM. Supported host: Windows x86-64; target encoding remains the existing NAS x86-64/AArch64 subset. The five modes 0, 1, 2, 3 and a retain the same binary stdout, exit codes, grammar and 64 KiB / 256-label limits. Use cmd.exe binary redirection, not a text PowerShell pipeline. The executable accepts one ASCII mode argument, optionally quoted, and no additional arguments.

PE fixed base, RX code, RW imports, explicit stack reservation and guard probing; no ASLR relocation table or unwind info yet. The initial WinAPI boundary recognizes normal pipe EOF, retries short writes in the kernel, maps API errors to status 1, and rejects invalid input with 2 or capacity overflow with 3. Outputs are provisional until status 0.

The source generator changes only the host entry/I/O/exit boundary of U0. GNU as and Python are independent developer/audit tools; Windows G0 materializes the canonical PE without them. The canonical image is 9216 B, SHA-256 `a444df20b93815223af219db4f16d386aa98574b05aaa6cc6717e7fe4117bf1f`. Native Windows Server 2022 CI passed 1045 exact differential scenarios; Windows 10 is not separately tested. The canonical byte representation can also be reproduced in NAS0 mode; it is not a new symbolic NAS0 source. Windows-native differential CI compares status and bytes against the Linux U0 oracle. This host port does not yet include P0–P2, L0/L1 or Crystal; they require a separate seekable-file/platform adapter.

```bat
g0.exe < host\windows\x86_64-windows.hex > nas-u0.exe
nas-u0.exe 0 < host\windows\x86_64-windows.hex > rebuilt.exe
fc /b nas-u0.exe rebuilt.exe
nas-u0.exe a < examples\memory42-x64.nas3 > machine.bin
```
