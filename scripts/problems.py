"""Shared helpers: discover problems and their status from the file tree."""
import hashlib, json, pathlib, subprocess

try:
    import tomllib
    load_meta = tomllib.loads
except ModuleNotFoundError:  # Python < 3.11: meta.toml only uses `key = "string"` / `key = int`
    def load_meta(text):
        out = {}
        for line in text.splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                out[k.strip()] = json.loads(v.strip())
        return out

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROBLEMS = ROOT / "Problems"
LOCK = ROOT / "statements.lock"


def problems():
    for stmt in sorted(PROBLEMS.glob("*/*/Statement.lean")):
        d = stmt.parent
        meta = load_meta((d / "meta.toml").read_text()) if (d / "meta.toml").exists() else {}
        kind = "proof" if (d / "Proof.lean").exists() else "disproof" if (d / "Disproof.lean").exists() else None
        yield {
            "slug": d.name,
            "area": d.parent.name,
            "dir": d,
            "module": ".".join(d.relative_to(ROOT).parts),
            "kind": kind,                       # None = open
            "status": {"proof": "solved", "disproof": "disproved", None: "open"}[kind],
            "meta": meta,
        }


def solver(p):
    """Who closed the problem: meta.toml's solved_by, else the git author who added the file."""
    if p["meta"].get("solved_by"):
        return p["meta"]["solved_by"]
    f = p["dir"] / ("Proof.lean" if p["kind"] == "proof" else "Disproof.lean")
    r = subprocess.run(["git", "log", "--diff-filter=A", "--format=%an", "--", str(f)],
                       cwd=ROOT, capture_output=True, text=True)
    names = r.stdout.split("\n")
    return names[-2] if len(names) > 1 else "unknown"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_lock():
    lock = {}
    if LOCK.exists():
        for line in LOCK.read_text().splitlines():
            if line.strip() and not line.startswith("#"):
                h, p = line.split(maxsplit=1)
                lock[p] = h
    return lock
