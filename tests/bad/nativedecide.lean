import Problems.NumberTheory.Goldbach.Statement
theorem OpenTheorems.Goldbach.h : 2 + 2 = 4 := by native_decide
theorem OpenTheorems.Goldbach.main : OpenTheorems.Goldbach.Statement := by
  have := OpenTheorems.Goldbach.h
  exact sorry
