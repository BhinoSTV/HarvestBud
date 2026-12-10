import json,re,time,urllib.request,urllib.parse,difflib
W=json.load(open('works.json'))
norm=lambda s: re.sub(r'[^a-z0-9]','',re.sub('<[^>]+>','',s or '').lower())
def get(u):
    for _ in range(4):
        try: return json.load(urllib.request.urlopen(u,timeout=60))['message']
        except Exception: time.sleep(3)
out={}
for w in W:
    t=w['title'].rstrip('…. ')
    best=None
    for q in ({'query.bibliographic':t[:300],'rows':8},):
        q.update({'mailto':'research@mmsu.edu.ph'})
        m=get("https://api.crossref.org/works?"+urllib.parse.urlencode(q))
        for it in (m or {}).get('items',[]):
            tt=(it.get('title') or [''])[0]
            a,b=norm(t),norm(tt)
            r=difflib.SequenceMatcher(None,a[:150],b[:150]).ratio()
            if t.endswith('…') or len(a)<len(w['title'])*0.6: r=1.0 if b.startswith(a[:60]) else r
            if r>0.9:
                cand=(r,it)
                if not best or r>best[0] or (r==best[0] and it.get('type')=='journal-article' and best[1].get('type')!='journal-article'): best=cand
    if best:
        it=best[1]
        dp=lambda k: (it.get(k) or {}).get('date-parts',[[None]])[0]
        issn={x['type']:x['value'] for x in it.get('issn-type',[])}
        out[w['id']]={'ratio':round(best[0],3),'DOI':it['DOI'],'title':re.sub('<[^>]+>','',' '.join(it['title'][0].split())),'container':(it.get('container-title') or [None])[0],
          'publisher':it.get('publisher'),'issn_p':issn.get('print'),'issn_e':issn.get('electronic'),'isbn':it.get('ISBN'),'volume':it.get('volume'),'issue':it.get('issue'),
          'page':it.get('page') or it.get('article-number'),'type':it.get('type'),'online':dp('published-online'),'print':dp('published-print'),'issued':dp('issued'),
          'url':it.get('URL'),'cr_cites':it.get('is-referenced-by-count'),'authors':[[a.get('family'),a.get('given'),[x.get('name') for x in a.get('affiliation',[])]] for a in it.get('author',[])],
          'abstract':' '.join(re.sub('<[^>]+>',' ',it.get('abstract') or '').split())[:3000],'relation':it.get('relation')}
    time.sleep(0.25)
json.dump(out,open('cr_enrich.json','w'),indent=0)
print('matched',len(out),'of',len(W))
