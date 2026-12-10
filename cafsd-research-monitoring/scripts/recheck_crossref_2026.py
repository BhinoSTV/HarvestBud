import json, time, urllib.request, urllib.parse
fac=json.load(open('faculty.json'))
def get(u):
    for _ in range(4):
        try: return json.load(urllib.request.urlopen(u,timeout=60))['message']
        except Exception: time.sleep(4)
SEL='DOI,title,author,container-title,published,issued,type,ISSN,created'
out=[]
for q in ['"Mariano Marcos State University"','Mariano Marcos State University Batac']:
  for f in ['from-pub-date:2026-01-01,until-pub-date:2027-12-31','from-created-date:2026-06-01']:
    m=get("https://api.crossref.org/works?"+urllib.parse.urlencode({'query.affiliation':q,'filter':f,'rows':1000,'select':SEL,'mailto':'research@mmsu.edu.ph'}))
    its=(m or {}).get('items',[])
    a=[it for it in its if any('mariano marcos' in (x.get('name') or '').lower() for au in it.get('author',[]) for x in au.get('affiliation',[]))]
    print(q,f,len(its),len(a)); out+=a
d={}
for it in out: d[it['DOI'].lower()]=it
json.dump(list(d.values()),open('aff2026.json','w'))
res={}
for n,dep in fac:
    fam,giv=[x.strip() for x in n.split(',',1)]
    m=get("https://api.crossref.org/works?"+urllib.parse.urlencode({'query.author':f'{giv.split()[0]} {fam}','filter':'from-pub-date:2026-01-01','rows':100,'select':SEL,'mailto':'research@mmsu.edu.ph'}))
    keep=[]
    for it in (m or {}).get('items',[]):
        for a in it.get('author',[]):
            full=((a.get('family') or '')+' '+(a.get('given') or '')).lower()
            if (fam.lower() in full or fam.lower().split()[-1] in full.split()) and (a.get('given') or ' ')[:1].lower()==giv[:1].lower():
                keep.append(it); break
    res[n]=keep; time.sleep(0.3)
json.dump(res,open('names2026.json','w'))
print('aff unique',len(d),'name hits',sum(len(v) for v in res.values()))
