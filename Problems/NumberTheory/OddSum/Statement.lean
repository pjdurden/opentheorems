import Mathlib

namespace OpenTheorems.OddSum

/-- The sum of the first `n` odd numbers is `n ^ 2`. -/
def Statement : Prop := ∀ n : ℕ, ∑ i ∈ Finset.range n, (2 * i + 1) = n ^ 2

end OpenTheorems.OddSum
