# Wave 3B Cross-Model Audit — Tracks T1, T2, T6

**Auditor:** Anthropic Claude Opus 5.5 (`claude-opus-5-5`) · **Date:** 2026-11-28 · **Mode:** read-only. `author != auditor`: T1 = Gemini, T2/T6 = Codex.

**Ground rules observed.**
- No file outside `audits\` was modified, and `lean.exe`/`leanchecker.exe` were not invoked.
- All Python ran with `python -B` and `flint.ctx.threads = 1`.
- Patch checks (`git apply --check`) were run on temp copies only.
- Audit scripts are in `audits\scripts_claude\`:
  - `sha_and_receipts_check.py`: on-disk SHA-256 vs Wave 2 receipts, the T2 inventory, the T6 manifest and the dependency layer.
  - `replay_gr0_readonly.py`: GR0 Arb replay with no writes, plus every T2 cell constant.
  - `t6_independent_numeric.py`: independent T6 numerics; does not import T6 code.
  - `t1_p1_parser_audit.py`, `t1_p3_04ab_check.py`, `run_t1_p4_tests.py`: T1 checks.

---

## 0. Executive verdicts

| Track | Verdict | BLOCKING | MODERATE | MINOR |
|---|---|---:|---:|---:|
| **T1** (Gemini, audit closure) | **PASS_WITH_CAVEATS overall; Deliverable 6 = FAIL** | 1 | 7 | 14 |
| **T2** (Codex, FindAll LB / THC / Level 1, Lean 4.35.0) | **PASS_WITH_CAVEATS** | 0 | 1 | 7 |
| **T6** (Codex, post-RH S₃ Hecke frontier, Lean 4.33.1) | **PASS_WITH_CAVEATS** | 0 | 1 | 5 |

**Headline results.**
- Every on-disk digest matches its receipt (`TOTAL_MISMATCHES 0`):
  - T1: 1 source.
  - T6: 5 sources, and all 31 entries of `SHA256SUMS.txt`.
  - T2: 29 sources, 29 `.olean`s and 29 logs against `inventory.json`; 29/29 leanchecker `.olean` digests; 4/4 Wave 2 endpoint sources.
- The two T2 headline theorems faithfully instantiate the frozen DeepMind FindAll specification. I found no spec mismatch, no vacuous hypothesis and no redefined cost or correctness predicate.
- Every T2 numeric constant reproduces in 256-bit Arb.
- The T6 mathematics is correct, including the ramified conductor-23 weight 2·log 23 for every k ≥ 1. The numeric receipt reproduces independently.
- The one BLOCKING item is T1 Deliverable 6. The patched P4 pipeline asserts a certificate digest that the patch itself invalidates.

---

## 1. Wave 2 receipts: independent re-verification

`WAVE2_MASTER_SUMMARY.json`: `GRAND_ALL_PASSED = true`. 11 modules on 4.33.1 (144 targets); T2 on 4.35.0 is 29/29 static+SHA clean, 121/121 live axiom queries parsed and clean, 29/29 leanchecker, and 4/4 endpoints passed all five checkers.

| Module | Disk source SHA = receipt = master | 5/5 | Targets parsed | Axioms |
|---|---|---|---|---|
| T1 `LocalClusterZModBridge` | `390a753c…c3e5` ✔ | ✔ | 14/14 (9 wrapped) | `{propext, Classical.choice, Quot.sound}` |
| T6 `PostRHNonAbelianFrontier` | `8b7082c6…a214ea22` ✔ | ✔ | 19/19 (3 wrapped) | same |
| T6 `T6Growth` / `T6Coefficients` / `T6LocalEuler` / `T6Rankin` | `7c3f6e77…` / `a02e1490…` / `5ea665fa…` / `02379cdf…` ✔ | ✔ | 1 / 18 / 6 / 12 | same (`etaRow_stable` ⊂ `{propext, Quot.sound}`) |
| T2 endpoints `THCAlphaLowerBound`, `AltN0Level1`, `JohnsonFindAll`, `GroverFindAllLowerBound` | ✔ (4/4) | ✔ | 4 / 2 / 12 / 8 | nanoda prints `[Classical.choice, Quot.sound, propext]` |

For the four T2 endpoints, the freshly rebuilt Wave 2 `.olean` digest equals the track inventory digest, so the build is deterministic.

**W2-1 · MINOR (all six 4.33.1 modules: T1 and the five T6 modules).** In every 4.33.1 receipt, `nanoda_bin.stdout` reads `Checked N declarations with no typechecker errors, 1 pretty printer errors: ["Unable to print axioms"]`. For these modules nanoda's independent axiom-set report was therefore never produced. Axiom safety rests on two things: the parsed Lean `#print axioms`, and nanoda's `unpermitted_axiom_hard_error` flag, whose behaviour after a pretty-printer failure is not evidenced. The T2 runs (4.35.0) print the set correctly.
- *Remediation:* rerun nanoda on the 4.33.1 exports with a config that enables axiom pretty-printing (e.g. `pp_declars`/`pp_to_stdout`), or record the `axioms_printed` field. Do not count `exit=0` alone as the axiom check.

**W2-2 · informational (T2).** Wave 2 re-elaborated only the four T2 endpoints, on top of the track's 25 intermediate `.olean`s (`run_wave2_verify5.py:307-314`). Kernel coverage is still complete: leanchecker ran on all 29 modules, and `lean4export` of the endpoint targets exports the transitive closure, including `Track2Grover.*` and `QuantumComputation.*`, to con-leche/con-ron/nanoda (46,284 to 48,247 declarations for `GroverFindAllLowerBound`). No action needed.

---

## 2. Track T2 (Codex): GroverFindAll Theorems A and B, THC, AltN0Level1

### 2.1 Specification fidelity against the frozen DeepMind spec (highest priority)

**Frozen sources.**
- `formal-quantum-computation/QuantumComputationSpecs/Algorithms/Grover.lean`, SHA `ded7270e…2420`.
- `Primitives/THCFactorization.lean`, SHA `e80a96f3…63f2`.

`diff -rq` of `QuantumComputation/` and `QuantumComputationSpecs/` between `formal-quantum-computation` and `work_repo` (the tree T2 builds against) is **empty**. Both trees are at commit `489edc70…` with a clean working tree. T2_REPORT's claim that the working copy matches "byte for byte" is **verified**.

**Object-by-object comparison.** The T2 side comes from `work_repo/Track2Grover/LowerAccounts.lean`, `LowerActual.lean` and `LowerSeed.lean`, plus `T2Quantum/FiberCircuit.lean`.

| Frozen object (`Grover.lean`) | T2 object | Match |
|---|---|---|
| `groverFindAllCircuit n m k : OracleDynamicCircuit (Unitary (2^q)) Var q ((n+1)*m)` (l.199) | `Lower.Circuit n m w := OracleDynamicCircuit (Unitary (2^w)) Grover.Var w ((n+1)*m)`, **universally quantified** over `w` and `C` | ✔ (strictly more general) |
| `groverFindAllProgram … := qset ;; (circuit).compile QProg.qAssign oracle` (l.206-208) | `Lower.program C S := qset ;; C.compile QProg.qAssign (groverParallelMarkingOracle m S)` | ✔ definitional |
| `groverFindAll_correctness`: `⦃⊤⦄ prog ⦃fun σ ↦ ⌜decodeTargets n k (σ res) = S⌝⦄` for all `S ∈ groverTargetSets n k` (l.213-219) | `Fiber.CorrectAll C k` (`FiberCircuit.lean:113-115`): identical triple and quantifier | ✔ verbatim |
| Cost `CostModel.ofEmbeddedOracle (groverParallelMarkingOracle m S)` | same constant, used in `Actual.mean` and `AvgBound` | ✔ |
| `AvgOracleCostBound k costModel prog bound` (l.96-101) | `Lower.AvgBound C k q := AvgOracleCostBound k (…) (program C) q` | ✔ definitional |
| `groverFindAll_rel_cost`: `∃ n₀, ∀ n ≥ n₀, k ≤ 2^n → AvgOracleCostBound … (relCost * vanillaFindAllCost n m k)` (l.227-233) | `cost : ∀ᶠ n in atTop, AvgBound (C n) k (R * vanillaFindAllCost n m k)`, with `R : ℝ` (covers the `ℚ≥0` cast) | ✔ equivalent |
| `vanillaFindAllCost`, `groverHarmonicSqrtSum`, `groverTargetSets`, `decodeTargets` | imported unchanged | ✔ |

**Theorem A**: `T2Quantum.FindAll.actual_expected_rounds` (`GroverFindAllLowerBound.lean:19-21`):
```lean
theorem actual_expected_rounds {n m k w : ℕ} {C : Circuit n m w} (hm : 0 < m)
    (hk : 0 < k) (hkN : k < 2^n) (cor : Fiber.CorrectAll C k) (σ : Store Grover.Var) :
    ENNReal.ofReal (fiberBound n m k) ≤ Actual.mean C k σ
```
- `fiberBound n m k = c·(1−1/D)/(2·arcsin √(min(m/D,1)))`, with `D = 2^n−k+1` and `c = π/4+1/2` (`FiberAsymptotics.lean:10-12`, `LowerAnalysis.lean:10`).
- `Actual.mean C k σ` is the uniform average over `groverTargetSets n k` of the frozen `expectedCost … (program C S) (seed w σ)`, valued in `ℝ≥0∞`. `seed w σ` is a normalized CQ state with one common, target-independent classical store σ; `qset` resets the quantum part (`seed_reset`).

**Theorem B**: `T2Quantum.Johnson.actual_expected_rounds` (`JohnsonFindAll.lean:46-48`):
```lean
theorem actual_expected_rounds {n k m w : ℕ} (hm : 0<m) (hk : 0<k) (hN : k < 2^n)
    {C : Circuit n m w} (hc : Fiber.CorrectAll C k) (σ : Store Grover.Var) :
    ENNReal.ofReal (finiteBound (2^n) (min k (2^n-k)) m) ≤ Actual.mean C k σ
```

**Edge-case checklist.** Every item passed.

| Item | Finding |
|---|---|
| `0 < k < 2^n` | Required. The exclusion `k = 2^n` is necessary: the target set is then forced and the cost can be 0. Asymptotic corollaries obtain it eventually via `eventually_ge_atTop k`. |
| `m > 0` | Required, and matches the meaningful range of the spec grid. |
| `hn : 1 ≤ n` (frozen) | Not needed by T2, so T2 is more general. |
| Dense half `2k > N` | Handled by `all_adversary` through `adversary_of_complement` and `κ = min(k, N−k)`. `finiteBound_complement_form` (`JohnsonComplement.lean:50-51`) proves the literal k-term sum equals the κ-term sum; the extra dense terms vanish because Lean's total `√(negative) = 0` and `x/0 = 0`. This is honest and disclosed (T2_REPORT l.21-23). `choose N κ = choose N k`, so the displayed formula is correct. |
| Infinite expected cost | Lives in `ℝ≥0∞`. `fiber_sum_lower` handles the case `∑ = ∞` (`FiberCircuit.lean:279-280`), and so does `Actual.mean_lower_bound`. |
| Adaptive measurements and nested loops | Uses the frozen `interp` semantics. It passes to `build (cut i C)` finite trees and the cofinal `Fuel.cofinal` limit (`FiberCircuit.lean:294-341`); measurement nodes are summed exactly. Correctness is total: `correct_output_mass` derives `out.trace = Δ.trace` from the triple. |
| Common initial store | One σ for all S. A lower bound for every σ is at least as strong as the frozen `CostBound`, which T2 instantiates at `seed w σ` in `finite` (l.45). |
| Hidden axioms or sorry | The frozen `Grover.lean` contains `sorry` definitions, but T2 uses only sorry-free constants. The census shows no `sorryAx` in any of the 121 theorems, and nanoda prints only the three standard axioms. |
| Vacuity | `CorrectAll` is literally the frozen correctness predicate, so the bound is exactly as strong as the spec. T2 does not exhibit a correct FindAll circuit, but none is needed for a lower bound. |

### 2.2 Arithmetic: independently reproduced (`replay_gr0_readonly.py`, 256-bit Arb, threads = 1)

| Claim (T2_REPORT / Lean) | Independent value | Status |
|---|---|---|
| A: coefficient of √N `0.02008434` (`cell_1024_512_actual`) | (π/8+1/4)/32 = 0.0200843463… | ✔ rounded down |
| A: `r ≥ 0.01867580` (`cell_1024_512_relative`) | (π/8+1/4)/(π/4·H₁/₂(512)) = 0.0186758076…, with H₁/₂(512) = 43.81657297751… | ✔ |
| A: `≥ 20` rounds at n = 20 (`cell_1024_512_at_twenty`) | fiberBound(20,1024,512) = 20.5579899744 (D = 1048065 ✔) | ✔ |
| B: coefficient `0.02139481` | H₁/₂(512)/2048 = 0.0213948110… | ✔ |
| B: `r ≥ 0.01989436` (`cell_1024_512_rational`) | 2/(π√1024) = 1/(16π) = 0.0198943679… | ✔ |
| B: speedup ≤ 3.4973 vs GR0 | 0.069576278321986768/0.01989436 = 3.49728658…; × 16π = 3.49728520… | ✔ |
| GR0 cap-4 upper endpoint < `69576278321986768/10^18` | hi = 0.0695762783219867673387945685698566… ± 8.2e-43; margin 6.61e-19 | ✔ reproduced exactly; matches `receipts/GR0.json` and the archived ball |

Evaluator SHA `f80f2d52…0b2a` and archived JSON SHA `aec36820…27ca` both match `GR0.json`.

**Plausibility.** B ~ H₁/₂(k)·√N/(2m) is the sequential Las Vegas adversary bound divided by m. It is weaker than the conjectural Θ(√(Nk/m)) and therefore consistent with it. A ~ (π/8+1/4)√(N/m) is below the exact Grover π/4·√(N/m) at k = 1. No red flags.

### 2.3 THC and Level 1

**`T2Quantum.THC.rayleigh_span_le_alpha`** (`THCAlphaLowerBound.lean:87-93`). Given `IsQubitizedBlockEncodingUnitary α (H − c•1) U` and unit `v, w` fixed by the zero-ancilla projector, it proves `‖⟨v,Hv⟩ − ⟨w,Hw⟩‖/2 ≤ α`. The hypothesis is the frozen definition verbatim (`THCFactorization.lean:96-100`), and the proof is sound (contraction plus triangle inequality).

**`qpeWalkSteps_mono`** (l.113): `0 ≤ ε → Monotone (α ↦ ⌈πα/(2ε)⌉)`. This is correct, including ε = 0 by total division, and is trivial.

**`T2Quantum.Level1.orbit_error_1024_512`** (`AltN0Level1.lean:1040-1044`). For n ≥ 11488 and K ≤ 4√(2^n), it bounds `‖M^K u₀ − T₈^K e₀‖ ≤ 1/wdScale` (`wdScale = 10^15`). The scope is exactly as stated in T2_REPORT l.46, including the disclaimer that downstream transfer is a separate endpoint.

### 2.4 T2 findings

**T2-M1 · MODERATE · provenance of the semantic layer.** The predicates that carry the meaning of Theorems A and B are `Circuit`, `program`, `AvgBound`, `Actual.mean`, `seed` and `Lower.c`. They live in `…\quantum_lean_breakthrough_20261125\work_repo\Track2Grover\`, which is **untracked by git** (`git status`: `?? Track2Grover/`). These files are hash-pinned neither by `receipts/inventory.json` nor by any Wave 2 receipt. The kernel checkers did check whatever was on disk, but a later edit to, say, `LowerActual.lean` would silently change what "Theorem A" means with no receipt mismatch. The mtimes (2026-11-25) predate T2, so there is no evidence of tampering.
- *Remediation:* add a `dependency_sha256` block to `inventory.json` and to the Wave 2 T2 receipts covering every imported `Track2Grover/**/*.lean` and `P1Upgrade/*`, or commit `Track2Grover/` and pin the commit.
- Digests recorded by this audit:
  - `LowerAccounts.lean` `1597ccbc…f0a8`
  - `LowerActual.lean` `c40b7e14…2e79`
  - `LowerSeed.lean` `9702aee5…858b`
  - `LowerAnalysis.lean` `ea7922a6…af74`
  - `Engine/FindAllJohnsonAltStep.lean` `1ec3a850…4a9f`
  - `FindAllEvaluator.lean` `3696a947…e1f`

**T2-m1 · MINOR · missing explicit bridge to frozen names.** The connection between `cell_1024_512_rational` and the frozen `groverFindAll_rel_cost` is definitional: `C n := groverFindAllCircuit n 1024 512`, `w n := groverFindAllQubits …`. No checked `example` states it.
- *Remediation:* add a parametric corollary in the frozen vocabulary. For an arbitrary circuit family `circ : ∀ n, OracleDynamicCircuit …` and `relCost : ℚ≥0`, assume the frozen correctness and `AvgOracleCostBound … (fun S ↦ qset ;; (circ n).compile QProg.qAssign (groverParallelMarkingOracle 1024 S)) (relCost * vanillaFindAllCost n 1024 512)`. Conclude `(1989436/10^8 : ℝ) ≤ relCost`.

**T2-m2 · MINOR · GR0 comparison scope.** The "≤ 3.4973×" claim needs two external inputs:
- the Arb enclosure, which is external numerical evidence and was reproduced here;
- the premise that `baseline.score(1024,512,4,32)` is the asymptotic relative cost of an actual GR0 circuit in `vanillaFindAllCost` units. That premise is not formalized.

T2_REPORT l.40 discloses the first input; the second should be stated explicitly. Separately, `replay_gr0.py` writes `receipts/GR0.json` and never sets `flint.ctx.threads = 1`. The campaign rule asks for this; the result is single-threaded-reproducible, as shown here.
- *Remediation:* set `flint.ctx.threads = 1` in `replay_gr0.py` and add a sentence naming the unformalized model premise.

**T2-m3 · MINOR · THC scope.** In the frozen `thc_correctness` (`THCFactorization.lean:288-306`) the block-encoded operator is `Heff − offset•1`, where `Heff` only agrees with `thcHamiltonian` within εSynth on the η-electron sector. A lower bound on `thcCandidateAlpha` in terms of the physical spectrum therefore needs an εSynth correction and electron-sector test vectors. `rayleigh_span_le_alpha` provides neither. It is a correct lemma about `Heff`, not a THC cost lower bound. The hypothesis `U.1ᴴ = U.1` is unused (harmless).
- *Remediation:* qualify T2_REPORT l.44 accordingly, or add the εSynth-corrected corollary.

**T2-m4 · MINOR · Level 1 hygiene.**
- `AltN0Level1.lean:18-21` says "All matrices and norms are the frozen definitions". "Frozen" here means the archived `Track2Grover/Engine` (DickeSol) objects, not the DeepMind spec. Reword it.
- `trajectory_error` (l.856-857) carries redundant hypotheses (`m ≤ 1024` with `m ≤ 8192`; `r ≤ 512` with `r ≤ 1024`) and an unused `_hr1`.
- The threshold n ≥ 11488 is far outside any computational regime. It is fine as stated, but should not be cited as a practical cutoff.

**T2-m5 · MINOR · `actual_expected_rounds_formula` naming.** In the dense half this "literal formula" agrees with the real-valued expression only through Lean's total `√` and `÷` conventions (disclosed in the docstring at `JohnsonComplement.lean:48-49`). Do not cite it in prose as the real-analytic P1-09 sum for 2k > N.

**T2-m6 · MINOR.** T2_REPORT l.3 still says Tier A promotion "awaits the coordinator's independent Wave 2 replay". That replay has now passed, so update the tier wording.

**T2-m7 · MINOR · test-mode warnings.** `inventory.json` records nonzero linter warning counts (e.g. `BooleanDecomposition`: 8). None are `sorry` (confirmed by the static scan and the axiom census). For hygiene, list them in the report.

---

## 3. Track T6 (Codex): post-RH non-abelian S₃ Hecke and Rankin–Selberg frontier

### 3.1 `ArchiveSurface`: binder-by-binder comparison

| Source | Statement body |
|---|---|
| `lsernau_grh_lean\grh\src\Statements.lean:6-8` | `∀ (N : ℕ) [NeZero N] (χ : DirichletCharacter ℂ N) (s : ℂ), 1 / 2 < s.re → (χ ≠ 1 ∨ s ≠ 1) → DirichletCharacter.LFunction χ s ≠ 0` |
| `grh-compact\src\Statements.lean:6-8` | identical |
| T6 `PostRHNonAbelianFrontier.lean:20-22` | identical |

Binder order (`N`, `[NeZero N]`, `χ`, `s`), the typeclass binder and the principal-pole exception `(χ ≠ 1 ∨ s ≠ 1)` all match **verbatim**. `T6_ARCHIVE_MAP.json` records `endpoint_binder_equal_in_original_expanded_compact_and_local = true` for all three editions.

- `endpoint_specification : DirichletLNonvanishingRightOfHalf = AlpogeDirichletGRHEndpoint := rfl` ties the local copy to Paper 2's endpoint.
- `endpoint_closure (grh : …) : RiemannHypothesis ∧ AlpogeDirichletLZerosOnLine ∧ AlpogePrimitiveDirichletLZerosOnLine` is an honest conditional; the proof term is a theorem argument.
- `grh-compact\src\Main.lean:8` reads `theorem LFunction_ne_zero_of_half_lt_re : DirichletLNonvanishingRightOfHalf := New.grh`, as claimed.
- The cited archive lines check out: `grh/src/Lib/Cyclotomic/OddSha.lean:645` (`New.exists_length_shaOdd_le` with `[IsCMField E]` and `cycloField N`), `grh-compact/…/OddShaBound.lean:69`, and compact `HeckeContinuation.lean` l.167-185.

**T6-M1 · MODERATE · present-tense claim of an application that was never built** (`T6_REPORT.md:23`). The report says: "In a compatible build that imports the original `Main` and the local module, the adapter accepts `PostRHNonAbelianFrontier.ArchiveSurface.endpoint_closure _root_.LFunction_ne_zero_of_half_lt_re`." No such build exists in the evidence. `DIARY_RESEARCH.md:14` says "No archive build or Lean invocation was used". The condensed editions pin Lean **4.35.0** / Mathlib `56a00585…`, while T6 is 4.33.1 / `0df444a3…`, so their oleans are mutually unloadable. The original pin `79c751e0` is reported (blueprint §6, l.149) to be on 4.33.1 / `0df444a3…`, which makes acceptance *likely*, but it is unverified. What has actually been established is textual identity of the predicate plus `rfl` against the local endpoint. Blueprint §6 (l.149: "The present typecheck does not import that proof constant across Lean versions") is accurate; the report is not.
- *Remediation:* rewrite l.23 as: "The predicate text is identical in all three editions and definitionally equal to the local endpoint (`rfl`). Application to the archive constant has not been elaborated. For the original pin it requires importing `Main` on 4.33.1/`0df444a3`; for the condensed pin it requires a source port to 4.33.1." Alternatively, actually run the 4.33.1 build against `79c751e0` and archive its receipt.

### 3.2 `T6Coefficients`: verified

- `eta23Series = X * ∏' j, (1 − X^(j+1))(1 − X^(23(j+1)))` is a genuine infinite product (`tprod`) in `ℤ⟦X⟧` with the Pi topology (`eta23Series_eq_eulerProduct`, l.66-81). Coefficient stabilization holds at every degree (`coeff_eta23Series_eq_partial`).
- `eta23_prime_table` is checked by `decide +kernel` (kernel reduction, no `native_decide`/`ofReduceBool`), giving `a_p = N_p − 1` at the 12 primes. In particular a₂₃ = 1 and N₂₃ = 2: the roots are 3 and 10, and x³−x−1 ≡ (x−3)(x−10)² mod 23 (989 = 43·23; 299 = 13·23).
- `cubicEulerDet` (−1 for type (1,2), +1 otherwise, 0 at 23) is the correct sign character χ₋₂₃(p), and at 23 the local factor is 1 − T. Multiplicativity is proved for every coprime pair.
- **Scope note (MINOR T6-m1):** the Lean identity a_p = N_p − 1 covers only 12 primes; the all-prime identification is classical input. This is stated honestly (T6_REPORT l.10).

### 3.3 `T6LocalEuler` and `T6Rankin`: verified, including the conductor-23 weight

- `localLog roots = −X·P′·P⁻¹ = Σ_r Σ_{k≥1} r^k X^k` (`localLog_eq_powerSums`) is exact.
- `coeff_good_tensor` gives roots {αᾱ, αβ̄, βᾱ, ββ̄} and hence |α^k+β^k|². This is the local log-derivative of L(s, f × f̄), using f̄ Satake = (ᾱ, β̄), which is valid under Ramanujan (Deligne for Δ; Deligne–Serre for weight 1).
- `level23Local` at p ≠ 23 uses `goodWeight (a_p) (jacobiSym p 23)`. The relation (p/23) = (−23/p) holds for odd p ≠ 23 by quadratic reciprocity (−23 ≡ 1 mod 4) and at p = 2 (both equal +1). My replay confirmed sign(Frob_p) = (−23/p) for all 1,228 unramified p ≤ 10⁴.
- `deltaLocal` uses trace τ(p)/p^{11/2} and det 1, the correct unitary normalization at level 1.

**Conductor 23, Λ(23^k) = 2·log 23 for every k ≥ 1: mathematically correct.**
1. ρ = Ind_{C₃}^{S₃}ψ for ψ a cubic class character of F = ℚ(√−23). Inertia at 23 is a transposition, so ρ|_I = 1 ⊕ ε and (ρ⊗ρ^∨)^I = (1⊗1) ⊕ (ε⊗ε), which is 2-dimensional.
2. 𝔭 = (√−23) is principal, so it splits completely in H/F. Hence D = I. Equivalently, as the blueprint argues, the normalizer of a transposition subgroup of S₃ is itself.
3. Frobenius therefore acts trivially on the invariants. The local factor is (1−23^{−s})^{−2} and the weight is 2·log 23 for every k.
4. Cross-check via R₂₃ = ζ_F·L_F(s,ψ): the factor at 23 is (1−T)^{−1} from ramified ζ_F times (1−T)^{−1} from ψ(𝔭) = 1 (𝔭 principal), again (1−T)^{−2}.
5. The naive Σ a_n² n^{−s} would give only one power, and the blueprint warns about exactly that (l.32).

**`AnalyticInput` → `SelbergPositiveWindowRH` bridge: no circularity, no vacuity, pole and Euler–Kronecker data consistent.**
- *No circularity.* The fields (`T6Rankin.lean:93-104`) are an entire `regularized = (s−1)L` with nonzero value at 1, real `constantTerm = reg′(1)/reg(1)`, boundary nonvanishing on Re s ≥ 1 off 1, summability, the Dirichlet log-derivative identity on Re s > 1, and strip reflection. None assumes zero location.
- *Uniqueness.* The log-derivative identity on Re s > 1 plus the identity theorem pin L to the true L-function up to a nonzero scalar (blueprint §4 uniqueness argument, checked), so the record is not an arbitrary function.
- *No vacuity.* `regularized_one ≠ 0` excludes L ≡ 0.
- *Satisfiability.* The classical R₂₃ and R_Δ satisfy every field. The gamma factors Γ_ℝ(s)²Γ_ℝ(s+1)² (R₂₃, conductor 23²) and Γ_ℝ(s)Γ_ℝ(s+1)Γ_ℂ(s+11) (R_Δ) have no zeros or poles in the open strip, so reflection is valid.
- *Pole and Euler–Kronecker consistency.* −L′/L = 1/(s−1) − γ + O(s−1). The Perron residue of (−L′/L)·y^s/(s(s−1)) at s = 1 is y log y − (1+γ)y, exactly the main term subtracted in `smoothedError` (l.126-128). Agreement with the archive's `selbergG` is proved by `simp` (`hG`, l.137-139), so the sign convention is inherited, not re-assumed.
- `poleOrder := 1` is correct for both tensors, which have simple poles from ζ.
- `T6Growth.quadratic_of_LSeriesSummable_two` is sound; the ramp bound max(y/n−1, 0) ≤ (y/n)² also covers n = 0 via the Lean conventions.

`cubic_hecke_GRH_of_tensor_windows`, `smoothed_hilbert_average` and `hilbert_average_windows` are correct elementary transfers. Their inputs (strip factorization, γ identity, a uniform bound on the same intervals) are explicit hypotheses.

### 3.4 Refereeing `NONABELIAN_S3_HECKE_BLUEPRINT.md`

Every mathematical claim I checked is correct.

**§1.**
- disc(x³−x−1) = 4 − 27 = −23; the index is 1 because the discriminant is squarefree.
- Reduced forms [1,1,6], [2,±1,3] give Cl(F) ≅ C₃.
- The Artin factorizations hold: ζ_K = ζ·L_ρ, ζ_H = ζ_F·L_ρ², R₂₃ = ζ_F·L_ρ, and ρ⊗ρ^∨ = 1 ⊕ sgn ⊕ ρ.
- x²+xy+6y² does not represent 2, so a₂ = ω+ω² = −1.
- Sturm bound [SL₂(ℤ):Γ₀(23)]/12 = 24/12 = 2.
- **Local table:** all four rows verified by hand, both the log-coefficients w_K and w_R and the Euler polynomials. For example, at a transposition t_k = 1+(−1)^k, so w_K = 1+2·1_{2|k} and w_R = 4·1_{2|k}. At p = 23, w_R = 2.

**§3 Proposition (rational-modulus cubic trace collision).** The proof is correct. H∩ℚ(ζ_M) is abelian, hence ⊂ F. Both 1 and (123) ∈ A₃ fix F. (g,1) lies in the fiber product Gal(H ℚ(ζ_M)/ℚ), and Chebotarev gives positive-density p ≡ 1 mod M with a_p = 2 and a_p = −1. Example: 59 ≡ 13 mod 23, where N₁₃ = 0 and the roots mod 59 are {4, 13, 42}. I checked 59 | 4³−4−1 = 59, 13³−14 = 2183 = 37·59 and 42³−43 = 74045 = 1255·59. The Lean `no_mod23_trace_selector` covers the mod-23 sample.

**§3 [E] identities.**
- Λ_H = 3·Σ_{[𝔭]^j=1} log N𝔭 (orthogonality over Cl(F)).
- R₂₃² = ζ_H·ζ_F and 2Λ_R = Λ_H + Λ_F. I verified the second in all four local cases, including 23: w_H = 3, w_F = 1, and 2·2 = 3+1.
- "−log p at 3-cycles (p = 2)" for L_ρ is correct (2 splits in F, N₂ = 0).
- Given the rational endpoint, GRH is equivalent for ζ_K, ζ_H, R₂₃ and L_ρ. Correct.

**Ring-class supply lemma.**
- ker(Pic(𝒪_l) → Cl(F)) ≅ (𝒪_F/l)^×/(ℤ/l)^×, cyclic of order l − χ₋₂₃(l), so h(𝒪_l) = 3(l − χ(l)) (unit index 1).
- 23l² < 92B² for B < l < 2B.
- The norm form of x + y·l(1+√−23)/2 is x² + lxy + 6l²y² (discriminant −23l²).

All correct.

**§3 CM-host obstruction.** Correct. H is Galois with group S₃, so it is non-abelian and not cyclotomic-embeddable. Complex conjugation is a non-central transposition, so H is not CM.

**§5 Δ obstruction.**
- τ(2) = −24, so (α₂+β₂)² = 576/2048 = 9/32, reproduced exactly.
- If u = α₂/β₂ were a root of unity, 2+u+u^{−1} = 9/32 would be a rational algebraic integer, which it is not. So u has infinite order and the traces are non-periodic, which rules out finite-image matching. Correct.
- The critical line at 23/2 for the unnormalized tensor (shift by 11) is correct.
- Ad Δ = Sym² Δ is cuspidal (Gelbart–Jacquet, non-CM). Correct.

**§4 and §6.** The window quantifiers are stated exactly, the gamma factors are correct, and the toolchain facts are accurate.

**Independent numeric replay** (`t6_independent_numeric.py`; independent code, threads = 1; `BAD: 0`). Inputs: η-products via pentagonal series, τ via η²⁴, factorization via FLINT `nmod_poly.factor`.
- Splitting counts for p ≤ 10⁴: **193 split / 627 mixed (1,2) / 408 irreducible / 1 ramified**, 1,229 primes in total, largest 9973. All equal to the receipt.
- a_p = N_p − 1 at every unramified p ≤ 10⁴. **a₂₃ = 1**, and a₅₂₉ = 1 (Hecke at the ramified prime). The f₂₃ Hecke recurrence a_{p^{k+1}} = a_p a_{p^k} − χ(p) a_{p^{k−1}} holds for all p^k ≤ 10⁴.
- All **1,280** prime-power rows of `power_rows` match my values field by field: p^k, Dedekind weight, f₂₃ tensor weight t_k², Δ arithmetic trace S_k, and the exact Δ weight S_k²/p^{11k} as a `Fraction`.
- The tensor multiplier is **2 at 23 and at 529**. w_K = 1 + t_k at every unramified power. **Λ_{Δ×Δ}(n) ≥ 0** holds exactly, and the 9/32 value is confirmed.
- The Dedekind convolution ζ * a_ρ equals the 𝒪_K ideal count from the local splitting types for every **n ≤ 2000**. I limited this to 2000 because of the brute-force divisor sum; the receipt claims 10,000.

### 3.5 Other T6 findings

**T6-m2 · MINOR (W2-1 restated for T6).** nanoda produced no axiom listing for any of the five T6 modules.

**T6-m3 · MINOR.** The [A]-tier rows of T6_REPORT l.12 are conditional on two caller-supplied inputs: an `AnalyticInput` record, which has not been constructed for the classical R₂₃/R_Δ in Lean, and the windows. This is disclosed at [E] l.15. Recommend wording such as "[A] (conditional on `AnalyticInput` and windows)" in the table cell itself, so readers do not take [A] as unconditional.

**T6-m4 · MINOR.** The blueprint's uniqueness-up-to-scalar argument is not formalized (disclosed at l.61). Formalizing it would make explicit that the conditional theorems concern the true L-function.

**T6-m5 · MINOR.** `f23Local` is defined through `eta23Coeff` at **all** primes, but the Lean link between those coefficients and the Hecke polynomial x² − a_p x + χ(p) rests on the classical fact that η(z)η(23z) is the normalized newform 23.1.b.a (blueprint §1). That fact is correct but external. Worth one sentence in the report's [A] row.

---

## 4. Track T1 (Gemini): audit closure

Deliverable checks were run by a delegated read-only sub-audit with its own scripts in `scripts_claude\`. I re-verified the BLOCKING item and the prime-3 claim directly:
- Factoring all nine constants (1625620480, 79298560, 419430400, −2048000, 19360, −500, −26240000, −272, −164) gives the prime set exactly {2, 5, 11, 17, 41}.
- `verify_p4_06_base_and_rinf.py:131` embeds `script_sha256` of every `*.py` in the certificate, and the patch adds `assert computed_sha == pin_sha` (patch l.221-224).

**Cross-cutting T1-X1 · MODERATE · stale patch base.** The three TeX patches (`p1_06_appendixB_wording`, `p3_01_scope_v2`, `p4_04_fixes`) apply cleanly to the frozen release `main.tex` files (`864195ec…`, `b2c9e7fa…`, `a1d44c2c…`). They **fail** on top of the current `D:\master_upgrade_20261127\work_p{1,3,4}\paper*_master_upgrade.patch`, with `patch failed: paper/main.tex:166` / `:582` / `:88`. Those master patches carry divergent versions of the same edits, and the P1 and P3 versions were modified on 11-28 at 00:14–00:15, after T1.
- *Remediation:* rebase the T1 hunks onto the master-upgraded text and re-run `git apply --check`.

### D1 · `p3_01_scope_v2.patch` — **PASS**
- Claude Wave 1 A1–A4 (`reports\CROSS_AUDIT_CLAUDE_WAVE1.md:45-53`) are each resolved:
  - A1: "Specifically, \texttt{ConditionalDeterminantEngine.lean} proves in Lean 4:" (l.26).
  - A2: `\cite[Theorem~1.1; Theorems~2.4, 3.1; Appendices~A--B]{ChudLemniscate2026}` (l.8, 23).
  - A3: "powers Ωⁿ (n ≥ 1)" (l.9).
  - A4: "(formally proved in …, but not imported here)" (l.10).
- A word-diff against v1 shows nothing else changed. Hunk headers are correct (7→9, 9→12).
- **T1-m1 · MINOR** (l.26): there is no `\allowbreak` in `ConditionalDeterminantEngine.lean`, so an overfull hbox is likely. Use `Conditional\allowbreak Determinant\allowbreak Engine.lean`.

### D2 · `verify_p1_lean5_fixed.py` / `P1_MULTILINE_AXIOMS_REPARSE.json` — **PASS_WITH_CAVEATS**
- An independent reparse of the raw `work_p1\receipts\*\lean.out` files gives **38/38** (21+10+5+2). Every axiom set is exactly `{propext, Classical.choice, Quot.sound}`, every `exit = 0`, and every `lean.err` is empty.
- 19 parser edge cases pass: wrapped headers and lists, wrapped "does not depend", `«»` names, duplicates, `sorryAx`, `ofReduceBool`, `trustCompiler`, custom axioms, error lines, and truncation (fail-closed).
- **T1-m2 · MINOR** (`parse_print_axioms`, l.59-66): names ending in `'` (e.g. `foo'`) are not matched. With `expected_targets=None` this returns `clean=True` and silently drops a `sorryAx`. Allow embedded `'` in the name regex.
- **T1-m3 · MINOR** (l.199-209): with no targets, empty output gives `clean=True`; this is the compile-only path at l.410. Return `clean=None`.
- **T1-m4 · MINOR** (reparse mode, l.237-280): `rec["lean"]["exit"]` and `lean.err` are never checked. Fold both into `all_clean`.
- **T1-m5 · MINOR · overclaim** (T1_REPORT l.15, 35): the framing "20/21 → 21/21, 8/10 → 10/10" overstates the fix.
  - Upstream `verify_p1_lean5.py:133` already used `re.DOTALL`/`\s*\[`.
  - The upstream receipts (regenerated 19:50, 11-27) already held 21 and 10 entries.
  - The "legacy" counts are an in-script emulation (l.253-257).

  The real contribution is target-completeness enforcement; reword to say so.

### D3 · `p1_06_appendixB_wording.patch` — **PASS_WITH_CAVEATS**
- The attribution is verified. `discoveries_ref` is pinned at `a88de8ff65d78af564b2373088ca369dc95f6547`, and `QuantumComputationDiscoveries/Algorithms/P450GroundEnergy/Solution/FermionPerm.lean:388-390` holds `jwAnnihilate_conjTranspose_anticomm`. It is identical (CRLF-normalized) to the P1-06 copy. The patch applies.
- **T1-M1 · MODERATE** (patch l.45): upstream overlap is disclosed only for the mixed CAR relation. `orbitalNumberOp_idem` (`JWAlgebra.lean:536`) and `orbitalReflection_mul_self` (l.555) also exist upstream (FermionPerm ~l.573-584; `P1-06.md:170`). Add "as do the normalized number-operator idempotence and reflection involution".
- **T1-m6 · MINOR** (l.17): "independently audited in full by OpenAI Codex" overstates the audit, since P1-06 excludes a rebuild and third-party kernels (`P1-06.md:36`). Drop "in full", and move the parenthetical after "(November 25, 2026)" so it no longer modifies the wrong clause.
- **T1-m7 · MINOR** (l.45): use the full path `QuantumComputationDiscoveries/Algorithms/P450GroundEnergy/Solution/FermionPerm.lean`.

### D4 · `LocalClusterZModBridge.lean` + Wave 2 receipt + `p4_04_fixes.patch` — **PASS_WITH_CAVEATS**

**Signatures.**
- `valuation_eq_one_of_bezout_lt_one (v) {p r u w : ℤ} (hp : v (p:K) < 1) (hbez : r*u + p*w = 1) : v (r:K) = 1` (l.45), plus its ℕ variant (l.67).
- `valuation_eq_one_of_isUnit_zmod {p:ℕ} (hp : v (p:K) < 1) {r:ℤ} (hu : IsUnit (r : ZMod p)) : v (r:K) = 1` (l.76).
- `val_primes_eq_one_at_pMod` (l.97), with witnesses (2, 500002, −1), (3, 666669, −2), (5, 600002, −3), (11, 727275, −8), (17, 411766, −7), (41, 536587, −22). All give 1 against p = 1000003; checked by hand, and Lean re-checks them with `norm_num`.
- The leading coefficients (−272, 99265, 27) and (−164, 115854, 19) (l.117).
- The seven-constant bridge (l.126) via `all_seven_paper4_constants_units_mod_p`.
- The eight `_at_pMod` wrappers (l.152-365): L1_integral, L2, L4 (γ = −1, −½), 3.3(a) m1/mh, 3.3(b) m1/mh.

**No silent weakening.** I compared against `work_p4\LocalClusterLemmas.lean` (l.366, 586, 1311, 1350, 1451, 2429, 2532).
- Every non-prime hypothesis is kept verbatim.
- The only change replaces `hℓ : v ℓ = 1` (ℓ ∈ {2, 3, 5, 11, 17, 41}) with `hp : v pMod < 1`, which is a sound discharge.
- The 3.3(a) wrappers specialize γ and discharge `hγ, a, b, c, hq_eq, ha_unit, hc_unit` with (−24, 6, −2) and (−9, −12, 1).
- `hp` is satisfiable (the 1000003-adic valuation on ℚ), so nothing is vacuous.

**Receipt.** The SHA matches, 14/14 targets are clean, and all five checkers pass (con-leche/con-ron 9,533 declarations; nanoda 10,370). See W2-1 for the nanoda axiom print.
- **T1-m8 · MINOR:** the receipt does not record the hash of the imported `LocalClusterLemmas.olean` (`accf300f…`, which matches master). Record it.

**Patch.** It resolves P-C1..C3 (`CROSS_AUDIT_CLAUDE_WAVE2.md:61-71`) and applies cleanly.
- **T1-M2 · MODERATE · new mathematical inaccuracy** (`p4_04_fixes.patch:33`). The text reads "p ∉ {2, 3, 5, 11, 17, 41}, i.e., p dividing none of the displayed resultants or the triple-pole leading coefficients". The constants' prime set is {2, 5, 11, 17, 41}; **3 divides none of them**. 3 is excluded only because of the 24 and 6 denominators, so the "i.e." is false. The master patch carries the same sentence.
  - *Fix:* "p ∉ {2,3,5,11,17,41}, that is, p > 3 and p divides none of the displayed resultants or the triple-pole leading coefficients −272 = −2⁴·17 and −164 = −2²·41".
- **T1-m9 · MINOR · overclaim** (l.24): "discharging all prime and resultant unit hypotheses". Two original raw-`v ℓ = 1` targets have no wrapper (`lemma_3_2_L1_congruence`, `lemma_3_2_L3_gamma_zero_residue`), and the originals never take resultant-unit hypotheses. Either add the wrappers or write "for the eight listed lemmas".

### D5 · `p3_04ab_axioms_archive.txt` / `p3_04ab_scope_table.md` — **PASS**
- **36/36** targets (11 + 25) match the receipt with 0 missing and 0 extra. Every axiom set is exact, and the 14 wrapped entries (6 + 8) match the table.
- The four source/`.olean` hashes match. The archive is byte-identical (CRLF-normalized) to the pre-existing `work_p3\p3_04ab_axioms_transcript.log`.
- The Codex Wave 1 caveats (`CROSS_AUDIT_CODEX_WAVE1.md:26-46`) are reproduced honestly in table l.29-41.
- **T1-m10 · MINOR:** quote Codex's explicit verdict "**FAIL** for full Lemma 2.9" (`CROSS_AUDIT_CODEX_WAVE1.md:8`), not only "NOT full manuscript Lemma 2.9".
- **T1-m11 · MINOR:** archive a machine-readable run receipt (command, LEAN_PATH, exit, stderr) next to the transcript.

### D6 · `p4_alg_hardened.py`, `p4_alg_hardening.patch`, `test_p4_alg_hardening.py` — **FAIL**

The defects are listed at `CROSS_AUDIT_CODEX_P4_06.md:128-132`. The tests are offline and write only to temp directories; they pass 8/8 in 0.529 s. The patch applies.

- **Defects 1–2: correct.** The `0 < n ≤ prec` guard and `eff_vp = min(vp, ord(p_k)+prec)` are sound because `ypow` is only valid mod u^prec.
- **Defect 3: correct.** The fix rebuilds `(F, data, cs)`, looks the centre up by key, raises on exhaustion, and validates the partial-file digests.
- **T1-B1 · BLOCKING · Defect 4 regression.**
  - `verify_p4_06_base_and_rinf.py:131` builds the certificate with `"script_sha256": {f: sha(HERE/f) for f in *.py}`.
  - The patch modifies five of those scripts, then on the default path pins against the existing `p4_06_certificate.json` and asserts `computed_sha == pin_sha` (patch l.221-224).
  - On the patched tree that assertion **must** fail: the certificate embeds the pre-patch script hashes.
  - The "pinned manifest" is also self-referential rather than the independent manifest Codex asked for. With no certificate and no `--manifest`, the run verifies nothing and exits 0.
  - *Remediation:* pin a stable subset (totals, inputs, artifact digests), excluding `script_sha256`, against a shipped, independent manifest file. Make "no pin available" a hard failure unless `--write-cert` is given. Then run the patched pipeline end to end.
- **T1-M3 · MODERATE · Defect 5 incomplete.** `require_nonneg=True` is wired only into `p4_stage2.py`. `p4_triple.py:137-138` and `p4_rinf_r0.py:56-57` still `assert all(o is None or o >= 0 …)`, which accepts `None`. Wire strict orders into both.
- **T1-m12 · MINOR · new uncaught exception.** The patch adds `PrecisionError` raises in `p4_branches.extract_branches` (patch l.308, 319), now reached via `u_prec=C.prec`. The `p4_stage2` retry loop catches only `PrecisionExhausted`, so the run crashes instead of escalating precision. Catch both, or unify the exception classes.
- **T1-M4 · MODERATE · test coverage.** Tests 3–5 exercise standalone helpers in `p4_alg_hardened.py`, not the patched `main()`, verifier or `p4_inspect`. The patched files were only `py_compile`d, which is why T1-B1 went undetected. Add an end-to-end test on the patched tree.
- **Overclaim:** T1_REPORT l.19 and l.74 say "Fixes all 5 defects". Only defects 1–3 are fixed.

### D7 · `P1_03_O07_PR_READY/` — **PASS_WITH_CAVEATS**
- `SHA256SUMS.txt` checks 8/8 and all three JSONs parse. `CheckChallengeJsons.patch` applies to both the `main` and `discoveries` copies.
- The pinned upstream hashes match after LF normalization. **T1-m13 · MINOR:** state that they are LF-normalized hashes.
- The spec snippet's finite statement equals `Track2Grover.FindAnyLowerBound.finite` verbatim, and the infimum equals `exact_infimum_all_pos`.
- **Offline-only is confirmed:** there are no URLs, PR numbers or push evidence, and "NOT submitted" appears at README:3, PR_DESCRIPTION:3 and the snippet's l.3. Nothing claims an upstream proof.
- **T1-M5 · MODERATE · schema overclaim.** `GroverFindAllLowerBound_draft.json:14` adds a 7th key, `_draft_comment`, but `CheckChallengeJsons.lean:113` requires exactly the 6 config keys. The referenced `groverFindAll_asymptotic_lower_bound` also does not exist. T1_REPORT l.20 ("All 3 JSON configs schema-validated") and README:37 are therefore false for the draft. Drop the key, or exclude the draft from the claim.
- **T1-M6 · MODERATE.** "Zero spec modification needed" (ROADMAP:12) and "zero spec changes" (PR_DESCRIPTION:43) are false, because the draft names a new spec theorem. PR_DESCRIPTION:45's "certifies r ≥ 0.019894" is not a Lean result for FindAny. Rewrite as "requires adding one `sorry`'d spec theorem" and "analytical (unformalized) baseline".
  - Cross-reference: the FindAll value 1/(16π) = 0.0198944 **is** now Lean-proved in T2 as `T2Quantum.Johnson.cell_1024_512_rational`. If that is what is meant, cite it precisely.
- **T1-m14 · MINOR.**
  - The snippet's three `sorry`s are not labeled as intentional challenge placeholders, and there is no compile evidence against the pinned `Grover.lean`.
  - The solution modules listed at PR_DESCRIPTION:55 (`Track2Grover.*`, `P1Upgrade.*`) do not satisfy the checker's `discoveriesRoot`/`Grover*` naming rule.
  - The checker patch relaxes `*_correctness` and `connected` for every hole-free config. Flag that as a policy change.
- **T1-M7 · MODERATE (summary of D7 report-level claims).** Correct T1_REPORT l.20 as above.

**T1_REPORT overclaims.** l.15/35 (parser framing), l.19/74 ("all 5 defects"), l.20 (JSON schema), and l.64 (P-C3 resolved, despite the new false "i.e."). The other report claims are verified: hashes, 36/36, 14/14, `git apply` against the release, and offline status.

---

## 5. Consolidated remediation list (priority order)

1. **[BLOCKING] T1-B1:** redesign the P4 certificate pin to exclude `script_sha256`, ship an independent manifest, fail hard when no pin is available, and run the patched pipeline end to end.
2. **[MODERATE] T1-M2:** fix the false "i.e." about prime 3 in `p4_04_fixes.patch:33` and in the master P4 patch.
3. **[MODERATE] T1-M3, T1-M4:** wire strict orders into `p4_triple.py` and `p4_rinf_r0.py`, and add end-to-end tests.
4. **[MODERATE] T6-M1:** reword `T6_REPORT.md:23` (archive application not elaborated), or run and archive the 4.33.1 build against `79c751e0`.
5. **[MODERATE] T2-M1:** hash-pin the `Track2Grover/` semantic layer in the T2 inventory and Wave 2 receipts, or commit it.
6. **[MODERATE] T1-X1:** rebase the three TeX patches onto the current master-upgrade patches.
7. **[MODERATE] T1-M1, T1-M5, T1-M6:** fix the JWAlgebra overlap disclosure, the draft JSON key, and the "zero spec changes" wording.
8. **[MINOR] W2-1:** rerun nanoda with axiom pretty-printing on the six 4.33.1 exports.
9. **[MINOR]** The rest, as listed: T2-m1..m7, T6-m1..m5, T1-m1..m14.

## 6. Bottom line
- **T2:** Theorem A (`FindAll.actual_expected_rounds`) and Theorem B (`Johnson.actual_expected_rounds`) are faithful, unconditional lower bounds stated in the frozen spec's own vocabulary, at full generality. That includes infinite cost, adaptivity, nested loops, the dense half and a common store. Every claimed constant at (1024, 512) is reproduced. The remaining issues are provenance and scope wording.
- **T6:** the mathematics and Lean content are correct and honestly tiered. One report sentence overstates an unbuilt cross-archive application.
- **T1:** five of seven deliverables are sound. Deliverable 6 must not be merged as shipped: its "hardened" verifier fails on its own patched tree.
