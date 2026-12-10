"""Build a static, single-page snapshot of the CAFSD portal in cafsd_site/snapshot/.

Every Flask page is rendered once; index.html holds the header and footer and
switches pages by location.hash (#publications, #pub-42, #dept-forestry, ...),
loading page bodies from pages.json. Downloads and printing are left out,
because the hosted viewer blocks them.

    python cafsd_site/freeze.py
"""
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import app  # noqa: E402
from cafsd_site import load  # noqa: E402

OUT = ROOT / "cafsd_site" / "snapshot"


def route_for(path):
    """Flask path -> hash name, or None if not a page."""
    p = path.rstrip("/") or "/"
    fixed = {"/cafsd": "overview", "/cafsd/publications": "publications", "/cafsd/faculty": "faculty",
             "/cafsd/citations": "citations", "/cafsd/reports": "reports", "/cafsd/about": "methodology"}
    if p in fixed:
        return fixed[p]
    for prefix, name in (("/cafsd/publications/", "pub-"), ("/cafsd/faculty/", "person-"),
                         ("/cafsd/departments/", "dept-"), ("/cafsd/reports/", "report-")):
        if p.startswith(prefix):
            return name + p[len(prefix):]
    return None


def rewrite(html):
    def link(m):
        href = m.group(1)
        if href.startswith("#") and len(href) > 1:
            return f'href="{href}" data-jump="{href[1:]}"'
        if not href.startswith("/"):
            return m.group(0)
        parts = urlsplit(href)
        name = route_for(parts.path)
        if name:
            extra = ""
            if parts.query:
                q = {k: v[0] for k, v in parse_qs(parts.query).items()}
                extra = f" data-filter='{json.dumps(q)}'"
            return f'href="#{name}"{extra}'
        if parts.path == "/":
            return 'href="#overview"'
        return 'href="#overview" data-removed'
    html = re.sub(r'href="([^"]*)"', link, html)
    # Drop downloads, JSON links and print buttons: the viewer blocks them.
    html = re.sub(r'<a [^>]*data-removed[^>]*>.*?</a>( · )?', "", html, flags=re.S)
    html = re.sub(r'<button class="button ghost" onclick="window.print\(\)">Print</button>', "", html)
    html = re.sub(r' · <a href="#" id="pub-csv">Download these as CSV</a>', "", html)
    return html


def main():
    data = load()
    client = app.test_client()
    urls = ["/cafsd/", "/cafsd/publications", "/cafsd/faculty", "/cafsd/citations", "/cafsd/reports", "/cafsd/about"]
    urls += [f"/cafsd/publications/{p['id']}" for p in data["publications"]]
    urls += [f"/cafsd/faculty/{f['slug']}" for f in data["faculty"]]
    urls += [f"/cafsd/departments/{d['slug']}" for d in data["departments"]]
    urls += [f"/cafsd/reports/{r['slug']}" for r in data["reports"]]

    pages, shell = {}, None
    nav_of = {}
    for url in urls:
        resp = client.get(url)
        assert resp.status_code == 200, url
        html = resp.get_data(as_text=True)
        title = re.search(r"<title>(.*?)</title>", html, re.S).group(1).strip().replace(" · CAFSD · MMSU", "")
        main_html = re.search(r'<main id="main" class="wrap">(.*?)</main>', html, re.S).group(1)
        name = route_for(url)
        pages[name] = {"title": title, "html": rewrite(main_html).strip()}
        # Which nav item is current, as Flask marked it.
        cur = re.search(r'<a href="([^"]+)" aria-current="page">', html)
        nav_of[name] = route_for(cur.group(1)) if cur else ("dept" if name.startswith("dept-") else None)
        if url == "/cafsd/":
            shell = html
    for name, cur in nav_of.items():
        pages[name]["nav"] = cur

    shell = re.sub(r'(<main id="main" class="wrap">).*?(</main>)',
                   r'\1<p class="loading" id="loading">Loading the portal…</p>\2', shell, flags=re.S)
    shell = re.sub(r'<link rel="stylesheet" href="/cafsd/static/[^"]+">', '<link rel="stylesheet" href="cafsd.css">', shell)
    shell = re.sub(r'<script src="[^"]+" defer></script>',
                   '<script>window.CAFSD_STATIC = true;</script>\n  <script src="cafsd.js"></script>\n  <script src="router.js"></script>', shell)
    shell = re.sub(r'<p><a href="/cafsd/download/.*?</p>', "", shell, flags=re.S)
    # The hosted copy carries no official logos or favicon; the Flask site does.
    shell = re.sub(r'\s*<span class="brand-logos">.*?</span>', "", shell, flags=re.S)
    shell = re.sub(r'\s*<link rel="icon"[^>]*>', "", shell)
    shell = rewrite(shell)
    shell = shell.replace(' aria-current="page"', "")
    shell = shell.replace(
        "<title>Overview · CAFSD · MMSU</title>",
        "<title>CAFSD Research Portal</title>\n  <meta name=\"claude:search\" content=\"Read-only snapshot of a research "
        "publication and citation portal for an agricultural college: totals, charts of publications and citations per "
        "year, a filterable publication list, faculty and department pages, and a quarterly accomplishment report. "
        "Also called a research inventory, bibliometric dashboard or publication tracker.\">")
    shell = shell.replace(
        '<main id="main" class="wrap">',
        '<div class="snapshot-banner"><div class="wrap">Unofficial snapshot of the portal, data as of 10 Dec 2026. '
        'Read-only: downloads are not available in this copy.</div></div>\n  <main id="main" class="wrap">')

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    (OUT / "index.html").write_text(shell)
    (OUT / "pages.json").write_text(json.dumps(pages, ensure_ascii=False, separators=(",", ":")))
    static = ROOT / "cafsd_site" / "static"
    shutil.copy(static / "cafsd.js", OUT / "cafsd.js")
    css = (static / "cafsd.css").read_text()
    css += ("\n/* snapshot */\n.snapshot-banner { background: var(--warn-bg); color: var(--warn-ink); font-size: .85rem; padding: 8px 0; }\n"
            ".loading { color: var(--text-secondary); padding: 40px 0; }\n")
    (OUT / "cafsd.css").write_text(css)
    shutil.copy(ROOT / "cafsd_site" / "router.js", OUT / "router.js")
    size = sum(f.stat().st_size for f in OUT.iterdir())
    print(f"{len(pages)} pages -> {OUT.relative_to(ROOT)} ({size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
