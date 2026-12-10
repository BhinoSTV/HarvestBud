"""CAFSD Research Portal: a Flask blueprint over the v7 research inventory.

Data comes from data/site_data.json, which
cafsd-research-monitoring/scripts/export_site_data.py builds from the workbook.
Nothing is computed here that the workbook does not already state, except
simple counts and groupings of its rows.
"""
import json
import re
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

from flask import Blueprint, abort, jsonify, render_template, request, send_from_directory, url_for

HERE = Path(__file__).resolve().parent
DATA_FILE = HERE / "data" / "site_data.json"
WORKBOOK_DIR = HERE.parent / "cafsd-research-monitoring"

bp = Blueprint(
    "cafsd",
    __name__,
    url_prefix="/cafsd",
    template_folder="templates",
    static_folder="static",
    static_url_path="/static",
)


@lru_cache(maxsize=1)
def load():
    data = json.loads(DATA_FILE.read_text())
    data["pub_by_id"] = {p["id"]: p for p in data["publications"]}
    data["fac_by_slug"] = {f["slug"]: f for f in data["faculty"]}
    data["fac_by_name"] = {f["name"]: f for f in data["faculty"]}
    data["dept_by_slug"] = {d["slug"]: d for d in data["departments"]}
    data["dept_by_name"] = {d["name"]: d for d in data["departments"]}
    for p in data["publications"]:
        depts = {data["fac_by_name"][n]["department"] for n in p["faculty"] if n in data["fac_by_name"]}
        if p["department"]:
            depts.add(p["department"])
        p["depts"] = sorted(depts)
    citing_by_pub = defaultdict(list)
    for c in data["citing"]:
        citing_by_pub[c["cited_id"]].append(c)
    data["citing_by_pub"] = citing_by_pub
    data["report_by_slug"] = {r["slug"]: r for r in data["reports"]}
    return data


def is_indexed(value):
    return isinstance(value, str) and value.startswith(("Y", "Yes"))


def pubs_per_year(pubs, first=None):
    """[{year, scopus, other}] for dated works, contiguous from `first`."""
    counts = defaultdict(lambda: [0, 0])
    for p in pubs:
        if isinstance(p["year"], int):
            counts[p["year"]][0 if p["scopus"] == "Y" else 1] += 1
    if not counts:
        return []
    lo = first or min(counts)
    hi = max(counts)
    return [{"year": y, "scopus": counts[y][0], "other": counts[y][1]} for y in range(lo, hi + 1)]


def fill_years(rows, keys):
    """Insert zero rows for missing years so the time axis stays continuous."""
    by_year = {r["year"]: r for r in rows}
    if not by_year:
        return []
    return [by_year.get(y, {"year": y, **{k: 0 for k in keys}}) for y in range(min(by_year), max(by_year) + 1)]


def summarize(pubs):
    return {
        "works": len(pubs),
        "scopus": sum(p["scopus"] == "Y" for p in pubs),
        "q1q2": sum(p["quartile"] in ("Q1", "Q2") for p in pubs),
        "wos": sum(is_indexed(p["wos"]) for p in pubs),
        "aci": sum(p["aci"] == "Y" for p in pubs),
        "gs_cites": sum(p["gs_cites"] or 0 for p in pubs),
        "traced": sum(p["traced_cites"] or 0 for p in pubs),
    }


@bp.app_template_filter("short_name")
def short_name(name):
    """'Rosales, Raymund Julius G.' -> 'R. J. G. Rosales'."""
    if "," not in name:
        return name
    last, first = [s.strip() for s in name.split(",", 1)]
    initials = " ".join(w[0] + "." for w in first.replace(".", " ").split() if w[0].isalpha())
    return f"{initials} {last}"


@bp.app_template_filter("pct")
def pct(value):
    return "–" if value is None else f"{value * 100:.0f}%"


@bp.context_processor
def inject():
    data = load()
    return {
        "site": {
            "built": data["readme"]["title"],
            "as_of": "10 Dec 2026",
            "departments": data["departments"],
            "reports": data["reports"],
        }
    }


@bp.route("/")
def overview():
    data = load()
    pubs = data["publications"]
    types = Counter(p["article_type"] or "Unclassified" for p in pubs)
    quartiles = Counter(p["quartile"] for p in pubs if p["quartile"])
    top_cited = sorted(pubs, key=lambda p: p["gs_cites"] or 0, reverse=True)[:5]
    recent = sorted(
        (p for p in pubs if p["year"] == 2026 and p["date"] and len(str(p["date"])) > 4),
        key=lambda p: str(p["date"]), reverse=True,
    )[:6]
    return render_template(
        "cafsd/overview.html",
        college=data["college"],
        traced=data["college_traced_cites"],
        departments=data["departments"],
        dept_note=data["department_note"],
        per_year=pubs_per_year(pubs, first=2008),
        undated=sum(not isinstance(p["year"], int) for p in pubs),
        early=sum(isinstance(p["year"], int) and p["year"] < 2008 for p in pubs),
        cites_split=data["cites_split"],
        types=types.most_common(),
        quartiles=[(q, quartiles.get(q, 0)) for q in ("Q1", "Q2", "Q3", "Q4")],
        top_cited=top_cited,
        recent=recent,
    )


@bp.route("/publications")
def publications():
    data = load()
    pubs = sorted(
        data["publications"],
        key=lambda p: (p["year"] if isinstance(p["year"], int) else 0, str(p["date"] or "")),
        reverse=True,
    )
    years = sorted({p["year"] for p in pubs if isinstance(p["year"], int)}, reverse=True)
    types = sorted({p["article_type"] for p in pubs if p["article_type"]})
    return render_template(
        "cafsd/publications.html",
        pubs=pubs,
        years=years,
        types=types,
        departments=data["departments"],
        initial=request.args,
    )


@bp.route("/publications/<int:pub_id>")
def publication(pub_id):
    data = load()
    pub = data["pub_by_id"].get(pub_id) or abort(404)
    faculty = [data["fac_by_name"].get(n) for n in pub["faculty"]]
    citing = sorted(data["citing_by_pub"].get(pub_id, []), key=lambda c: c["year"] or 0, reverse=True)
    years = [{"year": int(y), "n": n} for y, n in sorted(pub["cites_by_year"].items())]
    return render_template(
        "cafsd/publication.html",
        pub=pub,
        faculty=[f for f in faculty if f],
        citing=citing,
        cite_years=years,
        dept=data["dept_by_name"].get(pub["department"]),
    )


@bp.route("/faculty")
def faculty_list():
    data = load()
    return render_template("cafsd/faculty.html", faculty=data["faculty"], departments=data["departments"])


@bp.route("/faculty/<slug>")
def faculty(slug):
    data = load()
    person = data["fac_by_slug"].get(slug) or abort(404)
    pubs = sorted(
        (data["pub_by_id"][i] for i in person["pubs"] if i in data["pub_by_id"]),
        key=lambda p: (p["year"] if isinstance(p["year"], int) else 0), reverse=True,
    )
    return render_template(
        "cafsd/person.html",
        person=person,
        pubs=pubs,
        stats=summarize(pubs),
        per_year=pubs_per_year(pubs),
        dept=data["dept_by_name"].get(person["department"]),
    )


@bp.route("/departments/<slug>")
def department(slug):
    data = load()
    dept = data["dept_by_slug"].get(slug) or abort(404)
    pubs = sorted(
        (data["pub_by_id"][i] for i in dept["pubs"] if i in data["pub_by_id"]),
        key=lambda p: (p["year"] if isinstance(p["year"], int) else 0), reverse=True,
    )
    members = sorted(
        (f for f in data["faculty"] if f["department"] == dept["name"]),
        key=lambda f: (-f["works"], f["name"]),
    )
    cy = data["cites_by_year_dept"].get(dept["name"], {})
    return render_template(
        "cafsd/department.html",
        dept=dept,
        pubs=pubs,
        members=members,
        per_year=pubs_per_year(pubs),
        cite_years=[{"year": int(y), "n": n} for y, n in cy.items()],
        dept_note=data["department_note"],
    )


@bp.route("/citations")
def citations():
    data = load()
    citing = sorted(data["citing"], key=lambda c: (c["year"] or 0, c["title"] or ""), reverse=True)
    by_dept = [
        {"name": d, "years": ys, "total": sum(ys.values())}
        for d, ys in data["cites_by_year_dept"].items() if d != "COLLEGE TOTAL"
    ]
    most_cited = sorted(data["publications"], key=lambda p: p["traced_cites"] or 0, reverse=True)[:10]
    return render_template(
        "cafsd/citations.html",
        split=data["cites_split"],
        citing_split=fill_years(data["citing_split"], ("scopus", "non_scopus")),
        citing=citing,
        by_dept=by_dept,
        year_cols=data["year_cols"],
        most_cited=most_cited,
        traced=data["college_traced_cites"],
        gs_total=data["college"]["gs_cites"],
    )


@bp.route("/reports")
def reports():
    data = load()
    quarters = defaultdict(list)
    for q in data["quarters_2026"]:
        quarters[q["Quarter"]].append(q)
    order = ["Q1", "Q2", "Q3", "Q4", "Undated"]
    return render_template(
        "cafsd/reports.html",
        quarters=[(k, quarters.get(k, [])) for k in order],
        note=data["quarters_note"],
        reports=data["reports"],
        changelog=data["changelog"],
        excluded=data["excluded"],
    )


@bp.route("/reports/<slug>")
def report(slug):
    data = load()
    rep = data["report_by_slug"].get(slug) or abort(404)
    return render_template("cafsd/report.html", rep=rep, blocks=summary_blocks(rep["summary"][2:]))


def sentence_case(text):
    """'CITATIONS RECEIVED IN Q3 2026' -> 'Citations received in Q3 2026'."""
    out = text[:1].upper() + text[1:].lower()
    out = re.sub(r"\bq([1-4])\b", r"Q\1", out)
    return re.sub(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\b", lambda m: m.group(1).title(), out)


def summary_blocks(rows):
    """Split the report's summary sheet into blocks: heading, label/value rows, a table, notes."""
    blocks, cur = [], None
    for row in rows:
        cells = [c for c in row if c is not None]
        if not cells:
            cur = None
        elif cur is None:
            cur = {"heading": sentence_case(cells[0]), "kv": [], "table": None, "notes": []}
            blocks.append(cur)
        elif row[0] in ("Department", "Faculty") and len(cells) >= 3:
            cur["table"] = {"head": cells, "rows": [], "text_cols": sum(isinstance(c, str) for c in cells[:2]) if row[0] == "Faculty" else 1}
        elif cur["table"] is not None:
            cur["table"]["rows"].append(cells)
        elif len(cells) >= 2:
            label = str(row[0])
            cur["kv"].append((label.strip(), cells[1], label.startswith(" ")))
        else:
            cur["notes"].append(cells[0])
    return blocks


@bp.route("/about")
def about():
    return render_template("cafsd/about.html", readme=load()["readme"])


@bp.route("/download/<path:name>")
def download(name):
    data = load()
    allowed = {data["inventory_file"]} | {r["file"] for r in data["reports"]}
    if name not in allowed:
        abort(404)
    return send_from_directory(WORKBOOK_DIR, name, as_attachment=True)


@bp.route("/api/publications.json")
def api_publications():
    return jsonify(load()["publications"])


@bp.route("/api/faculty.json")
def api_faculty():
    return jsonify(load()["faculty"])
