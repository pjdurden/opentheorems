"""python3 -m unittest tests/test_guard.py   (no Lean needed)"""
import base64, hashlib, json, pathlib, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
GUARD = [sys.executable, str(ROOT / "scripts" / "guard.py")]
HDR = "import Mathlib\nimport Problems.NumberTheory.Goldbach.Statement\n\n"
GOOD = HDR + "theorem OpenTheorems.Goldbach.main : OpenTheorems.Goldbach.Statement := by\n  simp\n"


def blob(raw):
    return hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()


def run_file(text, kind="proof", area="NumberTheory", slug="Goldbach"):
    with tempfile.NamedTemporaryFile("wb", suffix=".lean", delete=False) as f:
        f.write(text.encode() if isinstance(text, str) else text)
    args = ["file", f.name, kind] + ([area, slug] if kind != "statement" else [])
    return subprocess.run(GUARD + args, capture_output=True, text=True)


def run_pr(files, path, raw, ctype="file", csha=None):
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "f.json").write_text(json.dumps(files))
    (d / "c.json").write_text(json.dumps({"type": ctype, "path": path, "encoding": "base64",
                                          "content": base64.b64encode(raw).decode(), "sha": csha or blob(raw)}))
    return subprocess.run(GUARD + ["pr", str(d / "f.json"), str(d / "c.json"), str(d / "out.lean")],
                          capture_output=True, text=True), d / "out.lean"


class Text(unittest.TestCase):
    def ok(self, t, **k):
        r = run_file(t, **k); self.assertEqual(r.returncode, 0, r.stdout); self.assertIn("GUARD OK", r.stdout)

    def bad(self, t, word, **k):
        r = run_file(t, **k); self.assertEqual(r.returncode, 1, r.stdout); self.assertIn(word, r.stdout)

    def test_good(self): self.ok(GOOD)
    def test_set_option_ok(self): self.ok(HDR + "set_option maxHeartbeats 400000 in\ntheorem x : True := trivial\n")
    def test_simp_attr_ok(self): self.ok(HDR + "@[simp] theorem x : True := trivial\n")
    def test_names_containing_banned_words_ok(self): self.ok(HDR + "example := List.prefix_append\nexample := Polynomial.eval\n")
    def test_statement_ok(self): self.ok("import Mathlib\n\ndef S : Prop := True\n", kind="statement")

    def test_eval(self): self.bad(GOOD + "#eval 1\n", "`#` commands")
    def test_hash_indented(self): self.bad(GOOD + "  #print axioms x\n", "`#` commands")
    def test_run_cmd(self): self.bad(GOOD + "run_cmd pure ()\n", "run_cmd")
    def test_macro(self): self.bad(GOOD + "macro x:term : term => x\n", "macro")
    def test_notation(self): self.bad(GOOD + "local notation x => x\n", "notation")
    def test_initialize(self): self.bad(GOOD + "initialize pure ()\n", "initialize")
    def test_elab(self): self.bad(GOOD + "elab x : term => x\n", "elab")
    def test_native_decide(self): self.bad(GOOD + "example : 1 = 1 := by native_decide\n", "native_decide")
    def test_in_comment(self): self.bad(GOOD + "-- we avoid native_decide here\n", "native_decide")
    def test_string(self): self.bad(GOOD + 'example := "x"\n', "double quotes")
    def test_attribute_cmd(self): self.bad(GOOD + "attribute [simp] Nat.add_comm\n", "attribute")
    def test_other_attr(self): self.bad(GOOD + "@[implemented_by x] def y := 1\n", "attribute")
    def test_csimp(self): self.bad(GOOD + "@[csimp] theorem y : True := trivial\n", "@[csimp]")
    def test_bad_option(self): self.bad(GOOD + "set_option debug.skipKernelTC true in\n", "set_option")
    def test_option_inline(self): self.bad(GOOD + "theorem y : True := by set_option maxHeartbeats 1 in trivial\n", "set_option")
    def test_lean_ns(self): self.bad(GOOD + "open Lean in\nexample := 1\n", "`Lean`")
    def test_io(self): self.bad(GOOD + "example := IO.println\n", "`IO`")
    def test_late_import(self): self.bad(GOOD + "-- import Foo\n", "`import`")
    def test_foreign_import(self): self.bad("import Mathlib\nimport Problems.NumberTheory.InfinitePrimes.Proof\nimport Problems.NumberTheory.Goldbach.Statement\n", "only `import")
    def test_missing_stmt_import(self): self.bad("import Mathlib\n", "must `import")
    def test_statement_may_not_import_problems(self): self.bad("import Mathlib\nimport Problems.X.Y.Statement\n", "only `import", kind="statement")
    def test_no_imports(self): self.bad("theorem x : True := trivial\n", "start with its imports")
    def test_nul(self): self.bad(b"import Mathlib\x00", "NUL")
    def test_not_utf8(self): self.bad(b"import Mathlib\n\xff\n", "UTF-8")
    def test_too_big(self): self.bad(GOOD + "--" + "a" * 600000 + "\n", "at most")
    def test_deriving(self): self.bad(GOOD + "inductive T | a deriving Repr\n", "deriving")
    def test_unsafe(self): self.bad(GOOD + "unsafe def y := 1\n", "unsafe")
    def test_simproc(self): self.bad(GOOD + "simproc s (x) := fun _ => pure .continue\n", "simproc")


P = "Problems/NumberTheory/Goldbach/Proof.lean"


class PR(unittest.TestCase):
    def test_good(self):
        raw = GOOD.encode()
        r, out = run_pr([{"filename": P, "status": "added", "sha": blob(raw)}], P, raw)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("SLUG=Goldbach\nKIND=proof\nGUARD OK: pr", r.stdout)
        self.assertEqual(out.read_bytes(), raw)

    def test_disproof(self):
        raw = GOOD.replace(": OpenTheorems", ": ¬ OpenTheorems").encode()
        p = P.replace("Proof", "Disproof")
        r, _ = run_pr([{"filename": p, "status": "added", "sha": blob(raw)}], p, raw)
        self.assertIn("KIND=disproof", r.stdout)

    def test_not_a_solution(self):
        r, _ = run_pr([{"filename": "README.md", "status": "modified", "sha": "x"}], "README.md", b"")
        self.assertEqual(r.returncode, 0); self.assertIn("KIND=none", r.stdout)

    def test_two_files(self):
        raw = GOOD.encode()
        r, _ = run_pr([{"filename": P, "status": "added", "sha": blob(raw)},
                       {"filename": "statements.lock", "status": "modified", "sha": "x"}], P, raw)
        self.assertEqual(r.returncode, 1); self.assertIn("exactly one file", r.stdout)

    def test_modified(self):
        raw = GOOD.encode()
        r, _ = run_pr([{"filename": P, "status": "modified", "sha": blob(raw)}], P, raw)
        self.assertIn("must be added", r.stdout)

    def test_symlink(self):
        raw = GOOD.encode()
        r, _ = run_pr([{"filename": P, "status": "added", "sha": blob(raw)}], P, raw, ctype="symlink")
        self.assertIn("plain file", r.stdout)

    def test_bytes_mismatch(self):
        raw = GOOD.encode()
        r, _ = run_pr([{"filename": P, "status": "added", "sha": blob(raw + b" ")}], P, raw)
        self.assertIn("do not match", r.stdout)

    def test_unknown_problem(self):
        p = "Problems/NumberTheory/Nope/Proof.lean"; raw = GOOD.encode()
        r, _ = run_pr([{"filename": p, "status": "added", "sha": blob(raw)}], p, raw)
        self.assertIn("no problem", r.stdout)

    def test_already_solved(self):
        p = "Problems/NumberTheory/InfinitePrimes/Disproof.lean"; raw = GOOD.encode()
        r, _ = run_pr([{"filename": p, "status": "added", "sha": blob(raw)}], p, raw)
        self.assertIn("already closed", r.stdout)

    def test_path_climb(self):
        p = "Problems/../x/Goldbach/Proof.lean"; raw = GOOD.encode()
        r, _ = run_pr([{"filename": p, "status": "added", "sha": blob(raw)}], p, raw)
        self.assertIn("KIND=none", r.stdout)  # not a solution path at all, so never built by verify


if __name__ == "__main__":
    unittest.main()
