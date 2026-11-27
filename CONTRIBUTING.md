# Contributing

There are three kinds of contribution, and each is a separate PR.

## 1. Submit a problem
Open an issue with the "Submit a problem" form. It gets the `needs-formalization` label.

## 2. Formalize a problem
1. Comment `/claim` on the issue.
2. Add `Problems/<Area>/<Slug>/Statement.lean`:
   ```lean
   import Mathlib
   namespace OpenTheorems.<Slug>
   def Statement : Prop := ...
   end OpenTheorems.<Slug>
   ```
   and `meta.toml` (copy an existing one).
3. Run `python3 scripts/check.py --update-lock` and commit `statements.lock`.
4. A maintainer reviews that the Lean says exactly what the English says. Watch for off-by-one
   bounds, `ℕ` subtraction, division by zero, and missing hypotheses that make the statement trivial.
5. On merge the issue gets the `open` label and the statement is frozen.

## 3. Solve a problem
1. Comment `/claim` on the issue. Claims expire after 14 days without an open PR; `/unclaim` to release.
2. Add `Problems/<Area>/<Slug>/Proof.lean`:
   ```lean
   import Problems.<Area>.<Slug>.Statement
   namespace OpenTheorems.<Slug>
   theorem main : Statement := ...
   end OpenTheorems.<Slug>
   ```
   and put your name in `solved_by` in `meta.toml`. Helper lemmas may live in `Proof.lean`.
3. Do not touch `Statement.lean` or `statements.lock`; CI rejects a proof PR that does.
4. CI must pass `lake build` and `python3 scripts/check.py`. Once green, it is merged.

AI-assisted proofs are welcome; the kernel is the judge. Say in the PR if you used one.

## Labels
`needs-formalization` → `open` → `claimed` → (closed when solved).

## Maintainers
Maintainers review statements for faithfulness and own `Check.lean`, `scripts/` and `statements.lock`.
If you would like to help, open an issue titled "Maintainer: <your handle>".
