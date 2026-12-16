# Chains and trust boundary

Current Linux x86-64 native smoke chain: independently materialized G0 → Unified NAS → P0/P1/P2 + L1/L0 → exit-42 executable. G0 and NAS reproduce their canonical images; this is not C compiler self-hosting.

Planned independent Puppy: G0 → NAS/Fusion → Puppy Seed → Puppy Core (self-hosting) → Puppy Extended/Bridge → TCC (or an explicitly justified intermediate compiler) → dated GCC toolchain stages. Exact dependencies and versions remain to be established.

Separate Niron-language chain: G0 → NAS/Fused → Crystal → Niron. Crystal and SDO core are imported as optional references, not required dependencies. No claim that V4/V5/V6 certify arbitrary C output.

Linux x86-64 is the current smoke host; ARM64 and Windows seed/typed encoder sources do not constitute full native C bootstrap chains. Prefer PIE/ASLR for ordinary userland targets and document fixed-base experimental seed exceptions.
