/- The verifier. Usage (from the repository root):

  lake env lean --run Check.lean <problem module prefix> <slug> <proof|disproof>
  e.g. lake env lean --run Check.lean Problems.NumberTheory.Goldbach Goldbach proof

It never trusts how the judged file was elaborated. It reads the compiled modules and decides:

1. SHAPE. The judged module (`<prefix>.Proof` or `<prefix>.Disproof`) imports only `Mathlib`
   and `<prefix>.Statement`; the statement module imports only `Mathlib`. Every constant either
   module declares lives under `OpenTheorems.<slug>`, no constant re-declares a Mathlib name, and
   neither module declares an axiom.
2. KERNEL. Every constant of both modules is sent to the kernel again on top of Mathlib alone
   (`Kernel.Environment.replay`), so a declaration that reached the compiled file without the
   kernel's agreement is refused.
3. STATEMENT. `OpenTheorems.<slug>.Statement` is a `def` of type `Prop`, declared in the
   statement module (which the base branch holds frozen: statements.lock).
4. THEOREM. `OpenTheorems.<slug>.main` is a theorem declared in the judged module whose type is
   exactly `Statement` (proof) or `¬ Statement` (disproof).
5. AXIOMS. Walking the re-checked constants, the theorem rests only on `propext`,
   `Classical.choice` and `Quot.sound`. `sorry` is the axiom `sorryAx`; `native_decide` is the
   axiom `Lean.ofReduceBool`; both are refused here.

The last line printed is always one of
  ACCEPTED <slug> <kind>
  REJECTED (<class>): <reason>
  FAULT: <reason>
Exit 0 accepted, 1 rejected, 3 the checker could not judge. -/
import Lean
open Lean

namespace OpenTheoremsChecker

def allowedAxioms : List Name := [``propext, ``Classical.choice, ``Quot.sound]

def reject (cls msg : String) : IO UInt32 := do
  IO.println s!"REJECTED ({cls}): {" ".intercalate (msg.splitOn "\n")}"
  return 1

partial def walk (find : Name → Option ConstantInfo) (n : Name) :
    StateM (NameSet × Array Name) Unit := do
  if (← get).1.contains n then return
  modify fun (s, a) => (s.insert n, a)
  match find n with
  | none => modify fun (s, a) => (s, a.push n)   -- unknown or not re-checked: counts as forbidden
  | some ci =>
    if ci matches .axiomInfo _ then modify fun (s, a) => (s, a.push n)
    for c in ci.getUsedConstantsAsSet do walk find c

def declaredIn (env : Environment) (n mod : Name) : Bool :=
  match env.getModuleIdxFor? n with
  | some i => env.header.moduleNames[i.toNat]! == mod
  | none => false

def judge (pre slug kind : String) : IO UInt32 := do
  unless kind == "proof" || kind == "disproof" do
    IO.println "FAULT: kind must be proof or disproof"; return 3
  let pre := pre.toName
  let stmtMod := pre ++ `Statement
  let judged := pre ++ (if kind == "proof" then `Proof else `Disproof)
  let ns := `OpenTheorems ++ slug.toName
  let S := ns ++ `Statement
  let M := ns ++ `main
  -- the sysroot of the running binary, never a `lean` found on PATH
  initSearchPath ((← IO.appPath).parent.bind (·.parent) |>.getD ".")
  let lib ← importModules #[{ module := `Mathlib }] {} (trustLevel := 0) (loadExts := false)
  let full ← importModules #[{ module := judged }] {} (trustLevel := 0) (loadExts := false)
  let names := full.header.moduleNames
  -- 1. SHAPE
  let mut consts : Std.HashMap Name ConstantInfo := {}
  let mut ours : Array Name := #[]
  for i in [0:names.size] do
    let m := names[i]!
    unless m.getRoot == `Problems do continue
    unless m == stmtMod || m == judged do
      return ← reject "imports" s!"{m} is not allowed; a {kind} may import only Mathlib and {stmtMod}"
    let d := full.header.moduleData[i]!
    let allowedImports := if m == stmtMod then [`Init, `Mathlib] else [`Init, `Mathlib, stmtMod]
    for imp in d.imports do
      unless allowedImports.contains imp.module do
        return ← reject "imports" s!"{m} imports {imp.module}; allowed: {allowedImports}"
    for c in d.constants do
      if c matches .axiomInfo _ then
        return ← reject "axiom" s!"{m} declares the axiom {c.name}"
      unless ns.isPrefixOf c.name do
        return ← reject "namespace" s!"{m} declares {c.name}; everything must live under {ns}"
      if (lib.find? c.name).isSome then
        return ← reject "redeclares" s!"{m} declares {c.name}, which Mathlib already declares"
      if m == stmtMod && c.name != S && !(S.isPrefixOf c.name) then
        return ← reject "statement-shape" s!"{stmtMod} may declare only {S}, found {c.name}"
      consts := consts.insert c.name c
      ours := ours.push c.name
  unless names.contains judged do
    IO.println s!"FAULT: {judged} was not loaded"; return 3
  -- 2. KERNEL
  let kenv ← try lib.toKernelEnv.replay consts
    catch e => return ← reject "kernel" s!"the kernel refused a declaration: {e}"
  let checked (n : Name) : Option ConstantInfo :=
    match consts[n]? with
    | some c => if c.isUnsafe || c.isPartial then none else kenv.find? n
    | none => kenv.find? n
  -- 3. STATEMENT
  let some s := full.find? S | reject "statement" s!"{S} is missing"
  unless s matches .defnInfo _ do return ← reject "statement" s!"{S} must be a def"
  unless s.levelParams.isEmpty && s.type == .sort .zero do
    return ← reject "statement" s!"{S} must be a Prop with no universe parameters"
  unless declaredIn full S stmtMod do
    return ← reject "statement" s!"{S} is not declared in {stmtMod}"
  -- 4. THEOREM
  let some t := full.find? M | reject "theorem" s!"{M} is missing"
  unless t matches .thmInfo _ do return ← reject "theorem" s!"{M} must be a theorem"
  unless declaredIn full M judged do
    return ← reject "theorem" s!"{M} is not declared in {judged}"
  let want : Expr := if kind == "proof" then .const S [] else .app (.const ``Not []) (.const S [])
  unless t.levelParams.isEmpty && t.type == want do
    return ← reject "statement-mismatch" s!"{M} has type {t.type} but must be exactly {want}"
  -- 5. AXIOMS (over re-checked constants only)
  let ((), (_, bad)) := (walk checked M).run ({}, #[])
  let bad := bad.filter (!allowedAxioms.contains ·)
  unless bad.isEmpty do
    return ← reject "axioms" s!"{M} rests on {bad.toList}; only {allowedAxioms} are allowed"
  IO.println s!"ACCEPTED {slug} {kind}"
  return 0

end OpenTheoremsChecker

def main (args : List String) : IO UInt32 := do
  match args with
  | [pre, slug, kind] =>
    try OpenTheoremsChecker.judge pre slug kind
    catch e => IO.println s!"FAULT: {" ".intercalate ((toString e).splitOn "\n")}"; return 3
  | _ => IO.println "FAULT: usage: Check.lean <module prefix> <slug> <proof|disproof>"; return 3
