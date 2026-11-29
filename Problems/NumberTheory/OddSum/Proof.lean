import Mathlib
import Problems.NumberTheory.OddSum.Statement

theorem OpenTheorems.OddSum.main : OpenTheorems.OddSum.Statement := by
  intro n
  induction n with
  | zero => simp
  | succ k ih => rw [Finset.sum_range_succ, ih]; ring
