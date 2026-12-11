import json, re, sys
from xml.sax.saxutils import escape

D = json.load(open('meta.json'))
M = D['meta']; CIT = D['cit']; CDOI = D['cited_doi']
SELF = json.load(open('/home/user/HarvestBud/cafsd-research-monitoring/data/selfcite_q3.json'))
x = open('un/word/document.xml', encoding='utf-8').read()

MON = ['', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
def fdate(d):
    if not d: return None
    p = d.split('-')
    if len(p) == 3: return f'{MON[int(p[1])]} {int(p[2])}, {p[0]}'
    if len(p) == 2: return f'{MON[int(p[1])]} {p[0]}'
    return p[0]

def initials(name):
    name = ' '.join(name.split())
    if not name: return None
    parts = name.split(' ')
    fam = parts[-1]; giv = parts[:-1]
    # keep multi-word family names that are hyphenated; handle "Icalia Gann"
    if len(giv) >= 1 and giv[-1] in ('Icalia',): fam = giv.pop() + ' ' + fam
    ini = ''.join(g[0] for g in giv if g and g[0].isalpha())
    return (ini + ' ' + fam).strip()

def alist(names, maxn=None):
    n = [initials(a) for a in names if a and a.strip()]
    n = [a for a in n if a]
    if maxn and len(n) > maxn: return ', '.join(n[:maxn]) + ' et al.'
    return ', '.join(n)

def ja(m):
    """journal citation string"""
    s = m['journal']
    vi = ''
    if m['volume']: vi += f" {m['volume']}"
    if m['issue']: vi += f"({m['issue']})"
    if m['page']: vi += f": {m['page']}"
    return (s + vi).strip()

# ---------- row builder (template = first data row of the publications table) ----------
i2 = x.find('RESEARCH PUBLICATIONS'); t1s = x.find('<w:tbl>', i2); t1e = x.find('</w:tbl>', t1s) + 8
T1 = x[t1s:t1e]
rows1 = re.findall(r'<w:tr[ >].*?</w:tr>', T1, re.S)
TPL = rows1[1]
cells_tpl = re.findall(r'<w:tc>.*?</w:tc>', TPL, re.S)
tr_open = TPL[:TPL.find('<w:tc>')]
BLACK = '<w:color w:val="000000"/>'

def cell(tpl, text, bold_first=False):
    tpl = re.sub(r' w14:paraId="[^"]*"', '', tpl)
    tpl = tpl.replace('<w:color w:val="ee0000"/>', BLACK)
    head, rest = tpl.split('<w:r>', 1)
    tail = '</w:p></w:tc>'
    paras = text if isinstance(text, list) else [text]
    ppr = re.search(r'<w:pPr>.*?</w:pPr>', tpl, re.S).group(0)
    popen = re.search(r'<w:p [^>]*>', tpl).group(0)
    out = '<w:tc><w:tcPr/>'
    for k, p in enumerate(paras):
        out += popen + ppr + f'<w:r><w:rPr><w:sz w:val="17"/></w:rPr><w:t xml:space="preserve">{escape(p or "")}</w:t></w:r></w:p>'
    return out + '</w:tc>'

def row(vals):
    return tr_open + ''.join(cell(cells_tpl[k], v) for k, v in enumerate(vals)) + '</w:tr>'

# ---------- Section II rows ----------
def pubrow(doi, nature, extra, source='Not stated in the monthly reports (to be confirmed with the author)'):
    m = M[doi]
    jr = [f"{m['journal']}" + (f", vol. {m['volume']}" if m['volume'] else '') + (f", issue {m['issue']}" if m['issue'] else '') + (f", {m['page']}" if m['page'] else '') + '.',
          f"Published: {fdate(m['online'] or m['issued'])}" + (' (online)' if m['online'] else '') + '.'] + extra + [f"DOI: {doi}"]
    return [M[doi]['title'], alist(m['authors']), nature, jr, f'https://doi.org/{doi}', source]

II = []
II.append(pubrow('10.1007/978-981-92-1253-8_1', 'Book Chapter',
    ['Publisher: Springer Nature Singapore; © 2026.', 'ISBN: 978-981-92-1252-1 (print); 978-981-92-1253-8 (eBook).', 'Indexing: not in the Scopus source list.']))
II.append(pubrow('10.1128/mra.00480-26', 'Journal Article (genome announcement)',
    ['eISSN: 2576-098X; American Society for Microbiology.', 'Indexing: Scopus (SJR Q3); Web of Science ESCI.']))
II.append(pubrow('10.3390/genes17091055', 'Journal Article',
    ['eISSN: 2073-4425; MDPI.', 'Indexing: Scopus (SJR Q2); Web of Science SCIE.']))
m = M['10.22146/ijp.23541']
II.append(pubrow('10.22146/ijp.23541', 'Journal Article',
    ['Volume/issue not yet assigned (article in press).', 'ISSN: 2338-9427 (print); 2338-9486 (online); Universitas Gadjah Mada.', 'Indexing: Scopus (SJR Q3); Web of Science ESCI; ASEAN Citation Index.']))
# reported in the monthly reports
II.append(['Blending Traditional and Digital Media: A Complementary Extension Approach in Promoting Sustainable Goat Production Practices in Ilocos Norte, Philippines',
    'SR Vidad', 'Journal Article',
    ['Philippine Journal of Veterinary and Animal Sciences, vol. 51, issue 2, pp. 48-58 (2026; refereed, CHED-accredited).',
     'Month of issue not given by the journal; listed in Q3 because the author reported it in Q3 (to be confirmed).',
     'ISSN: 2094-8271 (print); 2619-7731 (online).', 'DOI: none assigned.', 'Indexing: not in Scopus.'],
    'No DOI; article page not verified', 'Not stated in the monthly reports'])
mi = M['10.55164/ajstr.v29i11.263562']
II.append([mi['title'], alist(mi['authors']), 'Journal Article (accepted in Q3; published Oct 10, 2026 - count under Q4)',
    ['ASEAN Journal of Scientific and Technological Reports, vol. 29, issue 11, e263562.', 'Published: Oct 10, 2026 (online).',
     'eISSN: 2773-8752; Thaksin University.', 'Indexing: Scopus (SJR Q4); ASEAN Citation Index.', 'DOI: 10.55164/ajstr.v29i11.263562'],
    'https://doi.org/10.55164/ajstr.v29i11.263562', 'Not stated in the monthly reports'])

newT1 = T1[:T1.find('<w:tr', T1.find('</w:tr>'))] + ''.join(row(r) for r in II) + '</w:tbl>'
assert newT1.count('<w:tr>') + newT1.count('<w:tr ') == 1 + len(II)

# ---------- Section III rows ----------
EXTRA_AUTH = {  # Crossref author list missing or incomplete; from the Google Scholar record / inventory
    '10.52939/ijg.v19i6.2699': 'RR Mandadi, NK Tripathi, I Pal, C Mozumder, AL Gonzales',
    '10.52939/ijg.v21i10.4525': 'JI Jimenez, NK Tripathi, A Pandey, S Shrestha, KC Chao, EQ Gatela Jr et al.',
    '10.32526/ennrj/23/20250035': 'AL Gonzales, DS Bucao, AD Bumanglag, KP Tapac et al.',
    '10.22194/jgias/26.1861': 'SMD Dela Cruz, RJG Rosales (CAFSD co-authors per inventory: CBA Balbas, MBG Gregorio-Balbas, GFS Pascua)',
}
CITED_YEAR = {}
III = []
for c in CIT:
    cdate, ctitle, cven, cissn, cdoi, csc, _, _, cited_title, _, dept, fac = c[:12]
    kd = CDOI[cited_title]; km = M[kd]
    kau = EXTRA_AUTH.get(kd) or alist(km['authors'])
    kyear = (km['online'] or km['issued'] or '')[:4]
    kj = f"{km['journal'] or ''} ({kyear})".strip()
    if kd == '10.1145/3377571.3377640': kj = 'Proceedings of the 2020 11th International Conference on E-Education, E-Business, E-Management, and E-Learning (ACM) (2020)'
    cm = M[cdoi]
    cau = alist(cm['authors'], maxn=2) if len(cm['authors']) <= 2 else alist(cm['authors'][:1]) + ' et al.'
    issn = '; '.join(cm['issn']) or (cissn or 'not given')
    vol = []
    if cm['volume']: vol.append(f"Vol. {cm['volume']}" + (f", No. {cm['issue']}" if cm['issue'] and cm['issue'] != 'Of' else ''))
    if cm['page']: vol.append(f"Pages/article no. {cm['page']}")
    jl = [cven + '.', ', '.join(vol) + '.' if vol else 'Volume/issue not yet assigned (online first).', f'ISSN: {issn}.',
          f'Published: {fdate(cdate)} (online).', f'DOI: {cdoi}', 'Scopus-indexed journal: ' + ('Yes' if csc == 'Yes' else 'No') + '.']
    sf = SELF.get(cdoi, {}).get('flag', 'No')
    if sf.startswith('Yes'):
        jl.append('Self-citation: shares author ' + ', '.join(SELF[cdoi]['shared']) + ' with the cited paper (co-author, not CAFSD faculty).')
    III.append([cited_title, kau, kj, [ctitle, cau], f'https://doi.org/{cdoi}', jl])

i3 = x.find('CITATIONS OF P', t1e); t2s = x.find('<w:tbl>', i3); t2e = x.find('</w:tbl>', t2s) + 8
T2 = x[t2s:t2e]
newT2 = T2[:T2.find('<w:tr', T2.find('</w:tr>'))] + ''.join(row(r) for r in III) + '</w:tbl>'

# ---------- note paragraphs ----------
def note(text, italic=True):
    return ('<w:p><w:pPr><w:spacing w:after="0" w:before="0" w:line="240" w:lineRule="auto"/><w:ind w:left="0" w:right="0" w:firstLine="0"/>'
            '<w:rPr><w:rFonts w:ascii="Calibri" w:cs="Calibri" w:eastAsia="Calibri" w:hAnsi="Calibri"/><w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr></w:pPr>'
            '<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:cs="Calibri" w:eastAsia="Calibri" w:hAnsi="Calibri"/>' + ('<w:i w:val="1"/><w:iCs w:val="1"/>' if italic else '') +
            f'<w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr><w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>')
nS = sum(1 for c in CIT if c[5] == 'Yes')
net = sum(1 for c in CIT if not SELF.get(c[4], {}).get('flag', 'No').startswith('Yes'))
NOTE2 = [note('Summary: 4 publications came out in Q3 2026 (July 1 - September 30); 3 of them (75%) are in Scopus-indexed journals. '
              'The Blending paper is listed because it was reported in Q3, but the journal gives no month. The ASEAN J. Sci. Technol. Rep. paper was accepted in Q3 and published Oct 10, 2026, so it counts in Q4. '
              'Source: CAFSD Research Inventory v7 (Google Scholar profiles, Crossref, Scopus source list Oct 2026), checked Dec 10-11, 2026.')]
NOTE3 = [note(f'Summary: {len(CIT)} citations (gross) were received in Q3 2026 from papers published July 1 - September 30, 2026, citing {len(set(c[8] for c in CIT))} CAFSD works; '
              f'{nS} are in Scopus-indexed journals. There were no self-citations by CAFSD faculty; one citation is a self-citation by a non-CAFSD co-author (marked in the row), '
              f'so net citations = {net} ({nS} in Scopus journals).'),
         note('Citations were traced in Semantic Scholar and OpenCitations and dated by the publication date of the citing paper. Google Scholar no longer gives citation dates to automated checks, '
              'so the true Q3 count may be higher. Another 8 citing papers dated 2026 have no exact date and are not included.')]

# assemble: replace tables, insert notes right after each table
x2 = x[:t1s] + newT1 + ''.join(NOTE2) + x[t1e:t2s] + newT2 + ''.join(NOTE3) + x[t2e:]
open('un/word/document.xml', 'w', encoding='utf-8').write(x2)
print('II rows', len(II), 'III rows', len(III), 'net', net, 'scopus', nS)
