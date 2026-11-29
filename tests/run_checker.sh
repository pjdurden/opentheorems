#!/usr/bin/env bash
# Every file in tests/bad must be REJECTED by Check.lean (or fail to build); the solved example must be ACCEPTED.
set -u
cd "$(dirname "$0")/.."
dst=Problems/NumberTheory/Goldbach/Proof.lean
fail=0
for f in tests/bad/*.lean; do
  cp "$f" "$dst"
  if ! lake build Problems.NumberTheory.Goldbach.Proof >/dev/null 2>&1; then
    echo "PASS $(basename $f): does not build"; continue
  fi
  out=$(lake env lean --run Check.lean Problems.NumberTheory.Goldbach Goldbach proof 2>&1 | tail -1)
  case "$out" in REJECTED*) echo "PASS $(basename $f): $out";; *) echo "FAIL $(basename $f): $out"; fail=1;; esac
done
rm -f "$dst"; rm -rf .lake/build/lib/lean/Problems/NumberTheory/Goldbach/Proof.* .lake/build/ir/Problems/NumberTheory/Goldbach/Proof.*
out=$(lake env lean --run Check.lean Problems.NumberTheory.InfinitePrimes InfinitePrimes proof 2>&1 | tail -1)
case "$out" in ACCEPTED*) echo "PASS good: $out";; *) echo "FAIL good: $out"; fail=1;; esac
# a disproof of a false statement must be ACCEPTED, as a disproof only
t=Problems/Zz/FalseClaim; mkdir -p $t
printf 'import Mathlib\nnamespace OpenTheorems.FalseClaim\ndef Statement : Prop := (1 : ℕ) = 2\nend OpenTheorems.FalseClaim\n' > $t/Statement.lean
printf 'import Mathlib\nimport Problems.Zz.FalseClaim.Statement\ntheorem OpenTheorems.FalseClaim.main : ¬ OpenTheorems.FalseClaim.Statement := by\n  simp [OpenTheorems.FalseClaim.Statement]\n' > $t/Disproof.lean
lake build Problems.Zz.FalseClaim.Disproof >/dev/null 2>&1 || echo "FAIL disproof fixture does not build"
out=$(lake env lean --run Check.lean Problems.Zz.FalseClaim FalseClaim disproof 2>&1 | tail -1)
case "$out" in ACCEPTED*) echo "PASS disproof: $out";; *) echo "FAIL disproof: $out"; fail=1;; esac
cp $t/Disproof.lean $t/Proof.lean; lake build Problems.Zz.FalseClaim.Proof >/dev/null 2>&1
out=$(lake env lean --run Check.lean Problems.Zz.FalseClaim FalseClaim proof 2>&1 | tail -1)
case "$out" in REJECTED*) echo "PASS disproof-as-proof: $out";; *) echo "FAIL disproof-as-proof: $out"; fail=1;; esac
rm -rf $t .lake/build/lib/lean/Problems/Zz .lake/build/ir/Problems/Zz
exit $fail
