import re,html,json,sys,time,subprocess
def get(u): return subprocess.run(['curl','-sL','-A','Mozilla/5.0','--max-time','40',u],capture_output=True,text=True).stdout
def lines(h):
    h=re.sub(r'<(script|style)[^>]*>.*?</\1>','',h,flags=re.S)
    return [x.strip() for x in html.unescape(re.sub(r'<[^>]+>','\n',h)).splitlines() if x.strip()]
def lookup(issn):
    h=get(f"https://wos-journal.info/?jsearch={issn}")
    ids=list(dict.fromkeys(re.findall(r'journalid/(\d+)',h)))
    for jid in ids[:3]:
        L=lines(get(f"https://wos-journal.info/journalid/{jid}"))
        def after(lbl):
            for i,l in enumerate(L):
                if l==lbl and i+1<len(L): return L[i+1]
        iss,eiss=after('ISSN:'),after('eISSN:')
        if issn.replace('-','').upper() in {(iss or '').replace('-','').upper(),(eiss or '').replace('-','').upper()}:
            idx=[]
            for i,l in enumerate(L):
                if l.startswith('WoS Core Citation Indexes'):
                    for x in L[i+1:i+5]:
                        if re.match(r'(SCIE|SSCI|ESCI|AHCI)\b',x): idx.append(x.split(' - ')[0])
            return {'jid':jid,'title':L[0].split(' - Impact')[0],'indexes':idx,'issn':iss,'eissn':eiss}
    return None
if __name__=='__main__':
    issns=json.load(open(sys.argv[1])); out={}
    try: out=json.load(open('wos_lookup.json'))
    except Exception: pass
    for s in issns:
        if s in out: continue
        out[s]=lookup(s); json.dump(out,open('wos_lookup.json','w'),indent=0); time.sleep(1.5)
    print('done',len(out),sum(1 for v in out.values() if v))
