import json, re, difflib
from collections import Counter, defaultdict
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as L

R = json.load(open('stage2.json'))
EX = json.load(open('stage1.json'))['excl']
FAC = json.load(open('faculty.json')); FACDEPT = dict((n, d) for n, d in FAC)
GS = json.load(open('gs_profiles.json'))
S2 = json.load(open('s2_cites.json'))
SC = json.load(open('scopus_oct2026.json'))
V2 = json.load(open('v2_titles_trunc90.json'))
DEPTS = ['Agribusiness','Agricultural Sciences - Batac','Agricultural Sciences - Dingras','Development Communication','Environmental Science','Food Science and Technology','Forestry']
norm = lambda s: re.sub(r'[^a-z0-9]', '', (s or '').lower())
SCHOLAR = {k: v['sid'] for k, v in GS.items()}
HF = PatternFill('solid', fgColor='1F4E78'); HFont = Font(bold=True, color='FFFFFF')
NEWF = PatternFill('solid', fgColor='E2EFDA'); CHGF = PatternFill('solid', fgColor='FFF2CC'); WARNF = PatternFill('solid', fgColor='FCE4D6')
BOLD = Font(bold=True)
TODAY = '2026-12-10'

# ---------- v6 membership ----------
V6ADD = ['mutations in distal cis-regulatory', 'biochemical and compositional variation among five philippine garlic', 'integrative approaches in microbial fermentation',
         'market chain analysis of bitter gourd', 'root growth potentials and morphological', 'branch marcotting propagation', 'desmanthus as hedgerows',
         'intercropping desmanthus virgatus', 'performance and nutrient composition of three leguminous', 'application of systems analysis methodology',
         'growth of four lesser-used tree species']
v2n = [norm(t) for t in V2]
def in_v6(r):
    n = norm(r['Title'])
    if any(n.startswith(norm(a)[:35]) for a in V6ADD): return True
    return any(n[:45] == v[:45] or difflib.SequenceMatcher(None, n[:80], v[:80]).ratio() > 0.88 for v in v2n)
for r in R:
    r['_status'] = 'In v6' if in_v6(r) else 'NEW since v6'
    if r['_key'].startswith('W') and 'quantified impact of projected climate' in r['Title'].lower(): r['_status'] = 'In v6 (now published version)'

def header(ws, cols, widths=None):
    for i, c in enumerate(cols, 1):
        x = ws.cell(row=1, column=i, value=c); x.fill = HF; x.font = HFont
        x.alignment = Alignment(wrap_text=True, vertical='center', horizontal='center')
    ws.freeze_panes = 'A2'
    if widths:
        for i, w in enumerate(widths, 1): ws.column_dimensions[L(i)].width = w

def ykey(r):
    try: return (-int(r['Year']), r['Publication date'] or '', r['Title'].lower())
    except Exception: return (1, '', r['Title'].lower())
R.sort(key=ykey)
N = len(R)
num = {r['_key']: i + 1 for i, r in enumerate(R)}

# ---------- Scopus index for citing venues ----------
SBY = {}
for s in SC:
    for k in ('issn', 'eissn'):
        if s[k]: SBY.setdefault(s[k], []).append(s)
STT = {}
for s in SC: STT.setdefault(norm(s['title'].replace('&', 'and')), []).append(s)
def sc_cite(issns, venue, year):
    import html; venue = html.unescape(venue or '').replace('&', 'and')
    recs = []
    for i in issns:
        if i: recs += SBY.get(i.replace('-', '').upper().zfill(8), [])
    how = 'issn'
    if not recs and venue:
        c = STT.get(norm(venue), [])
        if len(c) == 1: recs = c; how = 'title'
    if not recs: return 'No', None, None, 'none'
    s = recs[0]
    try: y = int(year)
    except Exception: y = None
    ok = y is None or any(a <= y <= b for a, b in s['ranges']) or (s['active'] == 'Active' and y > max(b for a, b in s['ranges']) and max(b for a, b in s['ranges']) >= 2025)
    return ('Yes' if ok else 'No (outside coverage)'), s['title'], s['coverage'], how

# ---------- citations ----------
YRS = list(range(2008, 2027))
traced = {}; citing_rows = []
CO = json.load(open('coci.json'))
for r in R:
    items = {}
    for c in ((S2.get(r['_key']) or {}).get('citations') or []):
        doi = ((c.get('externalIds') or {}).get('DOI') or '').lower()
        y = c.get('year') or (int(c['publicationDate'][:4]) if c.get('publicationDate') else None)
        pv = c.get('publicationVenue') or {}
        issns = [x for x in [pv.get('issn')] + list(pv.get('alternate_issns') or []) if x]
        venue = (c.get('journal') or {}).get('name') or c.get('venue') or pv.get('name')
        items[doi or 'T:' + norm(c.get('title'))] = {'title': c.get('title'), 'year': y, 'venue': venue, 'issns': issns, 'doi': doi or None, 'src': 'Semantic Scholar'}
    for c in (CO['cites'].get(r['_key']) or []):
        m = CO['meta'].get(c['doi']) or {}
        y = m.get('year') or (int(c['creation'][:4]) if c.get('creation') else None)
        k = c['doi']
        if k in items:
            it = items[k]; it['src'] += ' + OpenCitations'
            if not it['issns'] and m.get('issn'): it['issns'] = m['issn']
            if not it['venue'] and m.get('venue'): it['venue'] = m['venue']
            continue
        items[k] = {'title': m.get('title'), 'year': y, 'venue': m.get('venue'), 'issns': m.get('issn') or [], 'doi': c['doi'], 'src': 'OpenCitations'}
    by = Counter()
    for it in items.values():
        if it['year']: by[int(it['year'])] += 1
        isc, stitle, scov, how = sc_cite(it['issns'], it['venue'], it['year'])
        citing_rows.append([__import__('html').unescape(it['title'] or ''), it['year'], __import__('html').unescape(it['venue'] or ''), '; '.join(it['issns']) or None, it['doi'], isc, stitle, scov, how,
                            r['Title'], r['Department'], r['Scopus'], r['DOI'], num[r['_key']], it['src']])
    traced[r['_key']] = by

wb = Workbook(); wb.remove(wb.active)
readme = wb.create_sheet('README'); ds = wb.create_sheet('Department Summary'); pub = wb.create_sheet('Publications')
q26 = wb.create_sheet('2026 by Quarter'); chg = wb.create_sheet('Change Log'); exs = wb.create_sheet('Excluded')
cby = wb.create_sheet('Citations by Year'); cbd = wb.create_sheet('Citations by Year - Dept'); css = wb.create_sheet('Cites by Yr - Scopus split')
cit = wb.create_sheet('Citing Articles'); cis = wb.create_sheet('Citing by Yr - Scopus'); fpm = wb.create_sheet('Faculty-Publication Map'); fac = wb.create_sheet('Faculty')

# ---------- Publications ----------
PC = ['#','Year','Month','Publication date','Title','Journal / venue','Publisher','ISSN (print)','ISSN (electronic)','ISBN','Volume','Issue','Pages','Item type',
      'Article Type','Journal Quartile (SJR)','DOI','URL','Other IDs','Scopus','Scopus status','WOS','WOS evidence','ACI','ACI journal','Non-indexed',
      'GS citations (Dec 2026)','Crossref citations','Traced citing articles','Department','CAFSD faculty involved','Status vs v6','Data notes']
header(pub, PC, [5,6,6,12,55,34,18,11,11,14,7,7,10,14,20,16,26,26,22,8,34,12,24,6,20,9,10,9,9,24,40,14,60])
for i, r in enumerate(R, start=2):
    vals = [num[r['_key']], r['Year'], r['Month'], r['Publication date'], r['Title'], r['Journal / venue'], r['Publisher'], r['ISSN (print)'], r['ISSN (electronic)'],
            r.get('ISBN'), r['Volume'], r['Issue'], r['Pages'], r['Item type'], r['Article Type'], r['Journal Quartile (SJR)'], r['DOI'], r['URL'], r['Other IDs'],
            r['Scopus'], r['Scopus status'], r['WOS'], r['WOS evidence'], r['ACI'], r['ACI journal'], r['Non-indexed'], r['GS citations'], r['Crossref citations'],
            sum(traced[r['_key']].values()), r['Department'], '; '.join(r['_fac']), r['_status'], ' | '.join(r['_notes'])]
    for j, v in enumerate(vals, 1): pub.cell(row=i, column=j, value=v)
    fill = NEWF if r['_status'] == 'NEW since v6' else (CHGF if r['_notes'] else None)
    if r['Scopus'] == 'Unverified': fill = WARNF
    if fill:
        for j in range(1, len(PC) + 1): pub.cell(row=i, column=j).fill = fill
T = N + 2
pub.cell(row=T, column=5, value='TOTALS').font = BOLD
pub.cell(row=T, column=4, value=f'=COUNTA(E2:E{N+1})&" works"')
pub.cell(row=T, column=20, value=f'=COUNTIF(T2:T{N+1},"Y")')
pub.cell(row=T, column=22, value=f'=COUNTIF(V2:V{N+1},"Yes*")')
pub.cell(row=T, column=24, value=f'=COUNTIF(X2:X{N+1},"Y")')
pub.cell(row=T, column=26, value=f'=COUNTIF(Z2:Z{N+1},"Y")')
for c in (27, 28, 29): pub.cell(row=T, column=c, value=f'=SUM({L(c)}2:{L(c)}{N+1})')
pub.auto_filter.ref = f'A1:{L(len(PC))}{N+1}'

# ---------- Faculty-Publication Map ----------
header(fpm, ['Pub #','Faculty','Department','Year','Scopus','GS citations','Journal Quartile','Article Type','Publication title'], [7,34,28,7,8,10,18,22,60])
pairs = sorted((num[r['_key']], f) for r in R for f in r['_fac']); M = len(pairs)
rA = f'Publications!$A$2:$A${N+1}'
for i, (n_, f) in enumerate(pairs, start=2):
    fpm.cell(row=i, column=1, value=n_); fpm.cell(row=i, column=2, value=f); fpm.cell(row=i, column=3, value=FACDEPT.get(f))
    for c, col in [(4,'B'),(5,'T'),(6,'AA'),(7,'P'),(8,'O'),(9,'E')]:
        fpm.cell(row=i, column=c, value=f'=INDEX(Publications!${col}$2:${col}${N+1},MATCH($A{i},{rA},0))')

# ---------- Faculty ----------
header(fac, ['#','Faculty','Department','Scholar profile','Works','Scopus-covered works','Q1-Q2 works','Review articles','GS citations (sum of works)',
             'Scholar profile: total citations','Scholar profile: citations since 2021','Works new since v6'], [5,34,28,44,8,10,9,9,12,12,12,10])
mB = f"'Faculty-Publication Map'!$B$2:$B${M+1}"; fm = "'Faculty-Publication Map'!"
for i, (n_, d) in enumerate(FAC, start=2):
    fac.cell(row=i, column=1, value=i - 1); fac.cell(row=i, column=2, value=n_); fac.cell(row=i, column=3, value=d)
    sid = SCHOLAR.get(n_)
    fac.cell(row=i, column=4, value=f'https://scholar.google.com/citations?user={sid}' if sid else '—')
    fac.cell(row=i, column=5, value=f'=COUNTIF({mB},$B{i})')
    fac.cell(row=i, column=6, value=f'=COUNTIFS({mB},$B{i},{fm}$E$2:$E${M+1},"Y")')
    fac.cell(row=i, column=7, value=f'=COUNTIFS({mB},$B{i},{fm}$G$2:$G${M+1},"Q1*")+COUNTIFS({mB},$B{i},{fm}$G$2:$G${M+1},"Q2*")')
    fac.cell(row=i, column=8, value=f'=COUNTIFS({mB},$B{i},{fm}$H$2:$H${M+1},"Review*")')
    fac.cell(row=i, column=9, value=f'=SUMIF({mB},$B{i},{fm}$F$2:$F${M+1})')
    ct = (GS.get(n_) or {}).get('meta', {}).get('cites_table') or []
    fac.cell(row=i, column=10, value=int(ct[0]) if ct else None); fac.cell(row=i, column=11, value=int(ct[1]) if len(ct) > 1 else None)
    fac.cell(row=i, column=12, value=sum(1 for r in R if n_ in r['_fac'] and r['_status'] == 'NEW since v6'))
FT = len(FAC) + 2
fac.cell(row=FT, column=2, value='TOTALS (co-authored works counted for each author)').font = BOLD
for c in range(5, 13):
    if c in (10, 11): continue
    fac.cell(row=FT, column=c, value=f'=SUM({L(c)}2:{L(c)}{FT-1})')

# ---------- Citations by Year ----------
header(cby, ['#','Title','Pub. year','Scopus'] + [str(y) for y in YRS] + ['Traced total','GS total (Dec 2026)','Not traceable by year'],
       [5,55,8,8] + [6]*len(YRS) + [9,10,11])
for i, r in enumerate(R, start=2):
    cby.cell(row=i, column=1, value=num[r['_key']]); cby.cell(row=i, column=2, value=r['Title'])
    cby.cell(row=i, column=3, value=f'=Publications!B{i}'); cby.cell(row=i, column=4, value=f'=Publications!T{i}')
    by = traced[r['_key']]
    for j, y in enumerate(YRS):
        if by.get(y): cby.cell(row=i, column=5 + j, value=by[y])
    pre = sum(v for y, v in by.items() if y < YRS[0])
    tc = 5 + len(YRS)
    cby.cell(row=i, column=tc, value=f'=SUM(E{i}:{L(tc-1)}{i})' + (f'+{pre}' if pre else ''))
    cby.cell(row=i, column=tc + 1, value=r['GS citations'] or 0)
    cby.cell(row=i, column=tc + 2, value=f'=MAX(0,{L(tc+1)}{i}-{L(tc)}{i})')
cT = N + 2
cby.cell(row=cT, column=2, value='TOTAL').font = BOLD
for c in range(5, 5 + len(YRS) + 3): cby.cell(row=cT, column=c, value=f'=SUM({L(c)}2:{L(c)}{N+1})')
cby.cell(row=cT + 2, column=2, value='Year columns = citing papers traced in Semantic Scholar and OpenCitations (deduplicated), by the citing paper\'s year. Google Scholar no longer serves per-article yearly counts to automated requests, so the GS total is shown separately; "Not traceable by year" = GS total minus traced (citations Scholar counts but no open index lists, e.g. theses, local journals).')

# ---------- Citations by Year - Dept ----------
header(cbd, ['Department'] + [str(y) for y in YRS] + ['Traced total','GS total'], [30] + [6]*len(YRS) + [9,9])
for i, d in enumerate(DEPTS, start=2):
    cbd.cell(row=i, column=1, value=d)
    for j in range(len(YRS) + 2):
        src = L(5 + j) if j < len(YRS) + 1 else L(5 + len(YRS) + 1)
        cbd.cell(row=i, column=2 + j, value=f"=SUMIF(Publications!$AD$2:$AD${N+1},$A{i},'Citations by Year'!{src}$2:{src}${N+1})")
dt = len(DEPTS) + 2
cbd.cell(row=dt, column=1, value='COLLEGE TOTAL').font = BOLD
for j in range(len(YRS) + 2): cbd.cell(row=dt, column=2 + j, value=f'=SUM({L(2+j)}2:{L(2+j)}{dt-1})')
cbd.cell(row=dt + 2, column=1, value='Each work counted once under its primary Department (Publications column AD).')

# ---------- Cites by Yr - Scopus split ----------
header(css, ['Year','Traced citations to Scopus-covered works','Traced citations to non-Scopus works','Total','% Scopus'], [8,22,22,10,10])
for i, y in enumerate(YRS, start=2):
    col = L(5 + i - 2)
    css.cell(row=i, column=1, value=y)
    css.cell(row=i, column=2, value=f"=SUMIF('Citations by Year'!$D$2:$D${N+1},\"Y\",'Citations by Year'!{col}$2:{col}${N+1})")
    css.cell(row=i, column=3, value=f"='Citations by Year'!{col}{cT}-B{i}")
    css.cell(row=i, column=4, value=f'=B{i}+C{i}')
    css.cell(row=i, column=5, value=f'=IF(D{i}=0,"",B{i}/D{i})'); css.cell(row=i, column=5).number_format = '0%'
st = len(YRS) + 2
css.cell(row=st, column=1, value='TOTAL').font = BOLD
for c in (2, 3, 4): css.cell(row=st, column=c, value=f'=SUM({L(c)}2:{L(c)}{st-1})')
css.cell(row=st, column=5, value=f'=IF(D{st}=0,"",B{st}/D{st})'); css.cell(row=st, column=5).number_format = '0%'
css.cell(row=st + 2, column=1, value='Basis: was the CAFSD work BEING CITED published in a Scopus-covered venue (Publications column T = Y)?')

# ---------- Citing Articles ----------
CC = ['#','Citing article title','Citing year','Citing venue','Citing ISSN','Citing DOI','Citing is Scopus?','Scopus source matched','Scopus coverage','Match method',
      '-> Cites this CAFSD work','Cited work dept','Cited work Scopus?','Cited work DOI','Cited Pub #','Source']
header(cit, CC, [5,50,8,30,16,26,10,30,14,9,50,24,8,26,7,22])
citing_rows.sort(key=lambda x: (-(x[1] or 0), x[0] or ''))
for i, row in enumerate(citing_rows, start=2):
    cit.cell(row=i, column=1, value=i - 1)
    for j, v in enumerate(row, 2): cit.cell(row=i, column=j, value=v)
nca = len(citing_rows)
header(cis, ['Year','Citing articles in Scopus venues','Citing articles in non-Scopus venues','Total','% Scopus'], [8,22,22,10,10])
cyrs = sorted({r[1] for r in citing_rows if r[1]})
for i, y in enumerate(cyrs, start=2):
    cis.cell(row=i, column=1, value=y)
    cis.cell(row=i, column=2, value=f"=COUNTIFS('Citing Articles'!$C$2:$C${nca+1},A{i},'Citing Articles'!$G$2:$G${nca+1},\"Yes\")")
    cis.cell(row=i, column=3, value=f"=COUNTIF('Citing Articles'!$C$2:$C${nca+1},A{i})-B{i}")
    cis.cell(row=i, column=4, value=f'=B{i}+C{i}')
    cis.cell(row=i, column=5, value=f'=IF(D{i}=0,"",B{i}/D{i})'); cis.cell(row=i, column=5).number_format = '0%'
it_ = len(cyrs) + 2
cis.cell(row=it_, column=1, value='TOTAL').font = BOLD
for c in (2, 3, 4): cis.cell(row=it_, column=c, value=f'=SUM({L(c)}2:{L(c)}{it_-1})')
cis.cell(row=it_, column=5, value=f'=IF(D{it_}=0,"",B{it_}/D{it_})'); cis.cell(row=it_, column=5).number_format = '0%'
cis.cell(row=it_ + 2, column=1, value='Basis: is the article DOING the citing published in a Scopus-indexed venue (Oct 2026 Scopus list, coverage year checked)?')

# ---------- Department Summary ----------
header(ds, ['Department','Faculty','Publishing','Works','Scopus','Q1-Q2','WOS (Core)','ACI','GS citations','New since v6'], [30,9,10,8,8,8,10,6,12,10])
for i, d in enumerate(DEPTS, start=2):
    ds.cell(row=i, column=1, value=d)
    ds.cell(row=i, column=2, value=f'=COUNTIF(Faculty!$C$2:$C${FT-1},A{i})')
    ds.cell(row=i, column=3, value=f'=COUNTIFS(Faculty!$C$2:$C${FT-1},A{i},Faculty!$E$2:$E${FT-1},">0")')
    w = [r for r in R if any(FACDEPT.get(f) == d for f in r['_fac'])]
    vals = [len(w), sum(r['Scopus'] == 'Y' for r in w), sum(str(r['Journal Quartile (SJR)'])[:2] in ('Q1', 'Q2') for r in w),
            sum(str(r['WOS']).startswith('Yes') for r in w), sum(r['ACI'] == 'Y' for r in w), sum(r['GS citations'] or 0 for r in w), sum(r['_status'] == 'NEW since v6' for r in w)]
    for j, v in enumerate(vals, 4): ds.cell(row=i, column=j, value=v)
tr = len(DEPTS) + 2
ds.cell(row=tr, column=1, value='COLLEGE TOTAL').font = BOLD
ds.cell(row=tr, column=2, value=f'=SUM(B2:B{tr-1})'); ds.cell(row=tr, column=3, value=f'=SUM(C2:C{tr-1})')
vals = [N, sum(r['Scopus'] == 'Y' for r in R), sum(str(r['Journal Quartile (SJR)'])[:2] in ('Q1', 'Q2') for r in R), sum(str(r['WOS']).startswith('Yes') for r in R),
        sum(r['ACI'] == 'Y' for r in R), sum(r['GS citations'] or 0 for r in R), sum(r['_status'] == 'NEW since v6' for r in R)]
for j, v in enumerate(vals, 4): ds.cell(row=tr, column=j, value=v)
ds.cell(row=tr + 2, column=1, value='Department rows count a work once per department with an author on it (cross-department co-authorship), so they can exceed the college total, which counts each work once.')

# ---------- 2026 by Quarter ----------
QOF = {m: (i // 3) + 1 for i, m in enumerate(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'])}
header(q26, ['Pub #','Quarter','Month','Publication date','Title','Journal / venue','Article Type','Scopus','Quartile','CAFSD faculty','Status vs v6','Date basis'],
       [6,9,7,22,55,30,20,8,12,40,14,40])
rows26 = sorted([r for r in R if str(r['Year']) == '2026'], key=lambda r: (QOF.get(r['Month'], 9), r['Publication date'] or ''))
for i, r in enumerate(rows26, start=2):
    q = f"Q{QOF[r['Month']]}" if r['Month'] in QOF else 'Undated'
    basis = 'Journal/Crossref date' if r['Month'] else 'Year only - journal gives no month'
    for n_ in r['_notes']:
        if any(k in n_ for k in ('online', 'SciELO', 'journal page', 'J-STAGE')): basis = n_
    vals = [num[r['_key']], q, r['Month'], r['Publication date'], r['Title'], r['Journal / venue'], r['Article Type'], r['Scopus'], r['Journal Quartile (SJR)'],
            '; '.join(r['_fac']), r['_status'], basis]
    for j, v in enumerate(vals, 1): q26.cell(row=i, column=j, value=v)
    if r['_status'] == 'NEW since v6':
        for j in range(1, 13): q26.cell(row=i, column=j).fill = NEWF
n26 = len(rows26); s0 = n26 + 4
q26.cell(row=s0 - 1, column=1, value='SUMMARY').font = BOLD
for j, h in enumerate(['Quarter','Works','Scopus (Y)','Q1-Q2','Journal articles (excl. preprints/abstracts/chapters)'], 1):
    c = q26.cell(row=s0, column=j + 1, value=h); c.fill = HF; c.font = HFont
for k, q in enumerate(['Q1','Q2','Q3','Q4','Undated'], start=1):
    rr = s0 + k; rg = f'$B$2:$B${n26+1}'
    q26.cell(row=rr, column=2, value=q)
    q26.cell(row=rr, column=3, value=f'=COUNTIF({rg},B{rr})')
    q26.cell(row=rr, column=4, value=f'=COUNTIFS({rg},B{rr},$H$2:$H${n26+1},"Y")')
    q26.cell(row=rr, column=5, value=f'=COUNTIFS({rg},B{rr},$I$2:$I${n26+1},"Q1*")+COUNTIFS({rg},B{rr},$I$2:$I${n26+1},"Q2*")')
    q26.cell(row=rr, column=6, value=f'=COUNTIFS({rg},B{rr},$G$2:$G${n26+1},"Original*")+COUNTIFS({rg},B{rr},$G$2:$G${n26+1},"Review*")+COUNTIFS({rg},B{rr},$G$2:$G${n26+1},"Short*")')
rr = s0 + 6
q26.cell(row=rr, column=2, value='2026 total').font = BOLD
for c in (3, 4, 5, 6): q26.cell(row=rr, column=c, value=f'=SUM({L(c)}{s0+1}:{L(c)}{rr-1})')
q26.cell(row=rr + 2, column=2, value=f'Quarter = calendar quarter of the earliest public date (online-first where stated). Searched up to {TODAY}; Q4 2026 may still grow as December papers are indexed.')

# ---------- Excluded ----------
header(exs, ['Year','Title','Journal / venue','DOI','Was credited to','Reason excluded'], [6,55,30,28,34,90])
for i, r in enumerate(EX, start=2):
    c = r['cr'] or {}
    vals = [r['gs'].get('gs_year') or ((c.get('issued') or [None])[0]), r['title'], c.get('container') or r['gs'].get('gs_venue'), c.get('DOI'), '; '.join(r['fac']), r['why']]
    for j, v in enumerate(vals, 1): exs.cell(row=i, column=j, value=v)

# ---------- Change Log ----------
header(chg, ['Pub #','Change type','Title','Faculty','Detail'], [7,24,55,36,90])
cr_ = 2
def lg(n_, typ, title, f, det):
    global cr_
    for j, v in enumerate([n_, typ, title, f, det], 1): chg.cell(row=cr_, column=j, value=v)
    cr_ += 1
for r in R:
    if r['_status'] == 'NEW since v6': lg(num[r['_key']], 'ADDED (new since v6)', r['Title'], '; '.join(r['_fac']), ' | '.join(r['_notes']) or 'Found on Google Scholar profile, Dec 2026')
for r in R:
    if r['_status'] != 'NEW since v6' and any(k in ' '.join(r['_notes']) for k in ('Published version', 'Scopus', 'replaces')):
        lg(num[r['_key']], 'UPDATED', r['Title'], '; '.join(r['_fac']), ' | '.join(r['_notes']))
for r in R:
    if r['Scopus'] == 'Y' and r['_status'] != 'NEW since v6' and any(v in (r['Journal / venue'] or '') for v in ('Biosaintifika', 'IOP Conference', 'Journal of Plant Biotechnology')):
        lg(num[r['_key']], 'SCOPUS FLAG CHANGED', r['Title'], '; '.join(r['_fac']), f"Now Scopus = Y per the October 2026 Scopus source list ({r['Scopus status']})")

# ---------- README ----------
nS = sum(r['Scopus'] == 'Y' for r in R)
lines = [
 ('CAFSD Research Inventory — All Departments (v7, rebuilt Dec 2026)', None), (None, None),
 ('Scope', 'College of Agriculture, Food and Sustainable Development, Mariano Marcos State University. All 76 faculty, 7 departments (Faculty Checklist, 2nd Sem A.Y. 2025-2026).'),
 ('Built', f'{TODAY}. Rebuilt from public sources after the v6 file was lost; applies every v6 correction, exclusion and attribution rule.'), (None, None),
 ('SHEETS', None),
 ('Publications', f'{N} works with bibliographic detail, indexing (Scopus, WoS, ACI), SJR quartile, article type, citations, faculty, and a "Status vs v6" column.'),
 ('2026 by Quarter', '2026 works by calendar quarter, with the date each was counted by.'),
 ('Change Log / Excluded', 'What is new or changed since v6, and every work left out with the reason.'),
 ('Citations by Year (+ Dept, Scopus split)', 'Citations per year traced through Semantic Scholar, plus the Google Scholar total and the untraceable remainder.'),
 ('Citing Articles / Citing by Yr - Scopus', 'Each traced citing paper with ITS OWN Scopus status (Oct 2026 list, coverage year checked).'),
 ('Faculty / Faculty-Publication Map / Department Summary', 'Per-person and per-department totals (live formulas).'), (None, None),
 ('SOURCES', None),
 ('Publications', 'Google Scholar profiles of the 18 profiled faculty (re-read Dec 2026); Crossref author and MMSU-affiliation sweeps for all 76 faculty; v6 records.'),
 ('Metadata', 'Crossref (DOI, dates, ISSN, volume/issue/pages); publisher pages for specific dates (see Data notes).'),
 ('Scopus', 'Official Scopus Source List, October 2026 (49,233 sources + serial conference proceedings), matched by ISSN (title only where no ISSN), with the work\'s year checked against coverage. v6 used the July 2026 list.'),
 ('Web of Science', 'Journal ISSN checked against a public mirror of Clarivate\'s Master Journal List (wos-journal.info). "No" = ISSN not found in WoS Core; "Unverified" = no ISSN to check. Abstracts/preprints shown as N/A.'),
 ('ACI', f'Live ASEAN Citation Index journal list (asean-cites.org, {len(json.load(open("aci_journals.json")))} journals incl. discontinued), matched by ISSN/name; discontinued journals not counted.'),
 ('Quartile (SJR)', 'Best SJR quartile of the journal from SCImago data via aggregator sites (scimagojr.com blocks automated access). Journal-level, latest year available.'),
 ('Citations', 'Google Scholar per-work totals (Dec 2026). Per-year counts and citing articles from Semantic Scholar + OpenCitations (COCI), deduplicated by DOI/title; citing venues checked against the Oct 2026 Scopus list. Scholar\'s per-article year histograms are no longer served to automated requests, so v6\'s Scholar-based yearly figures could not be reproduced exactly.'),
 (None, None),
 ('COLOUR KEY (Publications)', None), ('Green', 'New since v6.'), ('Yellow', 'Corrected/completed (see Data notes).'), ('Orange', 'Scopus status needs confirmation before official reporting.'),
 (None, None),
 ('LIMITS', None),
 ('Coverage', 'Faculty without a public Scholar profile are covered only where Crossref indexes their work by name; ask departments for their own lists to close this gap.'),
 ('Not official figures', 'Reconstructed from public sources. Spot-check anything used for accreditation or official reports against Scopus/WoS directly.'),
]
for i, (a, b) in enumerate(lines, start=1):
    readme.cell(row=i, column=1, value=a); readme.cell(row=i, column=2, value=b)
    if a and b is None: readme.cell(row=i, column=1).font = BOLD
readme.column_dimensions['A'].width = 40; readme.column_dimensions['B'].width = 140
readme.cell(row=1, column=1).font = Font(bold=True, size=14)
wb.calculation.fullCalcOnLoad = True
wb.save('CAFSD_College_Research_Consolidated_v7_raw.xlsx')
json.dump({'N': N, 'scopus': nS, 'citing': nca, 'n26': n26, 'new': sum(r['_status'] == 'NEW since v6' for r in R)}, open('v7_summary.json', 'w'))
print('saved', N, 'works;', nca, 'citing;', n26, '2026;', 'new', sum(r['_status'] == 'NEW since v6' for r in R))
