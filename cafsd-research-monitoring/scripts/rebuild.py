import json, re, unicodedata, difflib, urllib.request, urllib.parse, time
from collections import OrderedDict

W = json.load(open('works.json'))
E = json.load(open('cr_enrich.json'))
GS = json.load(open('gs_profiles.json'))
FAC = json.load(open('faculty.json'))
FACDEPT = dict((n, d) for n, d in FAC)
S = json.load(open('scopus_oct2026.json'))
WOS = json.load(open('wos_lookup.json')) if __import__('os').path.exists('wos_lookup.json') else {}
ACI = json.load(open('aci_hits.json')) if __import__('os').path.exists('aci_hits.json') else {}
MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
norm = lambda s: re.sub(r'[^a-z0-9]', '', re.sub('<[^>]+>', '', s or '').lower())
def asc(s): return unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode()

def crget(doi):
    for _ in range(4):
        try: return json.load(urllib.request.urlopen("https://api.crossref.org/works/" + urllib.parse.quote(doi) + "?mailto=research@mmsu.edu.ph", timeout=60))['message']
        except Exception: time.sleep(3)
def crrec(m):
    dp = lambda k: (m.get(k) or {}).get('date-parts', [[None]])[0]
    issn = {x['type']: x['value'] for x in m.get('issn-type', [])}
    return {'DOI': m['DOI'], 'title': re.sub('<[^>]+>', '', ' '.join((m.get('title') or [''])[0].split())), 'container': (m.get('container-title') or [None])[0],
            'publisher': m.get('publisher'), 'issn_p': issn.get('print'), 'issn_e': issn.get('electronic'), 'isbn': m.get('ISBN'), 'volume': m.get('volume'),
            'issue': m.get('issue'), 'page': m.get('page') or m.get('article-number'), 'type': m.get('type'), 'online': dp('published-online'),
            'print': dp('published-print'), 'issued': dp('issued'), 'url': m.get('URL'), 'cr_cites': m.get('is-referenced-by-count'),
            'authors': [[a.get('family'), a.get('given'), [x.get('name') for x in a.get('affiliation', [])]] for a in m.get('author', [])],
            'abstract': ' '.join(re.sub('<[^>]+>', ' ', m.get('abstract') or '').split())[:3000]}

# ---------------- Scopus index ----------------
SBY = {}
for r in S:
    for k in ('issn', 'eissn'):
        if r[k]: SBY.setdefault(r[k], []).append(r)
STITLE = {}
for r in S: STITLE.setdefault(norm(r['title']), []).append(r)
def scopus_check(issns, venue, year):
    recs = []
    for i in issns:
        if i: recs += SBY.get(i.replace('-', '').upper().zfill(8), [])
    how = 'ISSN'
    if not recs and venue:
        cand = STITLE.get(norm(venue), [])
        if len(cand) == 1: recs = cand; how = 'title'
    if not recs: return 'N', 'Not in Scopus source list (Oct 2026)', None
    r = recs[0]
    try: y = int(year)
    except Exception: y = None
    rng = r['ranges']
    if y is None:
        return 'Y' if r['active'] in ('Active', 'Conf') else 'N', f"{r['title']} - in Scopus ({r['coverage']}); year unknown", r
    ok = any(a <= y <= b for a, b in rng) or (rng and y > max(b for a, b in rng) and r['active'] == 'Active' and max(b for a, b in rng) >= 2025)
    if ok: return 'Y', f"Covered by Scopus: {r['title']} ({r['coverage']}) [match by {how}]", r
    return 'N', f"{r['title']} is in Scopus but coverage {r['coverage']} does not include {y}", r

# ---------------- faculty matching ----------------
F = []
for n, d in FAC:
    fam, giv = [x.strip() for x in n.split(',', 1)]
    F.append((n, asc(fam).lower(), asc(giv).lower()))
SPECIAL = {'Icalia, Peter James C.': ['icalia', 'gann', 'icalia-gann', 'icalia gann'], 'Gonzales, Arlene L.': ['gonzales', 'lu-gonzales'],
           'Gregorio-Balbas, Micah Benize G.': ['gregorio-balbas']}
def match_full(fam, giv):
    """Crossref-style author (family, given)."""
    fam = asc(fam or '').lower().strip(); giv = asc(giv or '').lower().strip()
    if not fam and giv:  # some records put everything in given
        parts = giv.split(); fam = parts[-1] if parts else ''
    hits = []
    for n, ff, gg in F:
        keys = SPECIAL.get(n, [ff])
        fam_ok = fam in keys or ff in fam.replace(',', ' ').split() or (n.startswith('Icalia') and 'icalia' in fam + ' ' + giv)
        if n.startswith('Gonzales') and 'lu-gonzales' in fam: fam_ok = True
        if not fam_ok: continue
        gfirst = gg.split()[0] if gg else ''
        if n.startswith('Icalia'):
            if 'peter' in giv or giv.startswith('p'): hits.append(n)
            continue
        if n.startswith('Balbas,') and (fam == 'gregorio-balbas' or giv.startswith('m')): continue
        if n.startswith('Gregorio-Balbas') or (ff == 'balbas' and giv.startswith('m')):
            if giv.startswith('m') or fam == 'gregorio-balbas': hits.append('Gregorio-Balbas, Micah Benize G.')
            continue
        if giv and (giv.split()[0] == gfirst or giv[0] == gfirst[0]): hits.append(n)
    return hits
def match_initials(token):
    """Scholar-style 'RJG Rosales' / 'JI Rosario' / 'PJ Icalia-Gann'."""
    t = asc(token).strip().strip('.').replace('…', '')
    if not t: return []
    parts = t.split()
    if len(parts) < 2: return []
    fam = ' '.join(parts[1:]).lower(); ini = parts[0].lower()
    if parts[0].isupper() is False and len(parts[0]) > 3:  # full given name form e.g. "Peter James Icalia Gann"
        return match_full(parts[-1], ' '.join(parts[:-1]))
    hits = []
    for n, ff, gg in F:
        keys = SPECIAL.get(n, [ff])
        if fam in keys or fam == ff or (n.startswith('Icalia') and 'icalia' in fam):
            gin = ''.join(w[0] for w in gg.replace('.', ' ').split() if w)
            if n.startswith('Icalia'):
                if ini.startswith('p'): hits.append(n)
            elif n.startswith('Balbas,'):
                if ini.startswith('c'): hits.append(n)
                elif ini.startswith('m'): hits.append('Gregorio-Balbas, Micah Benize G.')
            elif ini and gin and ini[0] == gin[0]:
                hits.append(n)
    return hits

# ---------------- assemble work list ----------------
recs = OrderedDict()
for w in W:
    e = E.get(w['id'])
    recs[w['id']] = {'id': w['id'], 'title': w['title'].rstrip('…').strip(), 'gs': w, 'cr': e, 'notes': [], 'fac': set(w['profiles']) | set(w.get('fixed_fac', [])),
                     'over': {}}
def addnew(key, doi, fac, note):
    m = crget(doi); c = crrec(m)
    recs[key] = {'id': key, 'title': c['title'], 'gs': {'gs_venue': '', 'gs_year': '', 'gs_authors': '', 'gs_cites': 0, 'profiles': [], 'variants': []},
                 'cr': c, 'notes': [note], 'fac': set(fac), 'over': {}}
addnew('L1', '10.37745/gjar.2013/vol13n17191', ['Lidora, Sheena Marie Joy P.'], 'Found via Crossref author sweep (Dec 2026); no Scholar profile')
addnew('L2', '10.51193/ijaer.2026.12219', ['Felix, Triel Martin'], 'Found via Crossref author sweep (Dec 2026); no Scholar profile')
addnew('L3', '10.66133/sc77ed27', ['Pastor, Floramante C.'], 'Found via Crossref author sweep (Dec 2026); MMSU S&T Journal')

def find(sub):
    s = norm(sub)
    out = [k for k, r in recs.items() if s in norm(r['title'])]
    if len(out) != 1: raise SystemExit(f'find({sub!r}) -> {len(out)} {[recs[k]["title"][:50] for k in out]}')
    return out[0]

EXCL = []
def exclude(key, why):
    r = recs.pop(key); r['why'] = why; EXCL.append(r)
def merge(keep, drop, why):
    k, d = recs[keep], recs[drop]
    k['fac'] |= d['fac']; k['gs']['gs_cites'] = max(k['gs']['gs_cites'], d['gs']['gs_cites'])
    alt = (d['cr'] or {}).get('DOI')
    if alt: k['over'].setdefault('Other IDs', []).append(alt)
    k['notes'].append(f'Merged duplicate/earlier version: "{d["title"][:70]}" ({why})')
    exclude(drop, f'Merged into "{k["title"][:70]}" - {why}')
def setcr(key, doi, note):
    recs[key]['cr'] = crrec(crget(doi)); recs[key]['notes'].append(note)

# merge Scholar variants that resolve to the same DOI
bydoi = {}
for k in list(recs):
    d = ((recs[k]['cr'] or {}).get('DOI') or '').lower()
    if not d: continue
    if d in bydoi:
        keep = bydoi[d]
        if len(recs[k]['gs'].get('gs_venue') or '') > len(recs[keep]['gs'].get('gs_venue') or ''): keep, k = k, keep; bydoi[d] = keep
        merge(keep, k, 'two Google Scholar entries for the same DOI')
    else: bydoi[d] = k

# exclusions & merges (v6 rules)
exclude(find('drip irrigation paradox'), 'NOT AUTHORED: J.I. Jimenez is listed by Frontiers as a REVIEWER, not an author; Google Scholar mis-assigned it to his profile')
exclude(find('multi-scale geospatial assessment of water reuse'), 'NOT AUTHORED: J.I. Jimenez is listed by Frontiers as a REVIEWER, not an author; Google Scholar mis-assigned it to his profile')
exclude(find('optimization of ubi'), 'Undergraduate thesis (UPLB repository), not a publication')
exclude(find('engineered rice with reduced vacuolar'), 'US patent application (App. 19/151,575, 2026) - counts toward IP/patent indicators (e.g. PREXC 3.1.9), not a publication')
recs[find('carbohydrate hydrolytic activity, antimicrobial resistance')]['notes'].append('bioRxiv preprint (10.1101/2024.03.31.587454) of this article is counted here once, not separately')
recs[find('phenotypic and genomic analysis of a probiogel')]['notes'].append('Preprints.org preprint (v2 2025; v1 2024 "Phenotypic and Genomic Evaluation of ProbioGel" no longer on Scholar profile) - counted once')
merge(find('hydropriming normal and hydrogenrich water as a technique'), [k for k, r in recs.items() if norm(r['title']) == norm('Hydropriming (Normal and Hydrogen-Rich Water)')][0], 'same book chapter listed twice on Scholar')

# publication replacements / forced DOIs
QI = find('quantified impact of projected climate change')
JP = [it for it in json.load(open('cr_aff_q4.json')) if 'quantified impact of projected climate' in it['title'][0].lower()]
if JP:
    setcr(QI, JP[0]['DOI'], 'Published version (Frontiers in Earth Science, Oct 2026) replaces the 2025 Research Square preprint')
    recs[QI]['over']['Other IDs'] = ['preprint doi:10.21203/rs.3.rs-6333077/v1']
setcr(find('genotypedependent and heatinduced grain chalkiness'), '10.1002/pei3.10054', 'Published version DOI (Plant-Environment Interactions 2(4):165-176); Authorea preprint DOI not used')

# field overrides (v6)
def ov(sub, note=None, **kw):
    k = find(sub); recs[k]['over'].update(kw)
    if note: recs[k]['notes'].append(note)
    return k
ov('blending traditional and digital media', 'Venue/volume/pages from Google Scholar record; no DOI', **{'Journal / venue': 'Philippine Journal of Veterinary and Animal Sciences', 'Volume': '51', 'Issue': '2', 'Pages': '48-58', 'ISSN (print)': '2094-8271', 'ISSN (electronic)': '2619-7731', 'Item type': 'journal-article', 'Year': 2026})
LIB = ov('growth of cabbage brassica oleraceae capitata group microgreens', 'Listed journal "Liberte" is a Canadian literary magazine in Scopus; a 2026 agriculture paper cannot be in it - Scopus status UNVERIFIED',
         **{'Journal / venue': 'Liberte (as listed by author)', 'Volume': '14', 'Issue': '1', 'Pages': '266-271', 'Year': 2026, '_scopus': ('Unverified', 'UNVERIFIED - the Scopus "Liberte" (ISSN 0024-2020) is a Canadian French-language literary magazine; confirm the real venue/ISSN before counting as Scopus.')})
ov('pulp and seed production of papaya', 'Venue from Google Scholar record; no DOI', **{'Journal / venue': 'Tropical Agroecosystems', 'Volume': '7', 'Issue': '1', 'Pages': '6-9', 'Year': 2026, 'Item type': 'journal-article',
   '_scopus': ('N', 'Not in Scopus (not the Scopus-indexed "Tropical and Subtropical Agroecosystems")')})
ov('a gisbased site suitability assessment system', 'Publication date from journal page', **{'_date': '2026-04-27'})
ov('gibberellic acid and calcium chloride', 'Date = SciELO "publication in this collection"', **{'_date': '2026-03-30'})
ov('natural amylase expression enhances starch', 'Advance online 2026-03-04 (J-STAGE); issue released 2026-06-03', **{'_date': '2026-03-04'})
ov('formulation and performance of edible biopolymer pouches', 'First published online 2025-11-03; issue year 2026 (vol 4 iss 1)', **{'_date': '2026-01', 'Year': 2026})
ov('characterization of three philippine heterorhabditis', 'Venue from Scholar record (Philippine Entomologist)', **{'Journal / venue': 'The Philippine Entomologist', 'Volume': '36', 'Issue': '1', 'Pages': '25-43'})
ov('ultravioletb induced flavonoid production', 'Venue resolved via UPLB repository record ((c)2017; repository citation says 2021 - check)',
   **{'Journal / venue': 'Journal of the International Society for Southeast Asian Agricultural Sciences', 'Pages': '146-157', 'ISSN (print)': '0859-3132', 'Year': 2017})
ov("farmers attitudes and level of knowledge on organic farming", 'Venue from Scholar (ISOFAR proceedings PDF)', **{'Journal / venue': 'Organic is Life - 3rd ISOFAR Scientific Conference Proceedings, Vol. 2', 'Item type': 'proceedings-article', 'Year': 2011})
ov('assessment of ipm package for the control of mango twig borer', 'Year inferred from volume (Phil. Entomologist vol 28 = 2014)', **{'Year': 2014, 'Journal / venue': 'The Philippine Entomologist', 'Volume': '28', 'Issue': '2'})
for s in ['increasing farmers productivity and income through the villagelevel ipm', 'women vegetable producers of abra prepare']:
    ov(s, 'Year inferred from volume (Phil. Entomologist vol 26 = 2012)', **{'Year': 2012, 'Journal / venue': 'Philippine Entomologist', 'Volume': '26', 'Issue': '2'})
for s in ['targeted mutagenesis of vppase gene reduces grain chalkiness', 'biochemical and gene expression analyses reveal the importance of udpglucose']:
    ov(s, 'Plant and Animal Genome Conference PAG 31, Jan 12-17 2024', **{'Year': 2024, '_date': '2024-01', 'Item type': 'conference-abstract'})
for s in ['deletion in the gata promoter element', 'targeted mutagenesis of vacuolar h translocating pyrophosphatase vppase promoter', 'comprehensive analysis and regulation of starch biosynthesis']:
    ov(s, 'Meeting abstract in the journal supplement (In Vitro Biology Meeting) - venue is Scopus-indexed but supplement abstracts are normally not counted as Scopus research outputs',
       **{'Issue': 'Suppl. 1', 'Item type': 'conference-abstract', '_scopus': ('N', 'Meeting abstract in Scopus journal supplement - not counted as Scopus research output')})
ov('2022 in vitro biology meeting abstract issue', 'Whole meeting-abstract issue; not a research article', **{'Item type': 'conference-abstract', '_scopus': ('N', 'Meeting-abstract issue - not counted as Scopus research output')})
for s in ['promising pigeonpea cajanus cajan l genotypes in ilocos', 'effect of sodium chloride on proline accumulation', 'desmanthus as hedgerows', 'intercropping desmanthus virgatus']:
    ov(s, 'PJCS Supplement 1 = Crop Science Society of the Philippines meeting abstracts', **{'Issue': 'Suppl. 1', 'Item type': 'conference-abstract'})
merge(find("'MMSU Gold', a new 'Carabao'"), find('MMSU Gold, a new mango variety'), "same variety paper; Rosario's Scholar entry dated 1999, journal record 2002")
MG = ov("'MMSU Gold', a new 'Carabao'",'Author is "GS Pascua" (not Glisten Faith S. Pascua); J.I. Rosario is the CAFSD co-author', **{'Journal / venue': 'Philippine Agricultural Scientist', 'Year': 2002})
recs[MG]['fac'] = {'Rosario, Joselito I.'}; recs[MG]['lock_fac'] = True
ov('productivity and nutrient use efficiency of', 'Title truncated in all public sources (Scholar/academia.edu); venue unknown')
ov('determination of promising peanut lines', 'Book-chapter republication of the 2019 J. Food Sci. Eng. paper "Promising peanut lines in Northeastern Philippines" - count once')
ov('geospatial governance for sustainable water resources', 'Journal lists J.I. Jimenez under IIT-Roorkee/AIT (doctoral affiliation), not MMSU')
ov('application of vesicular arbuscular mycorrhiza', 'Crossref labels this a "Short Notes" article', **{'_atype': 'Short Communication'})
for s in ['aquatic plants for blue protein', 'transforming plantbased alternatives by harnessing precision fermentation', 'effect of ambient storage on physicochemical properties of some fruit vegetables']:
    ov(s, None, **{'_atype': 'Review Article'})
ov('integrative approaches in microbial fermentation', None, **{'_atype': 'Review Article (probable - verify)'})

json.dump({'recs': {k: dict(v, fac=sorted(v['fac'])) for k, v in recs.items()}, 'excl': [dict(r, fac=sorted(r['fac'])) for r in EXCL]}, open('stage1.json', 'w'), default=str, indent=0)
print('works', len(recs), 'excluded', len(EXCL))
