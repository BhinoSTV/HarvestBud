import json,time,urllib.request,urllib.parse,re,difflib,sys
items=json.load(open(sys.argv[1]))  # [[id,doi_or_None,title]]
norm=lambda s: re.sub(r'[^a-z0-9]','',(s or '').lower())
F='title,year,venue,externalIds,journal,publicationVenue,publicationDate'
def get(u):
    for k in range(6):
        try:
            req=urllib.request.Request(u,headers={'User-Agent':'cafsd-monitor/1.0'})
            return json.load(urllib.request.urlopen(req,timeout=60))
        except urllib.error.HTTPError as e:
            if e.code==404: return None
            time.sleep(5*(k+1))
        except Exception: time.sleep(5)
    return 'ERR'
out={}
try: out=json.load(open('s2_cites.json'))
except Exception: pass
for wid,doi,title in items:
    if wid in out and out[wid]!='ERR': continue
    pid=None
    if doi:
        p=get(f"https://api.semanticscholar.org/graph/v1/paper/DOI:{urllib.parse.quote(doi)}?fields=title,citationCount")
        if isinstance(p,dict): pid=p['paperId']
    if not pid:
        p=get("https://api.semanticscholar.org/graph/v1/paper/search/match?"+urllib.parse.urlencode({'query':title[:250],'fields':'title,citationCount'}))
        if isinstance(p,dict) and p.get('data'):
            c=p['data'][0]
            if difflib.SequenceMatcher(None,norm(c['title'])[:120],norm(title)[:120]).ratio()>0.9: pid=c['paperId']
    if not pid: out[wid]={'pid':None}; json.dump(out,open('s2_cites.json','w')); time.sleep(1.2); continue
    cits=[]; off=0
    while True:
        r=get(f"https://api.semanticscholar.org/graph/v1/paper/{pid}/citations?fields={F}&limit=1000&offset={off}")
        if not isinstance(r,dict): break
        cits+= [x['citingPaper'] for x in r.get('data',[])]
        if r.get('next') is None: break
        off=r['next']
    out[wid]={'pid':pid,'citations':cits}
    json.dump(out,open('s2_cites.json','w'))
    time.sleep(1.2)
print('done',len(out),sum(len(v.get('citations',[])) for v in out.values() if isinstance(v,dict)))
