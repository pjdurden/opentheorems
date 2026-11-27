"""CI entry point. Usage: python3 scripts/check.py [--update-lock]

1. Every Statement.lean must match statements.lock (frozen statements cannot be weakened).
   New statements must be added to the lock in the same PR (`--update-lock`), and CODEOWNERS
   routes that file to maintainers.
2. Every problem with a Proof.lean must pass the kernel gate (Check.lean).
"""
import subprocess, sys
from problems import ROOT, LOCK, problems, sha, read_lock

def main():
    probs = list(problems())
    if "--update-lock" in sys.argv:
        lines = ["# sha256  path   (frozen statements; changing one needs maintainer review)"]
        lines += [f"{sha(p['dir'] / 'Statement.lean')}  {(p['dir'] / 'Statement.lean').relative_to(ROOT)}" for p in probs]
        LOCK.write_text("\n".join(lines) + "\n")
        print(f"lock updated: {len(probs)} statements")
        return 0
    lock, bad = read_lock(), 0
    for p in probs:
        rel = str((p["dir"] / "Statement.lean").relative_to(ROOT))
        if rel not in lock:
            print(f"FAIL {rel}: not in statements.lock (run scripts/check.py --update-lock)"); bad += 1
        elif lock[rel] != sha(p["dir"] / "Statement.lean"):
            print(f"FAIL {rel}: frozen statement was modified"); bad += 1
    for p in probs:
        if not p["solved"]:
            print(f"open  {p['slug']}"); continue
        r = subprocess.run(["lake", "env", "lean", "--run", "Check.lean", p["module"], p["namespace"]],
                           cwd=ROOT, capture_output=True, text=True)
        if r.returncode == 0:
            print(f"OK    {p['slug']}")
        else:
            print(f"FAIL  {p['slug']}:\n{r.stdout}{r.stderr}"); bad += 1
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())
