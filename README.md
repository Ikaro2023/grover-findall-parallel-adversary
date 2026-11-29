# Parallel Adversary Lower Bounds and Spec Bridge for `GroverFindAll` (Research Artifact `v0.1.0`)

**Author:** Robert Kadlec (Masaryk University, Brno, Czech Republic; `kadlecr@mail.muni.cz`; ORCID: `0009-0003-9245-8130`)  
**Status:** Preliminary formal & numerical research artifact (`v0.1.0`, accompanying future standalone Paper 09 — NOT yet a finished journal manuscript).  
**AI Provenance:** Purely AI-generated research directed and supervised by Robert Kadlec, who assumes full scholarly responsibility for all reported results.

## Highlights
- **Tier A (`T2QuantumExt/FindAllRelCostBridge.lean`, Lean 4.35.0):** 6/6 theorems verified across five Lean checkers (`lean`, `leanchecker`, `con-leche --verified`, `con-ron --verified`, `nanoda_bin`) with zero `sorry` and standard axioms only, bridging the `GroverFindAll` adversary framework directly to DeepMind's frozen `QuantumComputation.Specs` contract.
- **Tier C (`parallel_adversary_analysis.py`, `parallel_adversary_results.json`):** 256-bit `mpmath`/Arb Bose–Mesner parallel dimerized Johnson-scheme adversary analysis establishing the numerical ceiling `r >= 0.0262688...` (`<= 2.648627x` speedup over `GR0` at cell `(1024, 512)`), narrowing the gap to our verified `v1.1.3` 14-filter protocol (`2.599x`) to under `1.9%`.
- **Cross-model audits:** Includes verbatim Wave 2 Claude and Codex audit notes (`AUDIT_CLAUDE_T1_T2_T6.md`, `AUDIT_CODEX_TRACK_D_WAVE2.md`).

## License
Apache License, Version 2.0 (see `LICENSE`).


## Permanent Zenodo Archive

- **Zenodo Record (v0.1.0):** [https://zenodo.org/records/24646395](https://zenodo.org/records/24646395) (Version DOI: `10.5281/zenodo.24646395`)
- **Concept DOI (All versions):** `https://doi.org/10.5281/zenodo.24646394`
