# HArvestBud
This is a website for Doki Bino's center that can provide insight about different topics

## CAFSD Research Portal (`/cafsd/`)

Publication and citation portal for the College of Agriculture, Food and Sustainable Development (MMSU), built on the v7 research inventory in `cafsd-research-monitoring/`.

| Page | What it shows |
|---|---|
| `/cafsd/` | College totals, publications and traced citations per year, department table, most cited and latest works |
| `/cafsd/publications` | All 147 works; filter by department, year, index (Scopus/WoS/ACI), SJR quartile, type; CSV export of the filtered list |
| `/cafsd/publications/<n>` | Full record, indexing evidence, data notes, traced citing papers |
| `/cafsd/faculty`, `/cafsd/faculty/<slug>` | All 76 faculty with per-person totals and works |
| `/cafsd/departments/<slug>` | Department totals, charts, members and works |
| `/cafsd/citations` | Citations per year (Scopus split), department x year table, all traced citing papers |
| `/cafsd/reports` | Quarterly reports, 2026 by quarter, change log and excluded works |
| `/cafsd/about` | Sources, method and limits (from the workbook README) |
| `/cafsd/api/publications.json`, `/cafsd/api/faculty.json` | Data as JSON |

Run locally:

```bash
pip install -r requirements.txt
python app.py            # http://localhost:5000/cafsd/
```

Production: `gunicorn app:app`.

Updating the data: rebuild and recalculate the inventory workbook, then run
`python cafsd-research-monitoring/scripts/export_site_data.py` to regenerate
`cafsd_site/data/site_data.json`, and restart the app. New
`CAFSD_Q<n>_<year>_Accomplishments.xlsx` files are picked up as reports.
