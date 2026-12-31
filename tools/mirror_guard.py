#!/usr/bin/env python3
"""Mirror Guard v2 — lexicon sweep + generated index for A Mirror of My Becoming.
  python3 tools/mirror_guard.py sweep   # scan site + extra roots, report findings
  python3 tools/mirror_guard.py index   # rebuild index-of-terms.html in the site
v2: true first-use ™ policy (mid-phrase ™ aware), ignore_globs honored,
alt_doi/concept_doi recognized in the ledger, ledger-not-linked is info not a
finding, .venv skipped. Pure stdlib. Dictionary: tools/lexicon.json +
tools/doi_ledger.json. Whole versions only."""
import json, os, re, sys, datetime, fnmatch
import html as H

VERSION = "2"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEX_PATH = os.path.join(ROOT, "tools", "lexicon.json")
LEX = json.load(open(LEX_PATH, encoding="utf-8"))
LEDGER_PATH = os.path.join(ROOT, "tools", LEX.get("ledger", "doi_ledger.json"))
TEXT_EXT = (".html", ".md", ".txt")
SKIP = {".git", "node_modules", "tools", ".github", "vendor", ".venv", "site-packages"}
GLOBS = [g.replace(os.sep, "/") for g in LEX.get("ignore_globs", [])]
F = []

def resolve_site():
    c = (LEX.get("site_root") or "").strip()
    if c and os.path.isdir(os.path.expanduser(c)):
        return os.path.expanduser(c)
    for cand in ("~/Repos/qaevelyn.github.io", "~/Repos/Mirror-Project"):
        p = os.path.expanduser(cand)
        if os.path.isfile(os.path.join(p, "lookbook.html")):
            LEX["site_root"] = cand
            json.dump(LEX, open(LEX_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            return p
    sys.exit("Mirror Guard: site root not found — set site_root in tools/lexicon.json")

def text_files(root):
    out = []
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP]
        for fn in fns:
            if fn.endswith(TEXT_EXT):
                out.append(os.path.join(dp, fn))
    return sorted(out)

def strip_tags(t):
    t = re.sub(r"<(script|style)\b.*?</\1>", " ", t, flags=re.S | re.I)
    return re.sub(r"<[^>]+>", " ", t)

def rel_of(path, site):
    r = os.path.relpath(path, site) if path.startswith(site) else os.path.relpath(path, ROOT)
    return r.replace(os.sep, "/")

def ignored(rel):
    return any(fnmatch.fnmatch(rel, g) for g in GLOBS)

def scan(site):
    files = text_files(site)
    for extra in LEX.get("extra_roots", []):
        p = os.path.expanduser(extra)
        if os.path.isdir(p):
            files += text_files(p)
    out = []
    for path in files:
        rel = rel_of(path, site)
        if not ignored(rel):
            out.append((path, rel))
    return out

def find(code, rel, text, pat, msg):
    for m in re.finditer(pat, text):
        ln = text.count("\n", 0, m.start()) + 1
        s = re.sub(r"\s+", " ", text[max(0, m.start()-30):m.end()+30]).strip()
        F.append((code, rel, ln, msg + " — '" + s + "'"))

def tm_check(rel, txt, pol):
    out = []
    for mk in LEX["marks"]:
        term = mk["term"]
        pat = re.compile(re.escape(term).replace("™", "™?"))
        ms = list(pat.finditer(txt))
        if not ms:
            continue
        marked = [m for m in ms if m.group(0) == term]
        bare = [m for m in ms if m.group(0) != term]
        if not bare:
            continue
        if pol == "every":
            flagged, why = bare, "mark must carry ™ (every use)"
        else:
            first_marked = marked[0] if marked else None
            if first_marked:
                flagged = [m for m in bare if m.start() < first_marked.start()]
                why = "mark must carry ™ at first use in file"
            else:
                flagged, why = [bare[0]], "used without ™ (never marked in file)"
        for m in flagged:
            ln = txt.count("\n", 0, m.start()) + 1
            s = re.sub(r"\s+", " ", txt[max(0, m.start()-30):m.end()+30]).strip()
            out.append(("tm", rel, ln, "'" + term + "' " + why + " — '" + s + "'"))
    return out

def sweep():
    site = resolve_site()
    scanned = scan(site)
    pol = LEX.get("tm_policy", "first")
    canon = LEX["copyright"]["canonical"]
    for path, rel in scanned:
        raw = open(path, encoding="utf-8", errors="replace").read()
        txt = strip_tags(raw)
        F.extend(tm_check(rel, txt, pol))
        for m in re.finditer(r"©\s*\d{4}[^\n<]{0,80}", txt):
            got = re.sub(r"\s+", " ", m.group(0)).strip()
            if not got.startswith(canon):
                ln = txt.count("\n", 0, m.start()) + 1
                F.append(("©", rel, ln, "copyright line '" + got + "' — canonical: '" + canon + "'"))
        for req in LEX["copyright"].get("required_in", []):
            if rel == req and canon not in re.sub(r"\s+", " ", txt):
                F.append(("©", rel, 0, "required copyright line missing"))
        for b in LEX["banned"]:
            find("banned", rel, txt, b["pattern"], b["reason"])
        for m in re.finditer(r"<a\b[^>]*>", raw):
            tag = m.group(0)
            if ('target="_blank"' in tag or "target='_blank'" in tag) and "noopener" not in tag:
                F.append(("link", rel, raw.count("\n", 0, m.start()) + 1, "target=_blank without rel=noopener"))
        for m in re.finditer(r"<img\b[^>]*>", raw):
            if "alt=" not in m.group(0):
                F.append(("link", rel, raw.count("\n", 0, m.start()) + 1, "img without alt text"))
    try:
        ledger = json.load(open(LEDGER_PATH, encoding="utf-8"))
    except FileNotFoundError:
        ledger = {}
    site_text = "\n".join(open(p, encoding="utf-8", errors="replace").read() for p, _ in scanned if p.startswith(site))
    used = set(re.findall(r"10\.5281/zenodo\.\d+", site_text))
    ledgered = set()
    for v in ledger.values():
        for k in ("doi", "alt_doi", "concept_doi"):
            if v.get(k):
                ledgered.add(v[k])
    for d in sorted(used - ledgered):
        F.append(("doi", "(site)", 0, d + " linked on site but not in ledger — add to tools/doi_ledger.json"))
    info = sorted(ledgered - used)
    print("MIRROR GUARD v" + VERSION + " — SWEEP")
    print("site: " + site + "  ·  papers: " + (", ".join(os.path.expanduser(e) for e in LEX.get("extra_roots", [])) or "—"))
    print("lexicon: %d marks · 1 copyright line · %d banned patterns · %d DOI ledgered · %d ignore globs" % (len(LEX["marks"]), len(LEX["banned"]), len(ledger), len(GLOBS)))
    if F:
        by = {}
        for c, r, l, m in F:
            by.setdefault(c, []).append((r, l, m))
        for c in sorted(by):
            print("\n[" + c + "] " + str(len(by[c])))
            for r, l, m in by[c]:
                print("  " + r + ":" + str(l) + "  " + m)
        print("\nFINDINGS: " + str(len(F)))
    else:
        print("\nFINDINGS: 0 — sweep clean.")
    if info:
        print("\n[doi-info] " + str(len(info)) + " ledgered, not linked on site (ok while draft)")
        for d in info:
            print("  " + d)
    if F:
        sys.exit(1)

CSS = """
:root { color-scheme: light dark; }
body { font-family: Georgia, 'Times New Roman', serif; margin: 0; background: #faf7f0; color: #2a2417; }
main { max-width: 860px; margin: 0 auto; padding: 3rem 1.25rem 4rem; }
h1 { font-size: 1.9rem; margin: 0 0 .25rem; }
.sub { color: #6b5d3f; font-style: italic; margin-top: 0; }
h2 { font-size: 1.15rem; margin-top: 2.4rem; border-bottom: 1px solid #d8c9a3; padding-bottom: .35rem; }
table { width: 100%; border-collapse: collapse; font-size: .92rem; }
td, th { text-align: left; vertical-align: top; padding: .5rem .6rem; border-bottom: 1px solid #e7dcc0; }
th { color: #8b6f3d; font-variant: small-caps; letter-spacing: .04em; }
.mark { font-weight: bold; }
.where { color: #6b5d3f; font-size: .85rem; }
a { color: #0a6ebd; }
footer { margin-top: 3rem; font-size: .85rem; color: #6b5d3f; border-top: 1px solid #d8c9a3; padding-top: 1rem; }
code { font-family: Menlo, monospace; font-size: .8rem; }
@media (prefers-color-scheme: dark) {
  body { background: #16130c; color: #e8e0cc; }
  h2, footer { border-color: #3d3418; }
  td, th { border-color: #2c2612; }
  th, .sub, footer, .where { color: #b39a5e; }
  a { color: #6cb6ff; }
}
"""

def index():
    site = resolve_site()
    scanned = scan(site)
    rows = ""
    for mk in LEX["marks"]:
        term = mk["term"]
        pat = re.compile(re.escape(term).replace("™", "™?"))
        where = []
        for path, rel in scanned:
            t = strip_tags(open(path, encoding="utf-8", errors="replace").read())
            n = len(pat.findall(t))
            if n:
                where.append(rel + " ×" + str(n))
        rows += ("<tr><td class='mark'>" + H.escape(term) + "</td><td>" + H.escape(mk.get("note", ""))
                 + "</td><td class='where'>" + H.escape(" · ".join(sorted(where)) or "not yet used on site") + "</td></tr>\n")
    ledger = json.load(open(LEDGER_PATH, encoding="utf-8")) if os.path.exists(LEDGER_PATH) else {}
    lrows = ""
    for name, v in ledger.items():
        d = v.get("doi", "")
        ver = v.get("label_version", v.get("version", ""))
        if v.get("tag"):
            ver = (ver + " · " + v["tag"]).strip(" ·")
        doi_cell = "<a href='https://doi.org/" + H.escape(d) + "'>" + H.escape(d) + "</a>"
        if v.get("alt_doi"):
            doi_cell += "<br>alt: <a href='https://doi.org/" + H.escape(v["alt_doi"]) + "'>" + H.escape(v["alt_doi"]) + "</a>"
        lrows += ("<tr><td>" + H.escape(name) + "</td><td>" + doi_cell + "</td><td>" + H.escape(ver)
                  + "</td><td>" + H.escape(v.get("license", "")) + "</td><td><a href='" + H.escape(v.get("repo", "")) + "'>github</a></td></tr>\n")
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    canon = LEX["copyright"]["canonical"]
    page = ("<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            "<title>Index of Marks &amp; Records — A Mirror of My Becoming™</title>\n<style>"
            + CSS + "</style>\n</head>\n<body>\n<main>\n"
            "<h1>Index of Marks &amp; Records</h1>\n"
            "<p class=\"sub\">A Mirror of My Becoming™ — the portfolio dictionary, generated and kept current by Mirror Guard v" + VERSION + ".</p>\n"
            "<h2>Trademarks &amp; Slogans</h2>\n"
            "<table><tr><th>Mark</th><th>What it is</th><th>Appears in</th></tr>\n" + rows + "</table>\n"
            "<h2>Copyright</h2>\n<p>" + H.escape(canon) + " — asserted on the method, the slogans, and every artifact built on them. "
            "The canonical line is defined once in <code>tools/lexicon.json</code>; every use on the site is checked against it by sweep.</p>\n"
            "<h2>DOI Registry</h2>\n"
            "<table><tr><th>Ship / Paper</th><th>DOI</th><th>Version</th><th>License</th><th>Code</th></tr>\n" + lrows + "</table>\n"
            "<footer>Generated " + now + " by Mirror Guard v" + VERSION + " — regenerate with <code>python3 tools/mirror_guard.py index</code>. "
            "© 2026 Evelyn Caro — every mark on this page is asserted, not decorated.</footer>\n"
            "</main>\n</body>\n</html>\n")
    out = os.path.join(site, "index-of-terms.html")
    open(out, "w", encoding="utf-8").write(page)
    print("built: " + out)

if __name__ == "__main__":
    (index if (sys.argv[1:] and sys.argv[1] == "index") else sweep)()
