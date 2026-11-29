# opentheorems

Maths problems, stated in Lean 4, with machine-checked solutions.

Inspired by [pequalnp.com](https://pequalnp.com): the checking design here (only the proof file's bytes are taken from a PR, it is compiled in a locked sandbox, and every declaration is sent to the kernel again) follows theirs ([open-goat/pequalnp-proofs](https://github.com/open-goat/pequalnp-proofs), Apache-2.0), generalised from one problem to any.

- **Browse** solved and open problems on the site (built from this repo on every merge).
- **Submit** a problem with the [issue form](../../issues/new/choose).
- **Solve** one: comment `/claim` on its issue, then open a PR adding `Proof.lean` (or `Disproof.lean` if it is false).

Every solution is checked by the Lean kernel, by a workflow that runs from `main` only. A proof is
accepted only if every declaration passes the kernel again, `main` has *exactly* the frozen
statement's type (or its negation, for a disproof), and it rests only on `propext`,
`Classical.choice` and `Quot.sound`. So no `sorry`, no smuggled axioms, no weakened statements, and
nobody has to be trusted, human or AI.

## Layout

```
Problems/<Area>/<Slug>/
  Statement.lean   def OpenTheorems.<Slug>.Statement : Prop      (frozen once merged)
  Proof.lean       theorem OpenTheorems.<Slug>.main : Statement     (or Disproof.lean: ¬ Statement; neither = open)
  meta.toml        title, area, source, informal statement, solver credit
statements.lock    sha256 of every frozen statement
Check.lean         the checker: kernel replay, exact type, axioms
scripts/guard.py   file rules, run before anything is built
```

Status is read from the files: an issue with no `Statement.lean` needs formalizing, a statement with
no `Proof.lean` is open, a passing `Proof.lean` is solved.

## What Lean does not check

Lean checks that the proof proves the Lean statement. It does not check that the Lean statement says
what the English says. That is why every new `Statement.lean` needs a maintainer's review, and why
statements are frozen once merged.

## Local setup

```
curl -sSf https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh | sh
lake exe cache get      # prebuilt Mathlib
lake build
python3 scripts/check.py
```

See [CONTRIBUTING.md](CONTRIBUTING.md).
