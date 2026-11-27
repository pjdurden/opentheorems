import Mathlib

namespace OpenTheorems.Goldbach

/-- Every even natural number greater than 2 is the sum of two primes. -/
def Statement : Prop :=
  ∀ n : ℕ, 2 < n → Even n → ∃ p q, p.Prime ∧ q.Prime ∧ p + q = n

end OpenTheorems.Goldbach
