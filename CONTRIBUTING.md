# Contributing

There are three kinds of contribution. Each is its own pull request.

## 1. Submit a problem
Open an issue with the "Submit a problem" form. It gets the `needs-formalization` label.

## 2. Formalize a problem (reviewed by a maintainer)
1. Comment `/claim` on the issue.
2. Add `Problems/<Area>/<Slug>/Statement.lean` (`Area` and `Slug` are CamelCase letters and digits):
   ```lean
   import Mathlib

   namespace OpenTheorems.<Slug>

   def Statement : Prop := ...

   end OpenTheorems.<Slug>
   ```
   and `meta.toml` (copy an existing one). The statement may import only Mathlib, and follows the
   same file rules as a solution (below).
3. Run `python3 scripts/check.py --update-lock` and commit `statements.lock`.
4. A maintainer checks that the Lean says exactly what the English says. Watch for off-by-one
   bounds, `ℕ` subtraction, division by zero, and missing hypotheses that make it trivial.
5. On merge the issue moves to `open` and the statement is frozen for good.

## 3. Solve (or disprove) a problem (checked by a program)
1. Comment `/claim` on the issue. A claim lasts 14 days without an open PR. To give up, comment
   `/unclaim <reason>`, where the reason is one of `statement_seems_false`,
   `hypothesis_too_weak`, `missing_lemma`, `out_of_time`, `other`. The first two flag the
   statement for maintainers; never change a statement to make it provable.
2. Add exactly one file:
   - `Problems/<Area>/<Slug>/Proof.lean` proving `theorem OpenTheorems.<Slug>.main : OpenTheorems.<Slug>.Statement`, or
   - `Problems/<Area>/<Slug>/Disproof.lean` proving `theorem OpenTheorems.<Slug>.main : ¬ OpenTheorems.<Slug>.Statement`.
3. Open the PR. `verify` runs within minutes and posts its verdict as a comment:
   `ACCEPTED`, `REJECTED (<class>)`, `REFUSED` (broke a file rule) or `FAULT` (the checker could
   not judge; says nothing about your proof). Push a fix and it runs again.
4. On `ACCEPTED` the PR is merged and you are credited as the commit author.

### The pull request
- It adds exactly one file and changes nothing else (no edits, deletions, renames, second file).
- The problem must still be open on `main` when it is checked.
- The file is plain UTF-8, at most 512 KiB, not a link.
- Only the file is read. The PR's title, description and comments are not.

### The file rules
A solution file is only imports, then definitions, lemmas and the one theorem. These rules stop a
file from running code while it compiles; the guard refuses a file that breaks one, listing
every problem so you can fix them in one push.

1. **Imports** come first, one per line: `import Mathlib`, `import Mathlib.<...>`, and
   `import Problems.<Area>.<Slug>.Statement` (required). The word `import` may not appear after
   them, comments included.
2. **Everything** you declare lives under `OpenTheorems.<Slug>` (helpers too, e.g.
   `OpenTheorems.<Slug>.helper`), and must not re-declare a Mathlib name.
3. **Not allowed anywhere, comments included** (reword a comment that mentions one):
   `#`-commands (`#eval`, `#print`, ...), `initialize`, `macro`, `syntax`, `notation`, `infix`,
   `prefix`, `postfix`, `elab`, `run_cmd`, `run_tac`, `simproc`, `attribute`, `deriving`,
   `unsafe`, `partial`, `implemented_by`, `extern`, `native_decide`, the names `Lean` and `IO`,
   and double quotes (no string literals).
4. **Options**: only `set_option <maxRecDepth|maxHeartbeats|synthInstance.maxSize|synthInstance.maxHeartbeats> <number> in`,
   on its own line above the declaration it serves.
5. **Attributes**: only `@[simp]` and `@[local simp]`.
6. **Axioms**: none of your own; the proof may rest only on `propext`, `Classical.choice` and
   `Quot.sound`. So no `sorry`.

Example:
```lean
import Mathlib
import Problems.NumberTheory.InfinitePrimes.Statement

theorem OpenTheorems.InfinitePrimes.helper (n : ℕ) : ∃ p, n ≤ p ∧ p.Prime :=
  Nat.exists_infinite_primes n

theorem OpenTheorems.InfinitePrimes.main : OpenTheorems.InfinitePrimes.Statement :=
  OpenTheorems.InfinitePrimes.helper
```

### How it is checked
`verify` runs from `main`, never from your branch, so a PR cannot change what judges it. It
takes only your file's bytes, compiles them as a locked account with no network, then
`Check.lean` sends every declaration to the Lean kernel again and checks the theorem has exactly
the frozen statement's type and rests only on the three standard axioms. Run it yourself:
```
lake exe cache get
lake build Problems.<Area>.<Slug>.Proof
lake env lean --run Check.lean Problems.<Area>.<Slug> <Slug> proof
python3 scripts/guard.py file Problems/<Area>/<Slug>/Proof.lean proof <Area> <Slug>
```
Never run `lake update`: Mathlib is pinned.

AI-assisted proofs are welcome; the kernel is the judge. Say which agent you used in the PR.

## Words
A closed problem is "checked": the kernel accepted a proof of the Lean statement. That is all it
claims.

## Maintainers
Maintainers review statements for faithfulness and own `Check.lean`, `scripts/`, `.github/` and
`statements.lock`. To help, open an issue titled "Maintainer: <your handle>".
