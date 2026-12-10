"""Export the v7 research inventory (and the quarterly report) to the JSON the
CAFSD website reads.

Usage (from the repository root):
    python cafsd-research-monitoring/scripts/export_site_data.py

Reads cached formula values, so open the workbook in LibreOffice/Excel and save
it once after write_v7.py if any totals look empty.
"""
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "cafsd-research-monitoring"
INVENTORY = SRC / "CAFSD_College_Research_Consolidated_v7.xlsx"
QUARTERLY = sorted(SRC.glob("CAFSD_Q*_Accomplishments.xlsx"))
OUT = ROOT / "cafsd_site" / "data" / "site_data.json"


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")


def clean(v):
    if isinstance(v, (datetime, date)):
        return v.isoformat()[:10]
    if isinstance(v, str):
        v = v.strip()
        return v or None
    if isinstance(v, float) and v.is_integer():
        return int(v)
    return v


def records(ws, key_col=0, header_row=1, stop_blank=True):
    """Rows under the header until the first row whose key column is blank."""
    rows = ws.iter_rows(min_row=header_row, values_only=True)
    header = [clean(h) for h in next(rows)]
    out = []
    for r in rows:
        if r[key_col] is None or (isinstance(r[key_col], str) and not r[key_col].strip()):
            if stop_blank:
                break
            continue
        out.append({h: clean(v) for h, v in zip(header, r) if h})
    return out


def footnotes(ws):
    """Long single-cell text rows below a table (method notes)."""
    notes = []
    for r in ws.iter_rows(values_only=True):
        cells = [c for c in r if c is not None]
        if len(cells) == 1 and isinstance(cells[0], str) and len(cells[0]) > 80:
            notes.append(cells[0].strip())
    return notes


def split_names(s):
    return [n.strip() for n in (s or "").split(";") if n.strip()]


def main():
    wb = openpyxl.load_workbook(INVENTORY, data_only=True)

    # README sheet -> ordered sections of (label, text)
    readme = {"title": wb["README"]["A1"].value, "sections": []}
    current = {"heading": "Overview", "items": []}
    for label, text in wb["README"].iter_rows(min_row=2, values_only=True):
        if label is None and text is None:
            continue
        if text is None and label and label.isupper():
            if current["items"]:
                readme["sections"].append(current)
            current = {"heading": label.title(), "items": []}
        else:
            current["items"].append([clean(label), clean(text)])
    readme["sections"].append(current)

    pubs_raw = records(wb["Publications"])
    pubs_raw = [p for p in pubs_raw if isinstance(p["#"], int)]
    cites_by_work = {r["#"]: r for r in records(wb["Citations by Year"]) if isinstance(r["#"], int)}
    year_cols = [h for h in cites_by_work[next(iter(cites_by_work))] if re.fullmatch(r"\d{4}", str(h))]

    pubs = []
    for p in pubs_raw:
        cy = cites_by_work.get(p["#"], {})
        quart = p.get("Journal Quartile (SJR)") or ""
        m = re.match(r"Q([1-4])", quart)
        doi = p.get("DOI")
        pubs.append({
            "id": p["#"],
            "year": p.get("Year"),
            "month": p.get("Month"),
            "date": p.get("Publication date"),
            "title": p.get("Title"),
            "venue": p.get("Journal / venue"),
            "publisher": p.get("Publisher"),
            "issn_p": p.get("ISSN (print)"),
            "issn_e": p.get("ISSN (electronic)"),
            "isbn": p.get("ISBN"),
            "volume": p.get("Volume"),
            "issue": p.get("Issue"),
            "pages": p.get("Pages"),
            "item_type": p.get("Item type"),
            "article_type": p.get("Article Type"),
            "quartile_label": quart or None,
            "quartile": f"Q{m.group(1)}" if m else None,
            "doi": doi,
            "url": p.get("URL") or (f"https://doi.org/{doi}" if doi else None),
            "other_ids": p.get("Other IDs"),
            "scopus": p.get("Scopus"),
            "scopus_status": p.get("Scopus status"),
            "wos": p.get("WOS"),
            "wos_evidence": p.get("WOS evidence"),
            "aci": p.get("ACI"),
            "aci_journal": p.get("ACI journal"),
            "non_indexed": p.get("Non-indexed"),
            "gs_cites": p.get("GS citations (Dec 2026)") or 0,
            "crossref_cites": p.get("Crossref citations"),
            "traced_cites": p.get("Traced citing articles") or 0,
            "department": p.get("Department"),
            "faculty": split_names(p.get("CAFSD faculty involved")),
            "status_v6": p.get("Status vs v6"),
            "notes": p.get("Data notes"),
            "cites_by_year": {y: cy.get(y) for y in year_cols if cy.get(y)},
        })

    fac_map = records(wb["Faculty-Publication Map"])
    faculty = []
    for f in records(wb["Faculty"]):
        if not isinstance(f["#"], int):
            continue
        prof = f.get("Scholar profile")
        faculty.append({
            "name": f["Faculty"],
            "slug": slugify(f["Faculty"]),
            "department": f["Department"],
            "scholar": prof if prof and prof.startswith("http") else None,
            "works": f.get("Works") or 0,
            "scopus": f.get("Scopus-covered works") or 0,
            "q1q2": f.get("Q1-Q2 works") or 0,
            "reviews": f.get("Review articles") or 0,
            "gs_cites": f.get("GS citations (sum of works)") or 0,
            "profile_cites": f.get("Scholar profile: total citations"),
            "profile_cites_2021": f.get("Scholar profile: citations since 2021"),
            "new_since_v6": f.get("Works new since v6") or 0,
            "pubs": sorted({m["Pub #"] for m in fac_map if m["Faculty"] == f["Faculty"]}),
        })

    ws = wb["Department Summary"]
    depts, college = [], None
    for r in records(ws):
        row = {
            "name": r["Department"], "slug": slugify(r["Department"]),
            "faculty": r["Faculty"], "publishing": r["Publishing"], "works": r["Works"],
            "scopus": r["Scopus"], "q1q2": r["Q1-Q2"], "wos": r["WOS (Core)"], "aci": r["ACI"],
            "gs_cites": r["GS citations"], "new_since_v6": r["New since v6"],
        }
        if r["Department"] == "COLLEGE TOTAL":
            college = row
        else:
            row["pubs"] = sorted({m["Pub #"] for m in fac_map if m["Department"] == r["Department"]})
            depts.append(row)
    dept_note = footnotes(ws)

    cy_dept = {}
    for r in records(wb["Citations by Year - Dept"]):
        cy_dept[r["Department"]] = {y: r.get(y) or 0 for y in year_cols}
    split = [
        {"year": r["Year"], "scopus": r["Traced citations to Scopus-covered works"],
         "non_scopus": r["Traced citations to non-Scopus works"]}
        for r in records(wb["Cites by Yr - Scopus split"]) if isinstance(r["Year"], int)
    ]
    citing_split = [
        {"year": r["Year"], "scopus": r["Citing articles in Scopus venues"],
         "non_scopus": r["Citing articles in non-Scopus venues"]}
        for r in records(wb["Citing by Yr - Scopus"]) if isinstance(r["Year"], int)
    ]
    citing = [
        {"title": r["Citing article title"], "year": r["Citing year"], "venue": r["Citing venue"],
         "issn": r["Citing ISSN"], "doi": r["Citing DOI"], "scopus": r["Citing is Scopus?"],
         "scopus_source": r["Scopus source matched"], "cited_id": r["Cited Pub #"],
         "cited_title": r["-> Cites this CAFSD work"], "cited_dept": r["Cited work dept"],
         "source": r["Source"]}
        for r in records(wb["Citing Articles"])
    ]

    quarters = [r for r in records(wb["2026 by Quarter"]) if isinstance(r["Pub #"], int)]
    changelog = records(wb["Change Log"])
    excluded = records(wb["Excluded"])

    reports = []
    for path in QUARTERLY:
        qb = openpyxl.load_workbook(path, data_only=True)
        sheets = qb.sheetnames
        summary = [[clean(c) for c in r] for r in qb[sheets[0]].iter_rows(values_only=True)]
        m = re.search(r"Q(\d)_(\d{4})", path.name)
        reports.append({
            "slug": f"{m.group(2)}-q{m.group(1)}",
            "label": f"Q{m.group(1)} {m.group(2)}",
            "file": path.name,
            "summary": summary,
            "publications": [r for r in records(qb[sheets[1]]) if r.get("Title")],
            "citations": records(qb[sheets[2]]),
        })

    data = {
        "built": datetime.now().strftime("%Y-%m-%d"),
        "inventory_file": INVENTORY.name,
        "readme": readme,
        "college": college,
        "college_traced_cites": sum(s["scopus"] + s["non_scopus"] for s in split),
        "departments": depts,
        "department_note": dept_note,
        "faculty": faculty,
        "publications": pubs,
        "year_cols": year_cols,
        "cites_by_year_dept": cy_dept,
        "cites_split": split,
        "citing_split": citing_split,
        "citing": citing,
        "quarters_2026": quarters,
        "quarters_note": footnotes(wb["2026 by Quarter"]),
        "changelog": changelog,
        "excluded": excluded,
        "reports": reports,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    print(f"wrote {OUT.relative_to(ROOT)}: {len(pubs)} publications, {len(faculty)} faculty, "
          f"{len(depts)} departments, {len(citing)} citing articles, {len(reports)} report(s)")


if __name__ == "__main__":
    sys.exit(main())
