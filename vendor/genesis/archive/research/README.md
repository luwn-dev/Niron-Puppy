# Archived NAS experiments

Source snapshots of experiments that were tested but not selected as
default implementations. The names in comments follow the current
NiCE terminology. The original commits and measurements remain
unchanged in Git history.

| Profile | Measured ELF | Result |
|---|---:|---|
| [NiCE-13](nice/planes/x86_64-linux.S) | 3806 B | Split payload/category planes; more code than F1-C |
| [NiCE-E](nice/escape/x86_64-linux.S) | 3642 B | Prefix escape code; no consistent benefit |
| [Direct](dispatch/direct.S) | 3640 B | Load each F1 record once |
| [String](dispatch/string.S) | 3635 B | LODSW; one byte smaller |
| [Sign](dispatch/sign.S) | 3642 B | Sign flag; no stable speed benefit |

Original CI runs: [NiCE](https://github.com/LuwnFM/Niron-Genesis/actions/runs/46375351233),
[dispatch](https://github.com/LuwnFM/Niron-Genesis/actions/runs/46379474080).
These snapshots are audit sources, not canonical production HEX images.
See [NiCE measurements](../../docs/NICE.md) and [dispatch](F1_DISPATCH.md).
