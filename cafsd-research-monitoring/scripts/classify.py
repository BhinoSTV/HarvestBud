import json, re, html
src = open('rebuild.py').read()
exec(src.split('# ---------------- assemble work list')[0])
ST = json.load(open('stage1.json'))
WOS = json.load(open('wos_lookup.json'))
ACIJ = json.load(open('aci_journals.json'))
ACI_BY = {}
for j in ACIJ:
    for k in ('issn', 'eissn'):
        v = (j.get(k) or '').replace('-', '').upper()
        if len(v) == 8: ACI_BY.setdefault(v, j)
    for nm in (j.get('name_eng'), j.get('cur_name'), j.get('prev_name')):
        if nm: ACI_BY.setdefault('T:' + norm(nm), j)

QMAP = {
 'agriculture':'Q1','agricultureswitzerland':'Q1','australianjournalofcropscience':'Q3','basrahjournalofagriculturalsciences':'Q3','cropresearch':'Q3',
 'earthscienceinformatics':'Q2','environmentandnaturalresourcesjournal':'Q3','europeanjournalofagronomy':'Q1','frontiersinsoilscience':'Q1','frontiersinwater':'Q1',
 'invitrocellularanddevelopmentalbiologyanimal':'Q2','journalofengineeringandtechnologyforindustrialapplications':'Q4',
 'idesia':'Q4','idesiaarica':'Q4','internationaljournalofgeoinformatics':'Q4','journalofappliedhorticulture':'Q4','journalofglobalinnovationsinagriculturalsciences':'Q3',
 'journalofpureandappliedmicrobiology':'Q3','journalofseedscience':'Q2','journalofthescienceoffoodandagriculture':'Q1','microbiologyresourceannouncements':'Q3',
 'mindanaojournalofscienceandtechnology':'Q4','philippineagriculturalscientist':'Q4','theephilippineagriculturalscientist':'Q4','plantgrowthregulation':'Q2','plantproductionscience':'Q1',
 'plantsciencetoday':'Q3','plantenvironmentinteractions':'Q2','resources':'Q1','soilandtillageresearch':'Q1',
 'springerproceedingsinearthandenvironmentalsciences':'Not ranked (proceedings)','sustainablefoodtechnology':'Q1','europeanjournalofdevelopmentresearch':'Q1',
 'theeuropeanjournalofdevelopmentresearch':'Q1','horticulturejournal':'Q2','thehorticulturejournal':'Q2','journalofgeneralandappliedmicrobiology':'Q3',
 'thejournalofgeneralandappliedmicrobiology':'Q3','openbiotechnologyjournal':'Not found (SJR 0.29)','theopenbiotechnologyjournal':'Not found (SJR 0.29)','openmicrobiologyjournal':'Q3',
 'theopenmicrobiologyjournal':'Q3','plantjournal':'Q1','theplantjournal':'Q1','tropicalagriculture':'Q4','water':'Q1','waterswitzerland':'Q1','worldsustainabilityseries':'Q3',
 'genes':'Q2','foodbioscience':'Q1','indonesianjournalofpharmacy':'Q3','journalofplantbiotechnology':'Q3 (2025; Q4 in 2024)',
 'journaloftheinternationalsocietyforsoutheastasianagriculturalsciences':'Q4','journalofagricultureandfoodresearch':'Q1',
 'frontiersinearthscience':'Q2','biosaintifika':'Q4','biosaintifikajournalofbiologyandbiologyeducation':'Q4',
 'iopconferenceseriesearthandenvironmentalscience':'Not ranked (proceedings)','aseanjournalofscientificandtechnologicalreports':'Q4','annalsoftropicalresearch':'Q4',
}
def month_of(dp): return MON[dp[1]-1] if dp and len(dp) > 1 and dp[1] else None
def best_date(c):
    cands = [c.get(k) for k in ('online', 'print', 'issued') if c.get(k) and c.get(k)[0]]
    withm = [d for d in cands if len(d) > 1 and d[1]]
    if withm: return sorted(withm)[0]
    return cands[0] if cands else None
def parse_gs_venue(v):
    v = re.sub(r',?\s*\d{4}$', '', v or '').strip()
    v = re.split(r'\s+\d+\s*\(|\s+\d+,|,\s*\d', v)[0].strip(' ,.')
    return v.replace('…', '').strip()

def at_pre_abs(rec, it):
    t = rec['Title'].lower(); v = (rec['Journal / venue'] or '').lower()
    return it in ('conference-abstract', 'posted-content') or 'preprint' in v or 'biorxiv' in v or 'abstract issue' in t or 'meeting' in v or 'genome conference' in v or 'lpsc' in v
V6ADD = [
 ('gibberellic acid and calcium chloride', ['Bangayan, John Marlo M.','Pascua, Glisten Faith S.','Pungtilan, Aira Lilac I.']),
 ('growth of cabbage brassica oleraceae', ['Gregorio-Balbas, Micah Benize G.','Pungtilan, Aira Lilac I.','Balbas, Christian Butch Andrew A.']),
 ('hormonal and hydropriming methods', ['Balbas, Christian Butch Andrew A.','Pascua, Glisten Faith S.','Gregorio-Balbas, Micah Benize G.']),
 ('impact of gamma irradiation doses', ['Gregorio-Balbas, Micah Benize G.']),
 ('improved germination seedling length and vigor index in eggplant', ['Pungtilan, Aira Lilac I.']),
 ('influence of fermented sargassum', ['Bangayan, John Marlo M.','Pascua, Glisten Faith S.','Pungtilan, Aira Lilac I.']),
 ('influence of light emitting diodes as alternative lighting', ['Gregorio-Balbas, Micah Benize G.','Pungtilan, Aira Lilac I.']),
 ('influence of seed priming agents on germination', ['Bangayan, John Marlo M.','Gregorio-Balbas, Micah Benize G.','Pascua, Glisten Faith S.','Pungtilan, Aira Lilac I.']),
 ('pulp and seed production of papaya', ['Pascua, Glisten Faith S.']),
 ('postharvest maturation with different fruit maturity', ['Balbas, Christian Butch Andrew A.','Gregorio-Balbas, Micah Benize G.','Pascua, Glisten Faith S.','Pungtilan, Aira Lilac I.']),
 ('bulb maturity and storage effect', ['Pascua, Glisten Faith S.','Gregorio-Balbas, Micah Benize G.']),
 ('carbonized rice hull and vermiculite', ['Balbas, Christian Butch Andrew A.','Gregorio-Balbas, Micah Benize G.','Pungtilan, Aira Lilac I.','Rosales, Raymund Julius G.']),
 ('effect of seed priming in squash', ['Gregorio-Balbas, Micah Benize G.','Pascua, Glisten Faith S.']),
 ('effect of substrates on fresh biomass of radish', ['Gregorio-Balbas, Micah Benize G.']),
 ('fruit storage of bitter gourd', ['Pascua, Glisten Faith S.','Rosales, Raymund Julius G.','Balbas, Christian Butch Andrew A.','Gregorio-Balbas, Micah Benize G.']),
 ('fruit maturity and storage affected the germination', ['Gregorio-Balbas, Micah Benize G.','Pascua, Glisten Faith S.']),
 ('improving the seedling vigor and seedling performance of glutinous corn', ['Pascua, Glisten Faith S.']),
 ('influence of planting distances boron application', ['Jimenez, Julius I.','Bernabe, Jocelyn A.']),
 ('utilization of locally available substrates', ['Gregorio-Balbas, Micah Benize G.','Pungtilan, Aira Lilac I.']),
]
out = []
for k, r in ST['recs'].items():
    c = r['cr'] or {}; g = r['gs']; o = r['over']; notes = list(r['notes'])
    rec = {'_key': k, 'Title': ' '.join(re.sub(r'<[^>]+>', '', html.unescape(c.get('title') or r['title'])).split())}
    # date
    dp = best_date(c) if c else None
    y = o.get('Year') or (dp[0] if dp else None) or (int(g['gs_year']) if str(g.get('gs_year', '')).isdigit() else None)
    if c and dp and g.get('gs_year') and str(dp[0]) != str(g['gs_year']) and not o.get('Year'):
        notes.append(f"Scholar lists {g['gs_year']}; Crossref/publisher date {dp[0]} used")
    rec['Year'] = y
    if o.get('_date'):
        pd = o['_date']; rec['Publication date'] = pd
        mm = re.match(r'\d{4}-(\d{2})', pd); rec['Month'] = MON[int(mm.group(1))-1] if mm else None
    elif dp and o.get('Year') in (None, dp[0]):
        rec['Month'] = month_of(dp); rec['Publication date'] = '-'.join([str(dp[0])] + [f'{p:02d}' for p in dp[1:] if p])
    else:
        rec['Month'] = None; rec['Publication date'] = str(y) if y else None
    rec['Journal / venue'] = o.get('Journal / venue') or c.get('container') or parse_gs_venue(g.get('gs_venue')) or None
    rec['Publisher'] = html.unescape(c.get('publisher') or '') or None
    VI = {'philippineagriculturalscientist':'0031-7454','tropicalagriculture':'0041-3216','australianjournalofcropscience':'1835-2693',
          'philippinejournalofcropsciencephilippines':'0115-463X','philippinejournalofveterinaryandanimalsciences':'2094-8271',
          'philippineentomologist':'0048-3753','thephilippineentomologist':'0048-3753','invitrocellulardevelopmentalbiologyanimal':'1071-2690',
          'ecologyenvironmentandconservation':'0971-765X'}
    vv = rec['Journal / venue'] or ''
    vv = html.unescape(vv).replace('Ecology, Environment & Conservation (0971-765X)', 'Ecology, Environment and Conservation')
    if vv.isupper(): vv = vv.title().replace('&', '&')
    rec['Journal / venue'] = vv or None
    rec['ISSN (print)'] = o.get('ISSN (print)') or c.get('issn_p') or (None if (c.get('issn_e')) else VI.get(norm(vv)))
    rec['ISSN (electronic)'] = o.get('ISSN (electronic)') or c.get('issn_e')
    rec['ISBN'] = '; '.join(c.get('isbn') or []) or None
    for f, ck in [('Volume', 'volume'), ('Issue', 'issue'), ('Pages', 'page'), ('Item type', 'type')]:
        rec[f] = o.get(f) or c.get(ck)
    if not rec['Volume'] and g.get('gs_venue'):
        m = re.search(r'\s(\d+)\s*\(([^)]+)\),\s*([\w\-–]+)', g['gs_venue'])
        if m: rec['Volume'], rec['Issue'], rec['Pages'] = m.group(1), m.group(2), m.group(3)
    if (c.get('DOI') or '').startswith('10.21203/') and not rec['Journal / venue']: rec['Journal / venue'] = 'Research Square (preprint)'
    if not rec['Journal / venue']: notes.append('Venue not given in any public record (Scholar/Crossref)')
    rec['DOI'] = c.get('DOI'); rec['URL'] = c.get('url') or (f"https://doi.org/{c['DOI']}" if c.get('DOI') else None)
    rec['Other IDs'] = '; '.join(o.get('Other IDs', [])) or None
    # faculty
    fac = set(r['fac'])
    if not r.get('lock_fac'):
        for a in c.get('authors', []):
            fac |= set(match_full(a[0], a[1]))
        for tok in (g.get('gs_authors') or '').split(','):
            fac |= set(match_initials(tok))
        for key, people in V6ADD:
            if norm(key) in norm(rec['Title']): fac |= set(people)
    added = sorted(fac - set(r['fac']))
    if added and g.get('profiles'):
        notes.append('CAFSD co-author(s) credited from author list: ' + '; '.join(a.split(',')[0] for a in added))
    rec['_fac'] = sorted(fac, key=lambda n: [x[0] for x in FAC].index(n))
    prof = g.get('profiles') or []
    rec['Department'] = FACDEPT[prof[0]] if prof else (FACDEPT[rec['_fac'][0]] if rec['_fac'] else None)
    # Scopus
    it = rec['Item type'] or ''
    if '_scopus' in o:
        rec['Scopus'], rec['Scopus status'] = o['_scopus']
    elif it == 'posted-content' or 'preprint' in (rec['Journal / venue'] or '').lower() or 'biorxiv' in (rec['Journal / venue'] or '').lower():
        rec['Scopus'], rec['Scopus status'] = 'N', 'Preprint - not a Scopus publication'
    elif it == 'conference-abstract':
        rec['Scopus'], rec['Scopus status'] = 'N', 'Conference abstract'
    else:
        s, st, srec = scopus_check([rec['ISSN (print)'], rec['ISSN (electronic)']], rec['Journal / venue'], y)
        if it in ('book-chapter', 'book') and not (rec['ISSN (print)'] or rec['ISSN (electronic)']):
            s, st = 'N', 'Book chapter without a Scopus-indexed series ISSN'
        rec['Scopus'], rec['Scopus status'] = s, st
        rec['_scopus_title'] = srec['title'] if srec else None
    # quartile
    qkey = norm(rec.get('_scopus_title') or rec['Journal / venue'] or '')
    if rec['Scopus'] == 'Y':
        rec['Journal Quartile (SJR)'] = QMAP.get(qkey, QMAP.get(norm(rec['Journal / venue'] or ''), 'Not found'))
    elif rec['Scopus'] == 'Unverified':
        rec['Journal Quartile (SJR)'] = 'n/a (Scopus unverified)'
    else:
        rec['Journal Quartile (SJR)'] = 'N/A (non-Scopus)'
    # WOS
    wv = None
    for i in (rec['ISSN (print)'], rec['ISSN (electronic)']):
        if i and WOS.get(i): wv = WOS[i]; break
    if wv and wv['indexes']:
        rec['WOS'] = 'Yes (' + '/'.join(wv['indexes']) + ')'
        rec['WOS evidence'] = f"WoS MJL mirror (wos-journal.info id {wv['jid']}), checked Dec 2026"
    elif rec['ISSN (print)'] or rec['ISSN (electronic)']:
        rec['WOS'] = 'No'; rec['WOS evidence'] = 'ISSN not found in WoS Core (MJL mirror), Dec 2026'
    else:
        rec['WOS'] = 'Unverified'; rec['WOS evidence'] = 'No ISSN to check'
    # ACI
    aj = None
    for i in (rec['ISSN (print)'], rec['ISSN (electronic)']):
        if i: aj = aj or ACI_BY.get(i.replace('-', '').upper())
    aj = aj or ACI_BY.get('T:' + norm(rec['Journal / venue'] or ''))
    if aj:
        disc = aj.get('is_aci_discontinue') == '1' or aj.get('status') in ('inactive', 'ceased')
        rec['ACI'] = 'N' if disc else 'Y'
        rec['ACI journal'] = aj['name_eng'] + (' (ACI-discontinued/inactive)' if disc else '')
    else:
        rec['ACI'] = 'N'; rec['ACI journal'] = None
    if at_pre_abs(rec, it):
        rec['WOS'], rec['WOS evidence'] = 'N/A', 'Abstract/preprint - not an indexed research output'
        if rec['ACI'] == 'Y': rec['ACI'] = 'N'; rec['ACI journal'] = (rec['ACI journal'] or '') + ' (abstract - not counted)'
    rec['Non-indexed'] = 'N' if (rec['Scopus'] == 'Y' or rec['WOS'].startswith('Yes') or rec['ACI'] == 'Y') else 'Y'
    # article type
    t = rec['Title'].lower(); v = (rec['Journal / venue'] or '').lower()
    if o.get('_atype'): at = o['_atype']
    elif it == 'book-chapter': at = 'Book Chapter'
    elif it == 'posted-content' or 'preprint' in v or 'biorxiv' in v or 'ssrn' in v: at = 'Preprint'
    elif it == 'conference-abstract' or 'abstract issue' in t or 'meeting' in v or 'lpsc' in v or 'genome conference' in v: at = 'Conference Abstract'
    elif it == 'proceedings-article' or 'conference' in v or 'proceedings' in v or 'proc.' in v: at = 'Conference Paper'
    elif 'review' in t or re.search(r'\b(this|the present) (mini-?)?review\b', c.get('abstract') or '', re.I): at = 'Review Article'
    elif 'draft genome sequence' in t or 'short note' in t: at = 'Short Communication'
    elif 'seed priming - a sustainable' in v or 'seed priming-a sustainable' in v: at = 'Book Chapter'
    else: at = 'Original Research Article'
    rec['Article Type'] = at
    rec['GS citations'] = g.get('gs_cites') or 0
    rec['Crossref citations'] = c.get('cr_cites')
    rec['_notes'] = notes
    rec['_new'] = k.startswith('L') or False
    rec['_gs'] = {'venue': g.get('gs_venue'), 'authors': g.get('gs_authors'), 'year': g.get('gs_year'), 'profiles': prof}
    out.append(rec)
json.dump(out, open('stage2.json', 'w'), default=str, indent=0)
from collections import Counter
print(len(out), Counter(r['Scopus'] for r in out), Counter(r['Journal Quartile (SJR)'] for r in out))
print(Counter(r['Article Type'] for r in out))
print('WOS', Counter(r['WOS'] for r in out), 'ACI', Counter(r['ACI'] for r in out))
print('no fac', [r['Title'][:40] for r in out if not r['_fac']])
