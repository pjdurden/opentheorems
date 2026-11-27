"""Shared helpers: discover problems and their status from the file tree."""
import hashlib, json, pathlib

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
        slug = d.name
        meta = load_meta((d / "meta.toml").read_text()) if (d / "meta.toml").exists() else {}
        yield {
            "slug": slug,
            "dir": d,
            "module": ".".join(d.relative_to(ROOT).parts),
            "namespace": f"OpenTheorems.{slug}",
            "solved": (d / "Proof.lean").exists(),
            "meta": meta,
        }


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
