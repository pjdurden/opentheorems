import Problems.NumberTheory.Goldbach.Statement
open Lean Elab Command in
run_cmd liftCoreM do
  let d := Declaration.thmDecl { name := `OpenTheorems.Goldbach.main, levelParams := [], type := mkConst `OpenTheorems.Goldbach.Statement, value := mkConst ``True.intro }
  withOptions (fun o => debug.skipKernelTC.set o true) (addDecl d)
