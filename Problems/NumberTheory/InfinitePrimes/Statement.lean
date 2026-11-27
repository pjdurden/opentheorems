import Mathlib

namespace PequalNP.InfinitePrimes

/-- For every natural number `n` there is a prime at least as large as `n`. -/
def Statement : Prop := ∀ n : ℕ, ∃ p, n ≤ p ∧ p.Prime

end PequalNP.InfinitePrimes
