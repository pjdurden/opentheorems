"""Generate the static site into _site/ from the problem tree."""
import html, shutil
from problems import ROOT, problems, solver

REPO = "https://github.com/pjdurden/opentheorems"
OUT = ROOT / "_site"
CSS = """body{font:16px/1.5 system-ui,sans-serif;max-width:52rem;margin:2rem auto;padding:0 1rem;color:#222}
a{color:#1a5fb4}table{border-collapse:collapse;width:100%}td,th{padding:.4rem .6rem;border-bottom:1px solid #ddd;text-align:left}
.solved,.disproved{color:#1b7a2e;font-weight:600}.open{color:#a15c00;font-weight:600}pre{background:#f5f5f5;padding:1rem;overflow:auto}"""

def page(title, body):
    return f"<!doctype html><meta charset=utf-8><title>{html.escape(title)}</title><style>{CSS}</style>{body}"

def main():
    if OUT.exists(): shutil.rmtree(OUT)
    (OUT / "p").mkdir(parents=True)
    rows, probs = [], list(problems())
    for p in probs:
        m, status = p["meta"], p["status"]
        title = m.get("title", p["slug"])
        src = f"{REPO}/tree/main/{p['dir'].relative_to(ROOT)}"
        body = [f"<p><a href=../index.html>all problems</a></p><h1>{html.escape(title)}</h1>",
                f"<p class={status}>{status}</p><p>{html.escape(m.get('informal', ''))}</p>",
                f"<p>Area: {html.escape(m.get('area', ''))}. Source: {html.escape(m.get('source', ''))}</p>",
                f"<h2>Lean statement</h2><pre>{html.escape((p['dir'] / 'Statement.lean').read_text())}</pre>"]
        if p["kind"]:
            f = "Proof.lean" if p["kind"] == "proof" else "Disproof.lean"
            title2 = "Proof" if p["kind"] == "proof" else "Disproof (the statement is false)"
            body += [f"<h2>{title2}</h2><p>Checked by the Lean kernel. Credit: {html.escape(solver(p))}</p>",
                     f"<pre>{html.escape((p['dir'] / f).read_text())}</pre>"]
        else:
            iss = m.get("issue")
            body.append(f"<p>Want to solve it? Comment <code>/claim</code> on "
                        f"{'<a href=' + REPO + '/issues/' + str(iss) + '>the issue</a>' if iss else 'its issue'}, then open a PR adding <code>Proof.lean</code> (or <code>Disproof.lean</code> if it is false).</p>")
        body.append(f"<p><a href={src}>source</a></p>")
        (OUT / "p" / f"{p['slug']}.html").write_text(page(title, "".join(body)))
        rows.append(f"<tr><td><a href=p/{p['slug']}.html>{html.escape(title)}</a></td><td>{html.escape(m.get('area', ''))}</td><td class={status}>{status}</td></tr>")
    closed = sum(bool(p["kind"]) for p in probs)
    idx = (f"<h1>opentheorems</h1><p>Maths problems stated in Lean. {closed} closed, {len(probs) - closed} open. "
           f"Every solution is checked by the Lean kernel in CI.</p>"
           f"<p><a href={REPO}/issues/new/choose>Submit a problem</a> · <a href={REPO}/blob/main/CONTRIBUTING.md>How to contribute</a></p>"
           f"<table><tr><th>Problem</th><th>Area</th><th>Status</th></tr>{''.join(rows)}</table>")
    (OUT / "index.html").write_text(page("opentheorems", idx))
    print(f"site: {len(probs)} problems -> {OUT}")

if __name__ == "__main__":
    main()
