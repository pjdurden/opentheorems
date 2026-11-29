"""Guards that run BEFORE anything is built. Plain Python 3, no dependencies.

  python3 scripts/guard.py pr <files.json> <contents.json> <out.lean>
      files.json:    GET /repos/{repo}/pulls/{n}/files
      contents.json: GET /repos/{head repo}/contents/{path}?ref={head sha} for the one file
      On success writes the file's bytes to <out.lean> and prints, one per line:
        AREA=<Area> SLUG=<Slug> KIND=<proof|disproof>      then  GUARD OK: pr
      A PR that is not a solution prints KIND=none and GUARD OK: none.
  python3 scripts/guard.py file <path.lean> <proof|disproof|statement> [<Area> <Slug>]
      Checks the text rules below. Prints every problem, then GUARD OK: file

Every value printed for the shell matches a strict pattern. Exit 0 = holds, 1 = REFUSED, 3 = bad usage.

TEXT RULES (a solution file cannot run code while it compiles; see CONTRIBUTING.md):
  1. imports first, one per line, only `Mathlib`, `Mathlib.*`, and (solutions) the problem's
     own `Problems.<Area>.<Slug>.Statement`; the word `import` never appears after them
  2. none of the words in BANNED, anywhere, comments included; no `#word` commands
  3. no double quotes (no string literals)
  4. `set_option` only as `set_option <one of OPTIONS> <number> in` on its own line
  5. attributes only `@[simp]` / `@[local simp]`
  6. UTF-8, at most 512 KiB, no NUL
"""
import base64, hashlib, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAX_BYTES = 512 * 1024
NAME = r"[A-Z][A-Za-z0-9]{0,63}"
SOLUTION_RE = re.compile(rf"^Problems/({NAME})/({NAME})/(Proof|Disproof)\.lean$")
BANNED = ["initialize", "builtin_initialize", "macro", "macro_rules", "syntax", "notation",
          "infix", "infixl", "infixr", "prefix", "postfix", "elab", "elab_rules", "run_cmd",
          "run_tac", "run_elab", "run_meta", "by_elab", "native_decide", "implemented_by",
          "extern", "unsafe", "partial", "attribute", "deriving", "declare_syntax_cat",
          "simproc", "dsimproc", "Lean", "IO", "import"]  # `import` is checked separately: allowed only in the header
OPTIONS = ["maxRecDepth", "maxHeartbeats", "synthInstance.maxSize", "synthInstance.maxHeartbeats"]
MAX_PROBLEMS = 20


def refuse(lines):
    shown = lines[:MAX_PROBLEMS]
    for l in shown:
        print(f"REFUSED: {l}")
    if len(lines) > MAX_PROBLEMS:
        print(f"REFUSED: ... and {len(lines) - MAX_PROBLEMS} more")
    sys.exit(1)


def check_text(raw: bytes, kind: str, area=None, slug=None):
    problems = []
    if len(raw) > MAX_BYTES:
        return [f"file is {len(raw)} bytes; at most {MAX_BYTES}"]
    if b"\x00" in raw:
        return ["file contains a NUL byte"]
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return ["file is not UTF-8"]
    lines = text.split("\n")
    allowed_extra = f"Problems.{area}.{slug}.Statement" if kind != "statement" else None
    i = 0
    while i < len(lines) and lines[i].strip() == "":
        i += 1
    n_imports = 0
    while i < len(lines) and lines[i].startswith("import"):
        m = re.fullmatch(r"import ([A-Za-z0-9_.]+)", lines[i].rstrip())
        mod = m.group(1) if m else None
        if not mod or not (mod == "Mathlib" or mod.startswith("Mathlib.") or mod == allowed_extra):
            problems.append(f"line {i + 1}: only `import Mathlib`, `import Mathlib.<...>`"
                            + (f" and `import {allowed_extra}`" if allowed_extra else "") + " are allowed")
        n_imports += 1
        i += 1
    if n_imports == 0:
        problems.append("the file must start with its imports")
    if kind != "statement" and allowed_extra and f"import {allowed_extra}" not in lines[:i]:
        problems.append(f"a solution must `import {allowed_extra}`")
    for ln, line in enumerate(lines, 1):
        body = line if ln > i else ""
        for w in BANNED:
            if w == "import" and ln <= i:
                continue
            if re.search(rf"(?<![A-Za-z0-9_']){re.escape(w)}(?![A-Za-z0-9_'])", body if w == "import" else line):
                problems.append(f"line {ln}: `{w}` is not allowed (comments included; reword)")
        if re.search(r"#[A-Za-z_]{2,}", line):
            problems.append(f"line {ln}: `#` commands are not allowed")
        if '"' in line:
            problems.append(f"line {ln}: double quotes are not allowed (no string literals)")
        if "set_option" in line and not re.fullmatch(
                rf"\s*set_option ({'|'.join(map(re.escape, OPTIONS))}) [0-9]{{1,9}} in\s*", line):
            problems.append(f"line {ln}: only `set_option <{'|'.join(OPTIONS)}> <number> in` on its own line")
        for attr in re.findall(r"@\[([^\]]*)\]", line):
            if attr.strip() not in ("simp", "local simp"):
                problems.append(f"line {ln}: attribute `@[{attr}]` is not allowed; only @[simp] and @[local simp]")
        if "@[" in line and not re.search(r"@\[[^\]]*\]", line):
            problems.append(f"line {ln}: an attribute must open and close on one line")
    return problems


def cmd_pr(files_json, contents_json, out):
    files = json.loads(pathlib.Path(files_json).read_text())
    sol = [f for f in files if SOLUTION_RE.match(f.get("filename", ""))]
    if not sol:
        print("KIND=none")
        print("GUARD OK: none")
        return
    if len(files) != 1:
        refuse([f"a solution PR adds exactly one file and changes nothing else; this one touches {len(files)}"])
    f = files[0]
    if f.get("status") != "added":
        refuse([f"the file must be added, not {f.get('status')!r}"])
    area, slug, which = SOLUTION_RE.match(f["filename"]).groups()
    d = ROOT / "Problems" / area / slug
    if not (d / "Statement.lean").is_file():
        refuse([f"there is no problem Problems/{area}/{slug} on the main branch"])
    for done in ("Proof.lean", "Disproof.lean"):
        if (d / done).exists():
            refuse([f"Problems/{area}/{slug} is already closed ({done} exists)"])
    c = json.loads(pathlib.Path(contents_json).read_text())
    if c.get("type") != "file" or c.get("path") != f["filename"]:
        refuse(["the path must be a plain file, not a link or a directory"])
    if c.get("encoding") != "base64":
        refuse(["the file could not be read (too large?)"])
    raw = base64.b64decode(c["content"])
    if hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest() != f.get("sha"):
        refuse(["the file's contents do not match the pull request"])
    kind = "proof" if which == "Proof" else "disproof"
    problems = check_text(raw, kind, area, slug)
    if problems:
        refuse(problems)
    pathlib.Path(out).write_bytes(raw)
    print(f"AREA={area}\nSLUG={slug}\nKIND={kind}")
    print("GUARD OK: pr")


def main(argv):
    if len(argv) == 4 and argv[0] == "pr":
        return cmd_pr(*argv[1:])
    if len(argv) in (3, 5) and argv[0] == "file" and argv[2] in ("proof", "disproof", "statement"):
        area, slug = (argv[3], argv[4]) if len(argv) == 5 else (None, None)
        problems = check_text(pathlib.Path(argv[1]).read_bytes(), argv[2], area, slug)
        if problems:
            refuse(problems)
        print("GUARD OK: file")
        return
    print(__doc__)
    sys.exit(3)


if __name__ == "__main__":
    main(sys.argv[1:])
