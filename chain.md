# Chains and trust boundary

Current Linux x86-64 native smoke chain: independently materialized G0 → Unified NAS → P0/P1/P2 + L1/L0 → exit-42 executable. G0 and NAS reproduce their canonical images; this is not C compiler self-hosting.

[Independent Puppy](docs/NATIVE.md) builds Rung and Pilot through G0 and Unified NAS. Pilot builds Core A, then Core rebuilds itself through B and C. Its preprocessor produces the input for D. The driver compares B, C and D.

[Hosted TinyCC](docs/TINYCC.md) uses Core D to build a translator for the pinned TinyCC 0.9.27 source. Puppy pp and this translator produce assembly. Puppy image writes TinyCC A as an ELF with its own entry point and imports for the system loader to resolve. A builds B, B builds C and C builds D. The compiler, object and runtime archive must each match across B, C and D.

[Hosted GCC](docs/GCC.md) starts with TinyCC D. It builds GNU binutils 2.40, then GCC 4.0.4 for C. GCC A builds B and B builds C. The driver requires matching compiler, preprocessor, linker helper, startup objects and libgcc.a. GCC C builds static musl and a static Puppy Core. The final check reproduces the original Core D and bridge tools. Shell utilities, make, glibc and its development files remain host inputs.

Separate Niron-language chain: G0 → NAS/Fused → Crystal → Niron. Crystal and SDO core are imported as optional references, not required dependencies. No claim that V4/V5/V6 certify arbitrary C output.

Linux x86-64 is the current smoke host; ARM64 and Windows seed/typed encoder sources do not constitute full native C bootstrap chains. Prefer PIE/ASLR for ordinary userland targets and document fixed-base experimental seed exceptions.

