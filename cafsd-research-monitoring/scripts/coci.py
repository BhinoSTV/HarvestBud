import json,urllib.request,urllib.parse,time,re
from concurrent.futures import ThreadPoolExecutor
R=json.load(open('stage2.json'))
def get(u,js=True):
    for k in range(4):
        try:
            req=urllib.request.Request(u,headers={'User-Agent':'cafsd-monitor/1.0 (mailto:research@mmsu.edu.ph)'})
            d=urllib.request.urlopen(req,timeout=60).read()
            return json.loads(d) if js else d
        except Exception: time.sleep(3*(k+1))
def coci(r):
    d=get("https://api.opencitations.net/index/v2/citations/doi:"+r['DOI'])
    out=[]
    for c in d or []:
        m=re.search(r'doi:(\S+)',c['citing'])
        if m: out.append({'doi':m.group(1).lower(),'creation':c.get('creation')})
    return r['_key'],out
works=[r for r in R if r['DOI']]
with ThreadPoolExecutor(6) as ex: res=dict(ex.map(coci,works))
cd=sorted({c['doi'] for v in res.values() for c in v})
print('works',len(works),'cited works',sum(1 for v in res.values() if v),'citing dois',len(cd))
meta={}
def cr(d):
    m=get("https://api.crossref.org/works/"+urllib.parse.quote(d)+"?mailto=research@mmsu.edu.ph")
    if not m: return d,None
    m=m['message']; issn={x['type']:x['value'] for x in m.get('issn-type',[])}
    dp=(m.get('issued') or {}).get('date-parts',[[None]])[0]
    return d,{'title':re.sub('<[^>]+>','',' '.join((m.get('title') or [''])[0].split())),'venue':(m.get('container-title') or [None])[0],'issn':[v for v in issn.values()],'year':dp[0],'type':m.get('type')}
with ThreadPoolExecutor(6) as ex: meta=dict(ex.map(cr,cd))
json.dump({'cites':res,'meta':meta},open('coci.json','w'),indent=0)
print('meta ok',sum(1 for v in meta.values() if v))
