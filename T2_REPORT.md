# T2 · Quantum query lower bounds

**Verification tier.** **Tier A (Wave 2 5-checker verified).** All 29 Lean 4.35.0 modules (121 public theorems) passed static token scanning, SHA-256 verification, 121/121 live `#print axioms` parsing (strictly within `{propext, Classical.choice, Quot.sound}`), and 29/29 `leanchecker` replays, and all 4 endpoint modules (`T2Quantum.THCAlphaLowerBound`, `T2Quantum.AltN0Level1`, `T2Quantum.JohnsonFindAll`, `T2Quantum.GroverFindAllLowerBound`) passed all five independent checkers (`lean`, `leanchecker`, `lean4export`, `con-leche --verified`, `con-ron --verified`, `nanoda_bin` printing `[Classical.choice, Quot.sound, propext]`, `GRAND_ALL_PASSED = true` in `wave2_verify/WAVE2_MASTER_SUMMARY.json`). The GR0 comparison rests on separate, replayed numerical evidence plus an unformalized circuit-cost model premise (detailed below).

## Theorem A

For an arbitrary FindAll circuit correct with probability one on every size-`k` target, let `N = 2^n`, `D = N-k+1` and `c = π/4+1/2`. For `0 < k < N` and `m > 0`, `T2Quantum.FindAll.actual_expected_rounds` proves the following bound on the uniform mean of the frozen expected round count, for each fixed initial store, including infinite expected cost.

```text
E[T] ≥ c (1 − 1/D) / (2 arcsin √(min(m/D,1))).
```

Correctness is the frozen total Hoare triple for every target set and input state. The mean uses one common, target-independent initial classical store and the reset seed. The frozen cost model charges embedded oracle calls and any fixed unitary whose matrix equals an embedded oracle.

On a fixed base set of size `k−1`, the embedded marking oracle factors into the common base oracle and the unknown singleton oracle. The factor for the common base contributes no potential loss. The final decoded set identifies at most one singleton in that fiber. The adaptive history proof tracks this support through measurements and passes to cofinal finite truncations of nested loops. The weighted double count pairs each completed set with each of its `k` possible last elements.

At fixed positive `m,k`, the ratio of the displayed finite expression to `√(N/m)` tends to `π/8+1/4`. Every strictly smaller coefficient therefore holds eventually. At `(m,k) = (1024,512)` the downward-rounded coefficient of `√N` is `0.02008434`. The relative-cost consequence is `r ≥ 0.01867580`. The rational enclosure of the 512 reciprocal square roots uses integer square roots and kernel reduction. At the specific finite instance `n=20`, the uniform mean is at least **20 rounds**, as certified by `cell_1024_512_at_twenty`.

## Theorem B

**The full unconditional circuit theorem compiled.** `T2Quantum.Johnson.actual_expected_rounds` gives `E[T] ≥ B(N,k,m)` for every correct circuit with `0<k<N`, `m>0`, and any common initial store. Its assumptions concern the frozen task alone. The formal construction supplies the adversary matrix, its spectrum, and its marking bound. `actual_expected_rounds_formula` also proves the literal sum through `k−1` under Lean's totalized real arithmetic (in the dense half `2k > N`, extra terms vanish solely via Lean's total conventions `√(negative) = 0` and `x/0 = 0`, so `actual_expected_rounds_formula` should not be cited in prose as the real-analytic P1-09 sum for `2k > N`).

The Johnson index runs through `0 ≤ r < k` in the sparse half `2k ≤ N`. In the dense half the number of nontrivial Johnson levels is `N−k`. The real-valued formula from P1-09 would otherwise encounter a zero denominator at `r=N−k` and negative radicands at higher indices. The cell of interest eventually lies in the sparse half.

Writing `κ = min(k,N−k)` gives the following finite expression with strictly positive radicands throughout the sum.

```text
B(N,k,m) = (1/(2m)) Σ_{r=0}^{κ−1} [(N−2r)/√((κ−r)(N−κ−r))]
                                      · [1−choose(N,r)/choose(N,κ)].
```

At fixed positive `m,k`, `B(N,k,m)/√N → H_{1/2}(k)/(2m)`, where `H_{1/2}(k) = Σ_{j=1}^k 1/√j`. At `(1024,512)`, the downward-rounded absolute coefficient is `0.02139481`. The benchmark-relative lower coefficient rounds downward to `0.01989`.

The progress variable is the adversary-weighted sum of Gram matrix entries. Each oracle-independent isometry preserves progress, and the sum over projective measurement outcomes preserves it exactly. The physical parallel oracle is an ordered product of embedded one-slot marking operators. The normalized asymptotic coefficient simplifies to `2/(π√m)`, equal to `1/(16π)` on the requested cell.

Belovs and Yolcu develop the Las Vegas adversary framework. The T2 finite-history and cofinal-limit arguments work with the frozen program semantics. [Belovs and Yolcu, *One-Way Ticket to Las Vegas and the Quantum Adversary*](https://arxiv.org/abs/2301.02003)

The matrix construction interpolates the desired adjacent eigenvalue gaps on the up–down incidence operator of the actual target slice. Removing one address splits a primitive chain into an absent component `u` and a present component `v`. With `p=k−r` and `q=N−k−r`, the two lifted columns are `(u,pv)` and `(u,−qv)`. Their normalized off-diagonal coefficient is `√(pq)/(p+q)`. At the saturated gap, the off-diagonal entries of the doubled disagreement matrix have product one on these two-component spaces. The remaining one-component space contributes zero. A symmetric matrix satisfying `M³=M` obeys the one-address quadratic inequality. Exact slot telescoping and the cofinal finite-history argument convert this local inequality to an expected-round bound.

`T2Quantum.Johnson.cell_1024_512_rational` proves **r ≥ 0.01989436** (`1/(16π) = 0.0198943679...`) and bounds the ratio of the rational `69576278321986768/10^18` to any feasible `r` by **3.4973**. The prose conclusion "max speedup over `GR0` is `≤ 3.4973×`" relies on two external inputs outside Lean: (i) the [fresh 256-bit Arb replay](receipts/GR0.json) (executed single-threaded with `flint.ctx.threads = 1` via [replay_gr0.py](replay_gr0.py)) placing the cap-four evaluator value `baseline.score(1024, 512, 4, 32)` strictly below `69576278321986768/10^18`, and (ii) the **unformalized circuit-cost model premise** that `baseline.score(1024, 512, 4, 32)` upper-bounds the asymptotic relative cost (in `vanillaFindAllCost` units) of an actual compiled `GR0` circuit. Lean formally checks the lower bound on `r` and the arithmetic ratio against `69576278321986768/10^18`; both the Arb enclosure and the `GR0` circuit-cost model premise remain external. The optimal FindAll constant remains open.

## THC and cutoff

The THC module (`T2Quantum.THCAlphaLowerBound`) gives the operator-norm contraction for the zero-ancilla compression of a unitary and the offset-independent Rayleigh-span inequality `‖⟨v, Heff v⟩ − ⟨w, Heff w⟩‖ / 2 ≤ α` (`T2Quantum.THC.rayleigh_span_le_alpha`) for the **synthesized block-encoded operator `Heff`** appearing in the frozen predicate `IsQubitizedBlockEncodingUnitary α (Heff - c•1) U`. Note on scope: in frozen `thc_correctness`, `Heff` approximates the physical `thcHamiltonian` only within `εSynth` on the `η`-electron sector; `rayleigh_span_le_alpha` is therefore a verified spectral lemma about `Heff` itself rather than a full physical-Hamiltonian THC cost lower bound (which would additionally subtract `εSynth` and restrict `v, w` to the `η`-electron sector). The module also proves monotonicity of the frozen `qpeWalkSteps` in `α` for every `εQPE ≥ 0`.

The Level 1 module (`T2Quantum.AltN0Level1`) bounds the `K`-step orbit trajectory against its degree-eight Taylor trajectory at `(1024,512)` by `1/wdScale` (`wdScale = 10^15`) for all `n ≥ 11488` and `K ≤ 4√(2^n)`, using the archived `Track2Grover/Engine` (`DickeSol`) matrix and norm definitions (referred to as "frozen" in the module header relative to the archived engine tree, not the DeepMind specification). The proof specializes the entrywise estimates, the dimension loss, and the telescoping budget; `n ≥ 11488` is a theoretical asymptotic threshold outside practical computational regimes, and transferring every downstream submission theorem and filter to this threshold is a separate endpoint.

## Verification and diary

The [compile helper](build_t2.py) takes one module stem, runs the campaign mutex wrapper around the pinned Lean 4.35.0 executable with `-j 1`, and retains each elaboration log and receipt locally. Independent Wave 2 five-checker verification (`wave2_verify/WAVE2_MASTER_SUMMARY.json`) has completed with `GRAND_ALL_PASSED = true` (29/29 static+SHA clean, 121/121 live axioms clean, 29/29 `leanchecker` PASS, and 4/4 endpoint modules passing `lean`, `leanchecker`, `con-leche --verified`, `con-ron --verified`, and `nanoda_bin`). The [project conversation](diary/conversation.md), [tool and message journal](diary/transcript.jsonl), subtask diaries and failed compile receipts retain the evidence behind the final inventory.

The Grover entry point imports both proofs. Its `T2Quantum.FindAll.combined_actual_expected_rounds` takes the maximum of their finite bounds for the same circuit and mean. The working-copy Grover and THC specification sources match the frozen originals byte for byte. Successful logs preserve any Lean linter and deprecation diagnostics.

### Dependency provenance (`receipts/dependency_sha256.json`) and linter diagnostics

To close provenance of the untracked semantic dependency layer (`T2-M1`), [receipts/dependency_sha256.json](receipts/dependency_sha256.json) (also embedded in `wave2_verify/WAVE2_MASTER_SUMMARY.json`) SHA-256-pins all **151** `.lean` files under `work_repo/Track2Grover/`, all **4** `.lean` files under `<local_build_path>`, and both frozen DeepMind specifications (`Grover.lean`: `ded7270e1e6d82d67228acd4388e52c1a19058425dafeba93a30dcd1d4392420`, `THCFactorization.lean`: `e80a96f35ad3e3336424e593fc09fa8b375f81bc9be2f75ac260f18af8a263f2`). Key semantic-layer digests (verified identical to the independent Wave 3B Claude Opus audit):
- `Track2Grover/LowerAccounts.lean`: `1597ccbce50d96d1...f0a8`
- `Track2Grover/LowerActual.lean`: `c40b7e146d22986d...2e79`
- `Track2Grover/LowerSeed.lean`: `9702aee5f923d216...858b`
- `Track2Grover/LowerAnalysis.lean`: `ea7922a63cf714d2...af74`
- `Track2Grover/Engine/FindAllJohnsonAltStep.lean`: `1ec3a8500b235a1f...4a9f`
- `Track2Grover/FindAllEvaluator.lean`: `3696a94769b18218...1e1f`

**Non-`sorry` Lean linter warning counts (`receipts/inventory.json`, `T2-m7`):** Across the 29 modules, 14 modules compiled with 0 warnings and 15 modules emitted 66 harmless linter/unused-variable/deprecation diagnostics in total (0 `sorry`, 0 `sorryAx`, 0 unpermitted axioms): `JohnsonReduction` (13), `BooleanDecomposition` (8), `JohnsonAddress` (6), `JohnsonComplexMask` (6), `JohnsonMaskTransport` (6), `JohnsonRelabel` (5), `JohnsonTrace` (4), `BooleanLadder` (3), `FiberAsymptotics` (3), `JohnsonPolynomial` (3), `JohnsonSingleton` (3), `JohnsonCell` (2), `SingletonStar` (2), `BooleanIncidence` (1), `JohnsonEigenMask` (1).

<!-- verified inventory -->

## Compiled inventory

The 29 modules below contain 121 public theorems. Each source and object matches a successful mutex-wrapped receipt. The static token scan and transitive axiom census passed.

The receipt links retain compiler diagnostics. The input, compiler, wrapper and log SHA-256 digests are in the [machine-readable inventory](receipts/inventory.json).

| Module | Source SHA-256 | Object SHA-256 | Compile log |
|---|---|---|---|
| `T2Quantum.AltN0Level1` | `3ee8e2171b5e87bd17c96cee7711d43c97473ed542e18105f65fad0f0c177228` | `91224e2e13e10ade5886b695250e6d0c927e2b7f6724b86bf46fbc329ca9b0b6` | [log](receipts/AltN0Level1/20261127T201432163051Z.log) |
| `T2Quantum.BooleanDecomposition` | `bb4b73e64662119ff4c8f4e1cb44b6381a9cf7304d0a06c2c04fb6017eb0ee5d` | `5ba7f8b99a963b7cc31981448ebeb4847835bc2bb138c552d39f8b5db331dfff` | [log](receipts/BooleanDecomposition/20261127T203337565062Z.log) |
| `T2Quantum.BooleanIncidence` | `8d3d3aee31ffeb626a366eee363373cdb63528bc590d9f07f00d9db68442f450` | `1993519394f521bbd6966cf2eb955f8b039d8f3032c6ecf73687731d1201a59d` | [log](receipts/BooleanIncidence/20261127T201646497028Z.log) |
| `T2Quantum.BooleanLadder` | `5a4b1155c64d08d563315c1ac30bcbf314ce3a10b8aa10d2d7591f6d2316e565` | `46e2abac164a060f4484885efd2cbbdb8278362d1d1b9aacbd21958479aa03d1` | [log](receipts/BooleanLadder/20261127T202028740362Z.log) |
| `T2Quantum.FiberAsymptotics` | `3140c380e92bc077e50ddb58c138ea9b94d7f1d6f457cd1b4b378929b55600fe` | `d6a21c82cbd7204aa8a1f180977cd6cb072633dc7bf52ed0484d8f4199753288` | [log](receipts/FiberAsymptotics/20261127T201600023084Z.log) |
| `T2Quantum.FiberAverage` | `aa7bcac77d118f0ac8e9ef92a75862a348f539cd8faa5e3a5e97b37f55318329` | `6d06740a2de07efb2c069b4695ddfc0725c5ba011a9518e6217454bbdb8aa42a` | [log](receipts/FiberAverage/20261127T201040075413Z.log) |
| `T2Quantum.FiberCircuit` | `55b3e25225158621fab8bec0a1129de57284d91fb907a58df9374165c3770403` | `72ec80ffbee2f363a0a3f1c832f7780335729b2e0cb18e9a46c19f90388d49b9` | [log](receipts/FiberCircuit/20261127T201514714398Z.log) |
| `T2Quantum.GroverFindAllLowerBound` | `415105dc2003e110672e7a5f5c000a20464d82464ad182b1a1aa1cbf7d9d8128` | `2731efab6b934d35f9fcd765b43972363b2af80812609364c21bf740053924ce` | [log](receipts/GroverFindAllLowerBound/20261127T205817652154Z.log) |
| `T2Quantum.HarmonicCertificate` | `5cf4abe4b220b9522dc82ed35cc532d1258d39ce5a3bbd7f3c30dcca1018960f` | `e25d057dddf64fec091cdcfb067aa898d84525b7a5976c0590841dc5d645c37e` | [log](receipts/HarmonicCertificate/20261127T201441453668Z.log) |
| `T2Quantum.JohnsonAddress` | `9d0a0938bb5a75cf265aaed73dae8b7b71dae9371a4f70f97fc75c348a5d64ab` | `ceebc6c202aeda9e20422571e64e08b67e812bd6a781cd494a4b7c843b1757fa` | [log](receipts/JohnsonAddress/20261127T203158115059Z.log) |
| `T2Quantum.JohnsonAdversary` | `466904c849ad30cdaf21b6e48afc18df658d6139b87b57e2ab10df4af4a43d02` | `cd73b693e8a704277fcca815badbf7d50c1843d2884c7a40f8454e04e08144a0` | [log](receipts/JohnsonAdversary/20261127T201508396109Z.log) |
| `T2Quantum.JohnsonCell` | `89a3c8db9a804d4973a38c600809fc33bd7b77dc2b763171fa81ad22c88bc8db` | `e31fea91b0ca4bbc72b364a1a369a1891cb66fa6306739e0f2d30cf9496c16af` | [log](receipts/JohnsonCell/20261127T204412763332Z.log) |
| `T2Quantum.JohnsonComplement` | `4d8e3a6c224f99e825bf7e6d7ff0f6526bddb09e0bfcf028eff9ae67538cf031` | `0a0870ba3ae65e2e952f24c744bb567c0352df1217abf4a3864f58ff69878b8c` | [log](receipts/JohnsonComplement/20261127T203954895806Z.log) |
| `T2Quantum.JohnsonComplexMask` | `c1462e0e2c039196cef701a83d187751a7ae73da3e4bf091c41d8de4274c7851` | `d451477df8c70a075d3314ead42aacc6cd195d409d62c5776f045e5c934a584f` | [log](receipts/JohnsonComplexMask/20261127T203534453618Z.log) |
| `T2Quantum.JohnsonCubic` | `898a6cfa272836ab18c9d92ddf0deee3d4802a22d8920f027b16363491d1797d` | `dd4456a6da8e7e32a0a0674c53bd2dfccd91f9a9462032f0599def21ce06d2c8` | [log](receipts/JohnsonCubic/20261127T202857362610Z.log) |
| `T2Quantum.JohnsonEigenMask` | `9b718e330ffbf79920482293e8eaf9b9a936d40b9b917b5e16691ac3fdbceb57` | `68b01d2abfebd929d7075a04a2ac228e5e141543df0f490e881709848d9ea3e1` | [log](receipts/JohnsonEigenMask/20261127T205234809228Z.log) |
| `T2Quantum.JohnsonFindAll` | `7ee93bc165c3ee4da603ce052701963b9f56c3e461c9e8cf3cce9acdf850f402` | `e6fc94072fd56bea656dcafab53de1b09d69ea5cff5e147f58ec4dbc23bcf78d` | [log](receipts/JohnsonFindAll/20261127T205744307842Z.log) |
| `T2Quantum.JohnsonIncidence` | `342bf8279ac6b543b0c45c293ee3165cca93dd69b0dd25eafa072eaad5110f68` | `35f3df2b0e6c2b13c5190d477f305e2d05809f20cd3164ad9ffef71845b6f7fe` | [log](receipts/JohnsonIncidence/20261127T203658876879Z.log) |
| `T2Quantum.JohnsonMask` | `4eefaaea8bec9b87cebdf879902f4bb0f9a4d5b8735b16fa675ecd5f3f244666` | `85b1d9054cced97e8baf6e1a77edfe1ee93cc4582cee2451f6c50092e90b62ab` | [log](receipts/JohnsonMask/20261127T204256394655Z.log) |
| `T2Quantum.JohnsonMaskTransport` | `f932cfcbd90436d40eb6993c36a67f33c463a569829177dfac69c02389d18c17` | `320e40c448d5bf709e2e2d685b2794ed332b2e9b932a32db5ffee03e2f11a6ef` | [log](receipts/JohnsonMaskTransport/20261127T204248294173Z.log) |
| `T2Quantum.JohnsonPolynomial` | `524994a2a0aac6e5e4c520eacd2f95012a983c6b7f0f76b77f5be6e6ea94bbab` | `52c30f4739ce09c963ae2b7b60427a77ef662bd92b8be15bc20b5932fff2eae0` | [log](receipts/JohnsonPolynomial/20261127T202951684203Z.log) |
| `T2Quantum.JohnsonReduction` | `1575155d0e68cfe624a0f35505b95e38d8c5d1a7ace27ebefbf12d9b547c7a2f` | `2bcf97c42d416ea2eae61255b4718550271b7d9197fdf88909fe8d7ac445fe08` | [log](receipts/JohnsonReduction/20261127T204219402410Z.log) |
| `T2Quantum.JohnsonRelabel` | `876535c760e98cc63c49d5afaecf067ee89b140bfd33e473c84743115c47120c` | `13a01699a87ce2913046441b70a9413d1cec8cf3985ff4d7e22ae767b4b40c06` | [log](receipts/JohnsonRelabel/20261127T204059081438Z.log) |
| `T2Quantum.JohnsonSingleton` | `13663472d89ac39eb6e48f2705a6424f6fbbcdf758c63c8d90fbecb708ece147` | `ad7e8cb939abe6f7d3da0f312b64a842071fecc1eea8d51241008807669b2633` | [log](receipts/JohnsonSingleton/20261127T204409458703Z.log) |
| `T2Quantum.JohnsonSpectralAction` | `9a528d988dd0eabb52d9565e01e0473262e1b8759f1f1687e4f6a663c09a5930` | `d93ada496aedaeb319962baacf8ba8de245efc0ecbaffdff42d980b2b3f956ee` | [log](receipts/JohnsonSpectralAction/20261127T204143642744Z.log) |
| `T2Quantum.JohnsonSpectralCubic` | `3159de0aa7fbea41a48ddee94565aedb0b2bbc434d94e4b6e74fae461005d4a8` | `11fbf87a1f591538500e580c5f283c8874b6143121967da89d8e5953ed9eda50` | [log](receipts/JohnsonSpectralCubic/20261127T205554405827Z.log) |
| `T2Quantum.JohnsonTrace` | `cb9dbc79a6cca22a82fa5078b82b681a22bd4d71c99eabfac1fa5ff032850ffe` | `5d3aa5a43eb9ba4b1f95eb70262825f7f98e3e99d22e0ba0982ff04a083b52a0` | [log](receipts/JohnsonTrace/20261127T204419231726Z.log) |
| `T2Quantum.SingletonStar` | `0a1d7c570b4088d02f57fe7485fba22397351c5f44303b9bc2aa30f6f7acf9b7` | `ceaa10ce629948e13b5e3a14b1392b197cfbe910139cd5b6618871f066897c88` | [log](receipts/SingletonStar/20261127T202328091593Z.log) |
| `T2Quantum.THCAlphaLowerBound` | `a92b76085ebbe9a00473a842f8399a78422a57e5d6fb11da90082ccd9c819027` | `7f55b4399821851ac170476dbc59d75721f7b9ae6c15394d15cd7bd9e2aec4f2` | [log](receipts/THCAlphaLowerBound/20261127T200832138547Z.log) |

## Exact axiom outputs

### T2Quantum.AltN0Level1

```text
'T2Quantum.Level1.trajectory_error' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Level1.orbit_error_1024_512' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.BooleanDecomposition

```text
'T2Quantum.BooleanLadder.slice_decomposition' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.BooleanLadder.chain_eigen' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.BooleanLadder.down_surjective_onLevel' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.BooleanLadder.distinct_chains_orthogonal' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.BooleanLadder.slice_finrank' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.BooleanLadder.primitive_multiplicity' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.BooleanIncidence

Definitions only.

### T2Quantum.BooleanLadder

```text
'T2Quantum.BooleanLadder.up_adjoint' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.BooleanLadder.down_up_commutator' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.BooleanLadder.ascent_level' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.BooleanLadder.primitive_lower' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.BooleanLadder.primitive_norm_step' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.BooleanLadder.primitive_norm_product' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.FiberAsymptotics

```text
'T2Quantum.fiberBound_asymptotic' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.fiberCoefficient_1024' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.FiberAverage

```text
'T2Quantum.lastElement_doubleCount' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.uniformMean_of_lastElement' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.FiberCircuit

```text
'T2Quantum.Fiber.embedded_insert' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Fiber.singleton_compression' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Fiber.fiber_sum_lower' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.GroverFindAllLowerBound

```text
'T2Quantum.FindAll.actual_expected_rounds' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.FindAll.finite' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.FindAll.asymptotic_actual' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.FindAll.cell_1024_512_actual' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.FindAll.cell_1024_512_at_twenty' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.FindAll.asymptotic_relative' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.FindAll.cell_1024_512_relative' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.FindAll.combined_actual_expected_rounds' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.HarmonicCertificate

```text
'T2Quantum.harmonic512_upper' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.fiber_cell_ratio_arithmetic' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.JohnsonAddress

```text
'T2Quantum.BooleanLadder.up_absent' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.BooleanLadder.up_present' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.BooleanLadder.down_absent' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.BooleanLadder.down_present' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.BooleanLadder.iterate_up_absent' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.BooleanLadder.iterate_up_present' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.BooleanLadder.lifted_primitives' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.BooleanLadder.branching_columns' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.JohnsonAdversary

```text
'T2Quantum.Johnson.progress_initial' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.progress_halt' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.progress_isometry' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.progress_instrument' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.progress_register_measurement' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.parallel_eq_slot_product' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.parallel_charge' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.block_energy' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.rotated_block' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.centered_first' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.finiteBound_of_saturated_gaps' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.relative_coefficient' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.cell_relative_coefficient' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.cell_speedup' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.exists_centered_spectrum' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.saturated_block' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.JohnsonCell

```text
'T2Quantum.Johnson.dyadic_limit' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.coefficient_of_eventual_comparison' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.cell_of_eventual_comparison' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.cell_absolute_coefficient' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.JohnsonComplement

```text
'T2Quantum.Johnson.finiteBound_complement_form' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.adversary_of_complement' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.JohnsonComplexMask

```text
'T2Quantum.Johnson.realQuadratic_of_cubic' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.complexMask_of_cubic' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.JohnsonCubic

```text
'T2Quantum.Johnson.cross_action' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.saturated_cross_product' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.cubic_quadratic_bound' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.JohnsonEigenMask

```text
'T2Quantum.Johnson.cubic_of_primitive_action' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.JohnsonFindAll

```text
'T2Quantum.Johnson.sparse_adversary' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.all_adversary' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.actual_expected_rounds' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.actual_expected_rounds_formula' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.finite' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.asymptotic_actual' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.asymptotic_relative' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.cell_1024_512' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.cell_1024_512_actual' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.cell_1024_512_speedup' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.cell_1024_512_GR0_enclosure' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.cell_1024_512_rational' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.JohnsonIncidence

```text
'T2Quantum.Johnson.incidenceKernel_apply' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.sum_extensions' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.incidenceKernel_const' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.spectralMatrix_eigen' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.spectralMatrix_symmetric' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.spectralMatrix_rowSum' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.JohnsonMask

```text
'T2Quantum.Johnson.cube_on_slice' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.JohnsonMaskTransport

```text
'T2Quantum.Johnson.mask_transport' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.JohnsonPolynomial

```text
'T2Quantum.Johnson.relabel_transitive' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.eigenvalue_injective' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.spectralPolynomial_eval' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.spectralMatrix_relabel' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.spectralMatrix_diag_of_trace' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.JohnsonReduction

```text
'T2Quantum.Johnson.phase_loss' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.round_of_masks' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.block_sum_le' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.real_mask_to_complex' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.adversary_expected_of_round' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.adversary_finite_of_round' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.adversary_finite' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.finiteBound_of_matrix' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.expectedBound_of_matrix' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.finiteBound_limit' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.harmonic_reverse' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.finiteBound_harmonic_limit' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.JohnsonRelabel

```text
'T2Quantum.Johnson.up_pull' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.down_pull' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.sample_extend' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.extend_sample' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.extend_level' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.JohnsonSingleton

```text
'T2Quantum.Johnson.singleton_expected' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.JohnsonSpectralAction

```text
'T2Quantum.Johnson.extended_primitive' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.JohnsonSpectralCubic

```text
'T2Quantum.Johnson.spectralMatrix_mask_cubic' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.JohnsonTrace

```text
'T2Quantum.Johnson.trace_rectangular' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.spectralMatrix_trace' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Johnson.centered_diagonal_zero' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.SingletonStar

```text
'T2Quantum.Star.row_sum' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.Star.real_star_mask' depends on axioms: [propext, Classical.choice, Quot.sound]
```

### T2Quantum.THCAlphaLowerBound

```text
'T2Quantum.THC.compression_norm_le_one' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.THC.encoded_compression_norm_le' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.THC.rayleigh_span_le_alpha' depends on axioms: [propext, Classical.choice, Quot.sound]
'T2Quantum.THC.qpeWalkSteps_mono' depends on axioms: [propext, Classical.choice, Quot.sound]
```
