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
