"""Flag self-citations among the Q3 citations.

Reads the "Q3 Citations Received" sheet of CAFSD_Q3_2026_Accomplishments.xlsx and stage2.json,
looks up the author lists of each citing paper and each cited CAFSD paper on Crossref, and writes
selfcite_q3.json: {citing_doi: {"flag": "No" | "Yes - CAFSD faculty" | "Yes - co-author", "shared": [...]}}.
An author is "shared" when surname and first initial match on both papers.
"""
import json, re, time, unicodedata, urllib.request, urllib.parse
from openpyxl import load_workbook

R = json.load(open('stage2.json'))
FAC = json.load(open('faculty.json'))
doi_by_title = {r['Title']: (r.get('DOI') or '').lower() for r in R}
fac_keys = set()
for n, _ in FAC:
    fam, giv = [x.strip() for x in n.split(',', 1)]
    for f in fam.split('-') + [fam]:
        fac_keys.add((f.lower(), giv[:1].lower()))
fac_keys.add(('icalia-gann', 'p')); fac_keys.add(('gann', 'p'))

def plain(s):
    return unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower().strip()

def authors(doi, cache={}):
    if not doi: return None
    if doi in cache: return cache[doi]
    for _ in range(4):
        try:
            m = json.load(urllib.request.urlopen('https://api.crossref.org/works/' + urllib.parse.quote(doi), timeout=60))['message']
            cache[doi] = {(plain(a.get('family')), plain(a.get('given'))[:1]) for a in m.get('author', []) if a.get('family')}
            return cache[doi]
        except Exception:
            time.sleep(3)
    cache[doi] = None
    return None

ws = load_workbook('CAFSD_Q3_2026_Accomplishments.xlsx', read_only=True)['Q3 Citations Received']
out = {}
for row in list(ws.iter_rows(values_only=True))[1:]:
    citing_doi, cited_title = row[4], row[8]
    a, b = authors(citing_doi), authors(doi_by_title.get(cited_title))
    if a is None or b is None:
        out[citing_doi] = {'flag': 'Unverified (author list unavailable)', 'shared': []}
        continue
    shared = sorted(a & b)
    if not shared:
        flag = 'No'
    elif any(s in fac_keys for s in shared):
        flag = 'Yes - CAFSD faculty'
    else:
        flag = 'Yes - co-author'
    out[citing_doi] = {'flag': flag, 'shared': [f'{g.upper()}. {f.title()}' for f, g in shared]}
    time.sleep(0.5)
json.dump(out, open('selfcite_q3.json', 'w'), indent=1)
for k, v in out.items():
    if v['flag'] != 'No': print(k, v)
print(len(out), 'checked')
