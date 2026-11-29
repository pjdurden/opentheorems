"""Usage: python3 scripts/check.py [--update-lock | --lock-only]

1. Every Statement.lean passes the statement text rules (scripts/guard.py) and matches
   statements.lock: a frozen statement cannot be changed. New statements are added to the lock
   in the same PR (`--update-lock`); CODEOWNERS routes that file to maintainers.
2. Every closed problem (Proof.lean or Disproof.lean) passes the checker (Check.lean).
   On main this re-checks everything already merged; for an outside PR the verdict that counts
   is .github/workflows/verify.yml.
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
        stmt = p["dir"] / "Statement.lean"
        rel = str(stmt.relative_to(ROOT))
        if rel not in lock:
            print(f"FAIL {rel}: not in statements.lock (run scripts/check.py --update-lock)"); bad += 1
        elif lock[rel] != sha(stmt):
            print(f"FAIL {rel}: frozen statement was modified"); bad += 1
        g = subprocess.run([sys.executable, str(ROOT / "scripts" / "guard.py"), "file", str(stmt), "statement"],
                           capture_output=True, text=True)
        if g.returncode != 0:
            print(f"FAIL {rel}:\n{g.stdout}"); bad += 1
        if (p["dir"] / "Proof.lean").exists() and (p["dir"] / "Disproof.lean").exists():
            print(f"FAIL {p['slug']}: has both Proof.lean and Disproof.lean"); bad += 1
    if "--lock-only" in sys.argv:
        return 1 if bad else 0
    for p in probs:
        if not p["kind"]:
            print(f"open      {p['slug']}"); continue
        r = subprocess.run(["lake", "env", "lean", "--run", "Check.lean", p["module"], p["slug"], p["kind"]],
                           cwd=ROOT, capture_output=True, text=True)
        last = (r.stdout.strip().splitlines() or [r.stderr.strip()])[-1]
        if r.returncode == 0:
            print(f"OK        {p['slug']} ({p['kind']})")
        else:
            print(f"FAIL      {p['slug']}: {last}"); bad += 1
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())
