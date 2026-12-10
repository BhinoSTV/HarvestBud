import json, time, urllib.request, urllib.parse, re
fac=json.load(open('faculty.json'))
def get(u):
    for _ in range(4):
        try: return json.load(urllib.request.urlopen(u,timeout=60))['message']
        except Exception: time.sleep(4)
SEL='DOI,title,author,container-title,published,issued,type,ISSN'
# 1) affiliation sweep Oct-Dec 2026
items=[]; cursor='*'
while True:
    m=get("https://api.crossref.org/works?"+urllib.parse.urlencode({'query.affiliation':'"Mariano Marcos State University"','filter':'from-pub-date:2026-09-15,until-pub-date:2026-12-31','rows':1000,'cursor':cursor,'select':SEL,'mailto':'research@mmsu.edu.ph'}))
    if not m: break
    items+=m['items']
    if len(m['items'])<1000 or len(items)>=5000: break
    cursor=m['next-cursor']
aff=[it for it in items if any('mariano marcos state' in (a.get('name') or '').lower() for au in it.get('author',[]) for a in au.get('affiliation',[]))]
json.dump(aff,open('cr_aff_q4.json','w'))
print('aff sweep',len(items),'mmsu',len(aff))
# 2) per-faculty name sweep, 2020-01-01..2026-12-31
res={}
for n,d in fac:
    fam,giv=[x.strip() for x in n.split(',',1)]
    first=giv.split()[0]
    m=get("https://api.crossref.org/works?"+urllib.parse.urlencode({'query.author':f'{first} {fam}','filter':'from-pub-date:2020-01-01','rows':100,'select':SEL,'mailto':'research@mmsu.edu.ph'}))
    keep=[]
    for it in (m or {}).get('items',[]):
        for a in it.get('author',[]):
            af=(a.get('family') or '').lower(); ag=(a.get('given') or '').lower()
            full=(af+' '+ag)
            if fam.lower().split()[-1] in full.split() or fam.lower() in full or (fam=='Icalia' and 'icalia' in full):
                if ag[:1]==giv.lower()[:1] or (fam=='Icalia' and 'peter' in full):
                    keep.append({'doi':it['DOI'],'title':(it.get('title') or [''])[0],'venue':(it.get('container-title') or [''])[0],
                                 'date':(it.get('issued') or {}).get('date-parts',[[None]])[0],'type':it.get('type'),
                                 'aff':[x.get('name') for x in a.get('affiliation',[])],
                                 'authors':[(x.get('family'),x.get('given')) for x in it.get('author',[])]}); break
    res[n]=keep; time.sleep(0.3)
json.dump(res,open('cr_names.json','w'),indent=0)
print('names done', sum(len(v) for v in res.values()))
