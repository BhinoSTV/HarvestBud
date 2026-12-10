import json, re
from collections import Counter, OrderedDict
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as L
R = json.load(open('stage2.json')); S2 = json.load(open('s2_cites.json')); CO = json.load(open('coci.json'))
SC = json.load(open('scopus_oct2026.json')); FAC = json.load(open('faculty.json')); FACDEPT = dict((n, d) for n, d in FAC)
V7 = load_workbook('CAFSD_College_Research_Consolidated_v7.xlsx', data_only=True)['Publications']
num = {r[4]: r[0] for r in V7.iter_rows(min_row=2, values_only=True) if r[4]}
norm = lambda s: re.sub(r'[^a-z0-9]', '', (s or '').lower())
DEPTS = ['Agribusiness','Agricultural Sciences - Batac','Agricultural Sciences - Dingras','Development Communication','Environmental Science','Food Science and Technology','Forestry']
HF = PatternFill('solid', fgColor='1F4E78'); HFont = Font(bold=True, color='FFFFFF'); BOLD = Font(bold=True)
def header(ws, row, cols, widths=None):
    for i, c in enumerate(cols, 1):
        x = ws.cell(row=row, column=i, value=c); x.fill = HF; x.font = HFont; x.alignment = Alignment(wrap_text=True, vertical='center', horizontal='center')
    if widths:
        for i, w in enumerate(widths, 1): ws.column_dimensions[L(i)].width = w
SBY = {}
for s in SC:
    for k in ('issn', 'eissn'):
        if s[k]: SBY.setdefault(s[k], []).append(s)
STT = {}
for s in SC: STT.setdefault(norm(s['title'].replace('&', 'and')), []).append(s)
def sc(issns, venue, y):
    import html; venue = html.unescape(venue or '').replace('&', 'and')
    rec = []
    for i in issns:
        if i: rec += SBY.get(i.replace('-', '').upper().zfill(8), [])
    if not rec and venue:
        c = STT.get(norm(venue), []); rec = c if len(c) == 1 else []
    if not rec: return 'No', None
    s = rec[0]
    ok = any(a <= y <= b for a, b in s['ranges']) or (s['active'] == 'Active' and max(b for a, b in s['ranges']) >= 2025)
    return ('Yes' if ok else 'No (outside coverage)'), s['title']
Q3 = ('2026-07-01', '2026-09-30')
inq3 = lambda d: d and Q3[0] <= d[:10] <= Q3[1] and len(d) >= 7
pubs = sorted([r for r in R if str(r['Year']) == '2026' and r['Month'] in ('Jul', 'Aug', 'Sep')], key=lambda r: r['Publication date'])
undated = [r for r in R if str(r['Year']) == '2026' and not r['Month']]
ytd = [r for r in R if str(r['Year']) == '2026' and r['Month'] in ('Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep')]
# citations received in Q3
cit = []; noyr = 0
for r in R:
    items = OrderedDict()
    for c in (S2.get(r['_key']) or {}).get('citations') or []:
        doi = ((c.get('externalIds') or {}).get('DOI') or '').lower()
        pv = c.get('publicationVenue') or {}
        items[doi or 'T:' + norm(c.get('title'))] = {'title': c.get('title'), 'date': c.get('publicationDate'), 'year': c.get('year'),
            'venue': (c.get('journal') or {}).get('name') or c.get('venue') or pv.get('name'), 'issns': [x for x in [pv.get('issn')] + list(pv.get('alternate_issns') or []) if x], 'doi': doi or None}
    for c in CO['cites'].get(r['_key']) or []:
        m = CO['meta'].get(c['doi']) or {}
        if c['doi'] in items:
            it = items[c['doi']]; it['date'] = it['date'] or c.get('creation'); it['issns'] = it['issns'] or m.get('issn') or []; it['venue'] = it['venue'] or m.get('venue')
        else:
            items[c['doi']] = {'title': m.get('title'), 'date': c.get('creation'), 'year': m.get('year'), 'venue': m.get('venue'), 'issns': m.get('issn') or [], 'doi': c['doi']}
    for it in items.values():
        if it['year'] == 2026 and not (it['date'] and len(it['date']) >= 7): noyr += 1
        if inq3(it['date']):
            s, st = sc(it['issns'], it['venue'], 2026)
            import html as _h
            cit.append([it['date'][:10], _h.unescape(it['title'] or ''), _h.unescape(it['venue'] or ''), '; '.join(it['issns']) or None, it['doi'], s, st, num.get(r['Title']), r['Title'], r['Scopus'], r['Department'], '; '.join(r['_fac'])])
cit.sort()
try: SELF = json.load(open('selfcite_q3.json'))  # from selfcite.py
except FileNotFoundError: SELF = {}
for c in cit: c.append((SELF.get(c[4]) or {}).get('flag', 'Not checked'))
isself = lambda c: c[12].startswith('Yes')
isfacself = lambda c: c[12] == 'Yes - CAFSD faculty'
wb = Workbook(); sm = wb.active; sm.title = 'Q3 2026 Summary'
sm['A1'] = 'CAFSD Research Accomplishments - Q3 2026 (July 1 - September 30, 2026)'; sm['A1'].font = Font(bold=True, size=14)
sm['A2'] = 'Source: CAFSD Research Inventory v7 (data as of 2026-12-10). Quarter = earliest public date (online-first where stated).'
nS = sum(r['Scopus'] == 'Y' for r in pubs)
rows = [('PUBLICATIONS PUBLISHED IN Q3 2026', None),
 ('Publications', len(pubs)), ('  of which Scopus-indexed', nS), ('  % Scopus (PREXC 3.1.4 basis)', nS / len(pubs) if pubs else 0),
 ('  Journal articles (excl. chapters/preprints/abstracts)', sum(r['Article Type'] in ('Original Research Article', 'Short Communication') or r['Article Type'].startswith('Review') for r in pubs)),
 ('  Q1 / Q2 / Q3 / Q4 journals', ' / '.join(str(sum(str(r['Journal Quartile (SJR)']).startswith(q) for r in pubs)) for q in ('Q1', 'Q2', 'Q3', 'Q4'))),
 ('  Web of Science (Core)', sum(str(r['WOS']).startswith('Yes') for r in pubs)), ('  ASEAN Citation Index', sum(r['ACI'] == 'Y' for r in pubs)),
 ('  Faculty involved', len({f for r in pubs for f in r['_fac']})), (None, None),
 ('YEAR-TO-DATE (Jan 1 - Sep 30, 2026)', None), ('Publications', len(ytd)), ('  of which Scopus-indexed', sum(r['Scopus'] == 'Y' for r in ytd)),
 ('  % Scopus', sum(r['Scopus'] == 'Y' for r in ytd) / len(ytd)), ('  plus 2026 papers whose journal gives no month (may fall in any quarter)', len(undated)), (None, None),
 ('CITATIONS RECEIVED IN Q3 2026 (traced; only citing papers published Jul 1 - Sep 30, 2026)', None),
 ('Gross citations (all citing papers dated Jul-Sep 2026)', len(cit)), ('  of which in Scopus venues', sum(c[5] == 'Yes' for c in cit)),
 ('Self-citations by CAFSD faculty', sum(isfacself(c) for c in cit)),
 ('Self-citations by a non-CAFSD co-author of the cited work', sum(isself(c) and not isfacself(c) for c in cit)),
 ('Net citations (excluding CAFSD faculty self-citations)', sum(not isfacself(c) for c in cit)),
 ('Net citations (strict: excluding all author self-citations)', sum(not isself(c) for c in cit)),
 ('  of which in Scopus venues', sum(c[5] == 'Yes' and not isself(c) for c in cit)),
 ('  CAFSD works cited', len({c[8] for c in cit})), ('  2026 citing papers with no exact date (not assignable to a quarter)', noyr)]
r0 = 4
for i, (a, b) in enumerate(rows):
    sm.cell(row=r0 + i, column=1, value=a); c = sm.cell(row=r0 + i, column=2, value=b)
    if a and b is None: sm.cell(row=r0 + i, column=1).font = BOLD
    if isinstance(b, float): c.number_format = '0.0%'
r = r0 + len(rows) + 1
sm.cell(row=r, column=1, value='BY DEPARTMENT (Q3 2026)').font = BOLD
header(sm, r + 1, ['Department', 'Publications', 'Scopus', 'Citations - gross', 'Citations - net (strict)'])
for j, d in enumerate(DEPTS, start=r + 2):
    sm.cell(row=j, column=1, value=d)
    sm.cell(row=j, column=2, value=sum(any(FACDEPT[f] == d for f in p['_fac']) for p in pubs))
    sm.cell(row=j, column=3, value=sum(any(FACDEPT[f] == d for f in p['_fac']) and p['Scopus'] == 'Y' for p in pubs))
    sm.cell(row=j, column=4, value=sum(c[10] == d for c in cit))
    sm.cell(row=j, column=5, value=sum(c[10] == d and not isself(c) for c in cit))
r = j + 2
sm.cell(row=r, column=1, value='BY FACULTY (Q3 2026)').font = BOLD
header(sm, r + 1, ['Faculty', 'Department', 'Publications', 'Scopus', 'Citations - gross', 'Citations - net (strict)'])
facs = sorted({f for p in pubs for f in p['_fac']} | {f for c in cit for f in c[11].split('; ') if f})
for j, f in enumerate(facs, start=r + 2):
    vals = [f, FACDEPT.get(f), sum(f in p['_fac'] for p in pubs), sum(f in p['_fac'] and p['Scopus'] == 'Y' for p in pubs), sum(f in c[11] for c in cit),
            sum(f in c[11] and not isself(c) for c in cit)]
    for k, v in enumerate(vals, 1): sm.cell(row=j, column=k, value=v)
r = j + 2
notes = ['NOTES',
 'Undated 2026 papers (journal gives year only) are listed on the "Q3 Publications" sheet below the Q3 list; confirm their month with the authors before adding any to Q3.',
 'Citations: Google Scholar no longer releases per-article citation dates to automated requests, so Q3 citations are counted from citing papers traced in Semantic Scholar and OpenCitations by their publication date. True totals are higher (Google Scholar total for all CAFSD works: see v7 workbook).',
 'Scopus status of citing papers checked against the October 2026 Scopus source list.',
 'Gross = every citing paper. Self-citation = the citing paper shares an author (surname + first initial, from Crossref) with the cited CAFSD work. '
 'Q3 2026 had no CAFSD-faculty self-citations; one citation (to Garcia 2019) is a self-citation by co-author K. L. Damo (MMSU, not CAFSD).',
 'Re-check 2026-12-10: Crossref (210 MMSU-affiliated 2026 records + name search of all 76 faculty) and all 18 Google Scholar profiles showed no publications missing from v7.']
for i, n in enumerate(notes):
    sm.cell(row=r + i, column=1, value=n)
    if i == 0: sm.cell(row=r + i, column=1).font = BOLD
sm.column_dimensions['A'].width = 62; sm.column_dimensions['B'].width = 30; sm.column_dimensions['C'].width = 12; sm.column_dimensions['D'].width = 16; sm.column_dimensions['E'].width = 16; sm.column_dimensions['F'].width = 16
# publications sheet
ps = wb.create_sheet('Q3 Publications')
PC = ['v7 #', 'Publication date', 'Title', 'Journal / venue', 'Volume', 'Issue', 'Pages', 'DOI', 'ISSN / ISBN', 'Article Type', 'Scopus', 'Quartile (SJR)', 'WOS', 'ACI', 'CAFSD faculty', 'Department']
header(ps, 1, PC, [6, 12, 60, 34, 7, 7, 10, 28, 18, 20, 8, 12, 12, 6, 34, 26])
def prow(ws, i, r):
    vals = [num.get(r['Title']), r['Publication date'], r['Title'], r['Journal / venue'], r['Volume'], r['Issue'], r['Pages'], r['DOI'],
            r['ISSN (electronic)'] or r['ISSN (print)'] or r.get('ISBN'), r['Article Type'], r['Scopus'], r['Journal Quartile (SJR)'], r['WOS'], r['ACI'], '; '.join(r['_fac']), r['Department']]
    for k, v in enumerate(vals, 1): ws.cell(row=i, column=k, value=v)
for i, p in enumerate(pubs, start=2): prow(ps, i, p)
i = len(pubs) + 3
ps.cell(row=i, column=3, value='2026 papers with no month given (could belong to any quarter - confirm with authors):').font = BOLD
for k, p in enumerate(undated, start=i + 1): prow(ps, k, p)
ps.freeze_panes = 'A2'
# citations sheet
cs = wb.create_sheet('Q3 Citations Received')
header(cs, 1, ['Citing date', 'Citing article', 'Citing venue', 'Citing ISSN', 'Citing DOI', 'Citing is Scopus?', 'Scopus source', 'Cited v7 #', 'Cited CAFSD work', 'Cited work Scopus?', 'Department', 'CAFSD faculty', 'Self-citation?'],
       [11, 50, 30, 16, 26, 10, 28, 7, 50, 9, 26, 34, 20])
for i, c in enumerate(cit, start=2):
    for k, v in enumerate(c, 1): cs.cell(row=i, column=k, value=v)
cs.freeze_panes = 'A2'
wb.save('CAFSD_Q3_2026_Accomplishments.xlsx')
print(len(pubs), 'pubs', nS, 'scopus |', len(ytd), 'ytd |', len(undated), 'undated |', len(cit), 'Q3 citations', sum(c[5] == 'Yes' for c in cit), 'scopus |', noyr, 'no-date')
for c in cit: print(c[0], '|', (c[2] or '')[:30], '|', c[5], '|', c[8][:45])
