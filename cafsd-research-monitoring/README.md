# CAFSD research monitoring (MMSU)

`CAFSD_College_Research_Consolidated_v7.xlsx` - publication and citation inventory for the 76 CAFSD faculty, rebuilt 2026-12-10.
See its README sheet for sources, method and limits.

## Rebuilding
Run from a folder containing `scripts/` and `data/` copies (all paths are relative):
1. `gs_harvest.py` - Google Scholar profiles -> `gs_profiles.json`; `make_works.py` clusters them -> `works.json`
2. `cr_sweep.py`, `cr_enrich.py` - Crossref sweeps and metadata
3. Download the Scopus source list (`ext_list_<Mon>_<Year>.xlsx`, linked from elsevier.com/products/scopus/content/content-policy-and-selection) and convert it to `scopus_oct2026.json` (see the snippet in the session notes; columns: ISSN, EISSN, Active, Coverage)
4. `wos_lookup.py issns.json`, ACI journal list via POST https://asean-cites.org/backend/journal/list_all_journal -> `aci_journals.json`
5. `rebuild.py` -> `classify.py` -> `s2_cites.py` + `coci.py` -> `write_v7.py`, then recalculate in LibreOffice

## Q3 2026 report
`CAFSD_Q3_2026_Accomplishments.xlsx` - publications and citations for July 1 - September 30, 2026 only (`scripts/write_q3.py`).
Citations are shown gross and net: `scripts/selfcite.py` compares Crossref author lists of each citing and cited paper and writes `data/selfcite_q3.json`, which `write_q3.py` reads.
Q3 2026: 4 publications (3 Scopus); 19 gross citations (14 in Scopus venues), 0 CAFSD-faculty self-citations, 18 net under the strict rule.

## Re-check log
- 2026-12-10: `scripts/recheck_crossref_2026.py` (MMSU affiliation + all-faculty name search, 2026) and a fresh `gs_harvest.py` run found no publications missing from v7 and no change in Scholar profile totals.

## Q3 2026 coordinator report (RD-TEMP-017)
`reports/RD-TEMP-017_CAFSD_Q3-2026_Research_Coordinator_Report_updated_v3.docx` - the coordinator's v2 report with Section II (publications) and Section III (citations) filled from the inventory.
Built by `scripts/update_q3_coordinator_report.py` from the v2 .docx, `data/q3_report_meta.json` (Crossref metadata) and `data/selfcite_q3.json`.
