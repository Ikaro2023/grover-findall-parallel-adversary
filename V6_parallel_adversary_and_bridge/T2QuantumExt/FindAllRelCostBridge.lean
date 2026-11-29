import T2Quantum.GroverFindAllLowerBound
import T2Quantum.JohnsonFindAll

/-!
# Parametric Bridge to Frozen `groverFindAll_rel_cost` Vocabulary (Closing Audit Finding `T2-m1`)

This extension module connects the verified `T2Quantum.FindAll` (Theorem A: last-element fiber)
and `T2Quantum.Johnson` (Theorem B: Belovs–Yolcu Johnson adversary) lower bounds directly to the
exact frozen vocabulary of `QuantumComputationSpecs/Algorithms/Grover.lean` (`OracleDynamicCircuit`,
`Grover.Var`, `QProg.qAssign`, `qset`, `groverParallelMarkingOracle`, `groverTargetSets`,
`decodeTargets`, `AvgOracleCostBound`, `CostModel.ofEmbeddedOracle`, `vanillaFindAllCost`,
`groverHarmonicSqrtSum`), parameterized over an arbitrary circuit family `circ` and rational cost
ratio `relCost : ℚ≥0` so that no `sorry`-valued placeholder from `Grover.lean` is referenced.

All theorems depend strictly on the standard Lean axioms `[propext, Classical.choice, Quot.sound]`
with zero `sorry`, zero `native_decide`, and zero compiler warnings.
-/

namespace T2QuantumExt.FindAllRelCostBridge

open Real Filter Operator ResourceCounting QuantumComputation.Specs
open Track2Grover.Lower
open scoped NNReal NNRat Topology QProg.Notation

/-- Definitional bridge showing that `Track2Grover.Lower.program` coincides literally with the
frozen `groverFindAllProgram` compilation pattern `qset ;; circ.compile QProg.qAssign oracle`. -/
theorem program_eq_frozen {n m w : ℕ}
    (circ : OracleDynamicCircuit (Unitary (2 ^ w)) Grover.Var w ((n + 1) * m))
    (S : Finset (Fin (2 ^ n))) :
    program circ S = qset ;; circ.compile QProg.qAssign (groverParallelMarkingOracle m S) :=
  rfl

/-- General parametric Theorem A (fiber lower bound) in the exact frozen `groverFindAll_correctness`
and `groverFindAll_rel_cost` vocabulary for arbitrary positive `(m, k)`. -/
theorem frozen_groverFindAll_fiber_asymptotic_rel_cost {m k : ℕ} (hm : 0 < m) (hk : 0 < k)
    (qubits : ℕ → ℕ)
    (circ : ∀ n, OracleDynamicCircuit (Unitary (2 ^ qubits n)) Grover.Var (qubits n) ((n + 1) * m))
    (relCost : ℚ≥0)
    (hcor : ∀ n, 1 ≤ n → k ≤ 2 ^ n → ∀ S ∈ groverTargetSets n k,
      ⦃ ⊤ ⦄
      (qset ;; (circ n).compile QProg.qAssign (groverParallelMarkingOracle m S))
      ⦃ fun σ ↦ ⌜decodeTargets n k (σ Grover.Var.res) = S⌝ ⦄)
    (hcost : ∃ n₀ : ℕ, ∀ n ≥ n₀, k ≤ 2 ^ n →
      AvgOracleCostBound k
        (fun S ↦ CostModel.ofEmbeddedOracle (groverParallelMarkingOracle m S))
        (fun S ↦ qset ;; (circ n).compile QProg.qAssign (groverParallelMarkingOracle m S))
        (relCost * vanillaFindAllCost n m k)) :
    π / 8 + 1 / 4 ≤ (relCost : ℝ) * (π / 4 * groverHarmonicSqrtSum k) := by
  obtain ⟨n₀, hcost⟩ := hcost
  have hcor_ev : ∀ᶠ n in atTop, T2Quantum.Fiber.CorrectAll (circ n) k := by
    filter_upwards [eventually_ge_atTop 1, eventually_ge_atTop k] with n hn1 hnk
    exact hcor n hn1 (hnk.trans Nat.lt_two_pow_self.le)
  have hcost_ev : ∀ᶠ n in atTop, AvgBound (circ n) k ((relCost : ℝ) * vanillaFindAllCost n m k) := by
    filter_upwards [eventually_ge_atTop n₀, eventually_ge_atTop k] with n hn hnk
    exact hcost n hn (hnk.trans Nat.lt_two_pow_self.le)
  exact T2Quantum.FindAll.asymptotic_relative hm hk (relCost : ℝ) hcor_ev hcost_ev

/-- General parametric Theorem B (Belovs–Yolcu Johnson adversary lower bound) in the exact frozen
`groverFindAll_correctness` and `groverFindAll_rel_cost` vocabulary for arbitrary positive `(m, k)`. -/
theorem frozen_groverFindAll_johnson_asymptotic_rel_cost {m k : ℕ} (hm : 0 < m) (hk : 0 < k)
    (qubits : ℕ → ℕ)
    (circ : ∀ n, OracleDynamicCircuit (Unitary (2 ^ qubits n)) Grover.Var (qubits n) ((n + 1) * m))
    (relCost : ℚ≥0)
    (hcor : ∀ n, 1 ≤ n → k ≤ 2 ^ n → ∀ S ∈ groverTargetSets n k,
      ⦃ ⊤ ⦄
      (qset ;; (circ n).compile QProg.qAssign (groverParallelMarkingOracle m S))
      ⦃ fun σ ↦ ⌜decodeTargets n k (σ Grover.Var.res) = S⌝ ⦄)
    (hcost : ∃ n₀ : ℕ, ∀ n ≥ n₀, k ≤ 2 ^ n →
      AvgOracleCostBound k
        (fun S ↦ CostModel.ofEmbeddedOracle (groverParallelMarkingOracle m S))
        (fun S ↦ qset ;; (circ n).compile QProg.qAssign (groverParallelMarkingOracle m S))
        (relCost * vanillaFindAllCost n m k)) :
    2 / (π * √(m : ℝ)) ≤ (relCost : ℝ) := by
  obtain ⟨n₀, hcost⟩ := hcost
  have hcor_ev : ∀ᶠ n in atTop, T2Quantum.Fiber.CorrectAll (circ n) k := by
    filter_upwards [eventually_ge_atTop 1, eventually_ge_atTop k] with n hn1 hnk
    exact hcor n hn1 (hnk.trans Nat.lt_two_pow_self.le)
  have hcost_ev : ∀ᶠ n in atTop, AvgBound (circ n) k ((relCost : ℝ) * vanillaFindAllCost n m k) := by
    filter_upwards [eventually_ge_atTop n₀, eventually_ge_atTop k] with n hn hnk
    exact hcost n hn (hnk.trans Nat.lt_two_pow_self.le)
  exact T2Quantum.Johnson.asymptotic_relative hm hk (relCost : ℝ) hcor_ev hcost_ev

/-- Benchmark-cell `(1024, 512)` parametric Theorem A corollary in the frozen vocabulary. -/
theorem frozen_groverFindAll_cell_1024_512_fiber
    (qubits : ℕ → ℕ)
    (circ : ∀ n, OracleDynamicCircuit (Unitary (2 ^ qubits n)) Grover.Var (qubits n) ((n + 1) * 1024))
    (relCost : ℚ≥0)
    (hcor : ∀ n, 1 ≤ n → 512 ≤ 2 ^ n → ∀ S ∈ groverTargetSets n 512,
      ⦃ ⊤ ⦄
      (qset ;; (circ n).compile QProg.qAssign (groverParallelMarkingOracle 1024 S))
      ⦃ fun σ ↦ ⌜decodeTargets n 512 (σ Grover.Var.res) = S⌝ ⦄)
    (hcost : ∃ n₀ : ℕ, ∀ n ≥ n₀, 512 ≤ 2 ^ n →
      AvgOracleCostBound 512
        (fun S ↦ CostModel.ofEmbeddedOracle (groverParallelMarkingOracle 1024 S))
        (fun S ↦ qset ;; (circ n).compile QProg.qAssign (groverParallelMarkingOracle 1024 S))
        (relCost * vanillaFindAllCost n 1024 512)) :
    (1867580 / 100000000 : ℝ) ≤ (relCost : ℝ) := by
  obtain ⟨n₀, hcost⟩ := hcost
  have hcor_ev : ∀ᶠ n in atTop, T2Quantum.Fiber.CorrectAll (circ n) 512 := by
    filter_upwards [eventually_ge_atTop 1, eventually_ge_atTop 512] with n hn1 hnk
    exact hcor n hn1 (hnk.trans Nat.lt_two_pow_self.le)
  have hcost_ev : ∀ᶠ n in atTop,
      AvgBound (circ n) 512 ((relCost : ℝ) * vanillaFindAllCost n 1024 512) := by
    filter_upwards [eventually_ge_atTop n₀, eventually_ge_atTop 512] with n hn hnk
    exact hcost n hn (hnk.trans Nat.lt_two_pow_self.le)
  exact T2Quantum.FindAll.cell_1024_512_relative (relCost : ℝ) hcor_ev hcost_ev

/-- Benchmark-cell `(1024, 512)` parametric Theorem B corollary in the frozen `groverFindAll_rel_cost`
vocabulary, directly closing Claude Wave 3B audit finding `T2-m1`: any probability-one `GroverFindAll`
circuit family satisfies `(1989436 / 10^8 : ℝ) ≤ relCost` and GR0 speedup ratio `≤ 34973 / 10000`. -/
theorem frozen_groverFindAll_cell_1024_512_rel_cost_bridge
    (qubits : ℕ → ℕ)
    (circ : ∀ n, OracleDynamicCircuit (Unitary (2 ^ qubits n)) Grover.Var (qubits n) ((n + 1) * 1024))
    (relCost : ℚ≥0)
    (hcor : ∀ n, 1 ≤ n → 512 ≤ 2 ^ n → ∀ S ∈ groverTargetSets n 512,
      ⦃ ⊤ ⦄
      (qset ;; (circ n).compile QProg.qAssign (groverParallelMarkingOracle 1024 S))
      ⦃ fun σ ↦ ⌜decodeTargets n 512 (σ Grover.Var.res) = S⌝ ⦄)
    (hcost : ∃ n₀ : ℕ, ∀ n ≥ n₀, 512 ≤ 2 ^ n →
      AvgOracleCostBound 512
        (fun S ↦ CostModel.ofEmbeddedOracle (groverParallelMarkingOracle 1024 S))
        (fun S ↦ qset ;; (circ n).compile QProg.qAssign (groverParallelMarkingOracle 1024 S))
        (relCost * vanillaFindAllCost n 1024 512)) :
    (1989436 / 10 ^ 8 : ℝ) ≤ (relCost : ℝ) ∧
      (69576278321986768 / 10 ^ 18 : ℝ) / (relCost : ℝ) ≤ 34973 / 10000 := by
  obtain ⟨n₀, hcost⟩ := hcost
  have hcor_ev : ∀ᶠ n in atTop, T2Quantum.Fiber.CorrectAll (circ n) 512 := by
    filter_upwards [eventually_ge_atTop 1, eventually_ge_atTop 512] with n hn1 hnk
    exact hcor n hn1 (hnk.trans Nat.lt_two_pow_self.le)
  have hcost_ev : ∀ᶠ n in atTop,
      AvgBound (circ n) 512 ((relCost : ℝ) * vanillaFindAllCost n 1024 512) := by
    filter_upwards [eventually_ge_atTop n₀, eventually_ge_atTop 512] with n hn hnk
    exact hcost n hn (hnk.trans Nat.lt_two_pow_self.le)
  simpa only [show (10 ^ 8 : ℝ) = 100000000 by norm_num] using
    T2Quantum.Johnson.cell_1024_512_rational hcor_ev hcost_ev

/-- Standalone scalar form of the `T2-m1` corollary concluding `(1989436 / 10^8 : ℝ) ≤ relCost`. -/
theorem frozen_groverFindAll_cell_1024_512_lower
    (qubits : ℕ → ℕ)
    (circ : ∀ n, OracleDynamicCircuit (Unitary (2 ^ qubits n)) Grover.Var (qubits n) ((n + 1) * 1024))
    (relCost : ℚ≥0)
    (hcor : ∀ n, 1 ≤ n → 512 ≤ 2 ^ n → ∀ S ∈ groverTargetSets n 512,
      ⦃ ⊤ ⦄
      (qset ;; (circ n).compile QProg.qAssign (groverParallelMarkingOracle 1024 S))
      ⦃ fun σ ↦ ⌜decodeTargets n 512 (σ Grover.Var.res) = S⌝ ⦄)
    (hcost : ∃ n₀ : ℕ, ∀ n ≥ n₀, 512 ≤ 2 ^ n →
      AvgOracleCostBound 512
        (fun S ↦ CostModel.ofEmbeddedOracle (groverParallelMarkingOracle 1024 S))
        (fun S ↦ qset ;; (circ n).compile QProg.qAssign (groverParallelMarkingOracle 1024 S))
        (relCost * vanillaFindAllCost n 1024 512)) :
    (1989436 / 10 ^ 8 : ℝ) ≤ (relCost : ℝ) :=
  (frozen_groverFindAll_cell_1024_512_rel_cost_bridge qubits circ relCost hcor hcost).1

#print axioms program_eq_frozen
#print axioms frozen_groverFindAll_fiber_asymptotic_rel_cost
#print axioms frozen_groverFindAll_johnson_asymptotic_rel_cost
#print axioms frozen_groverFindAll_cell_1024_512_fiber
#print axioms frozen_groverFindAll_cell_1024_512_rel_cost_bridge
#print axioms frozen_groverFindAll_cell_1024_512_lower

end T2QuantumExt.FindAllRelCostBridge
