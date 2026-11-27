/- Trusted gate. usage: lake env lean --run Check.lean <Module.Prefix> <Namespace>
   e.g. Problems.NumberTheory.Goldbach OpenTheorems.Goldbach
Imports the compiled Statement/Proof modules without running their code and inspects
kernel terms, so nothing a contributor writes can change the verdict. -/
import Lean
open Lean

def allowed : List Name := [``propext, ``Classical.choice, ``Quot.sound]

partial def axiomsOf (env : Environment) (n : Name) : StateM (NameSet × NameSet) Unit := do
  if (← get).1.contains n then return
  modify fun (s, a) => (s.insert n, a)
  match env.find? n with
  | none => modify fun (s, a) => (s, a.insert n)
  | some ci =>
    if ci matches .axiomInfo _ then modify fun (s, a) => (s, a.insert n)
    if ci.isUnsafe || ci.isPartial then modify fun (s, a) => (s, a.insert n)
    let deps := ci.type.getUsedConstants ++ (ci.value? (allowOpaque := true)).elim #[] (·.getUsedConstants)
    for d in deps do axiomsOf env d
    match ci with
    | .inductInfo v => for d in v.ctors do axiomsOf env d
    | .recInfo v => for r in v.rules do for d in r.rhs.getUsedConstants do axiomsOf env d
    | _ => pure ()

def fail (s : String) : IO α := throw (IO.userError s)

def get (env : Environment) (n : Name) : IO ConstantInfo :=
  match env.find? n with | some c => pure c | none => fail s!"missing {n}"

def checkAxioms (env : Environment) (n : Name) : IO Unit := do
  let ((), (_, ax)) := (axiomsOf env n).run ({}, {})
  for a in ax.toList do
    unless allowed.contains a do fail s!"{n} depends on forbidden axiom or unsafe constant {a}"

def declaredIn (env : Environment) (n mod : Name) : IO Unit :=
  match env.getModuleIdxFor? n with
  | some i => unless env.header.moduleNames[i]! == mod do fail s!"{n} is not declared in {mod}"
  | none => fail s!"{n} has no module"

def main (args : List String) : IO Unit := do
  let [pre, ns] := args | fail "usage: Check.lean <Module.Prefix> <Namespace>"
  let pre := pre.toName
  let ns := ns.toName
  let stmtMod := pre ++ `Statement
  let proofMod := pre ++ `Proof
  initSearchPath (← findSysroot)
  let env ← importModules #[{ module := proofMod }] {} (loadExts := false)
  for (m, i) in env.header.moduleNames.zipIdx do
    if m == stmtMod || m == proofMod then
      for c in env.header.moduleData[i]!.constNames do
        if let some (.axiomInfo _) := env.find? c then fail s!"{m} declares axiom {c}"
  let S := ns ++ `Statement
  let s ← get env S
  unless s matches .defnInfo _ do fail s!"{S} must be a def"
  unless s.levelParams.isEmpty do fail s!"{S} must have no universe parameters"
  unless s.type == .sort .zero do fail s!"{S} must have type Prop"
  declaredIn env S stmtMod
  checkAxioms env S
  let M := ns ++ `main
  let m ← get env M
  unless m matches .thmInfo _ do fail s!"{M} must be a theorem"
  unless m.levelParams.isEmpty do fail s!"{M} must have no universe parameters"
  unless m.type == .const S [] do fail s!"{M} has type\n  {m.type}\nbut must be exactly\n  {S}"
  declaredIn env M proofMod
  checkAxioms env M
  IO.println s!"GATE OK {ns}"
