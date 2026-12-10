import re, json, time, html, subprocess, sys
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
SCHOLAR = {'Rosales, Raymund Julius G.':'RfgB0tYAAAAJ','Icalia, Peter James C.':'o25MmAgAAAAJ','Balbas, Christian Butch Andrew A.':'yeOhcFYAAAAJ',
 'Jimenez, Julius I.':'AE2wetMAAAAJ','Bernabe, Jocelyn A.':'bBsCQ3MAAAAJ','Dayag, Dinah Marie C.':'hUQUuSgAAAAJ','Vidad, Sean R.':'I2NlzVsAAAAJ',
 'Inocencio, Leo G.':'9GTWBMwAAAAJ','Rahon, Raymond E.':'-Xf8e2cAAAAJ','Suetos, Jemmarie G.':'4m8SXpEAAAAJ','Achuela, Hazel H.':'mPR1U4IAAAAJ',
 'Ramos, Eugine D.':'YM4I9XUAAAAJ','Gonzales, Arlene L.':'jYYhQZQAAAAJ','Batin, Charlie B.':'f3wxCE0AAAAJ','Garcia, Rhoda T.':'DKWhuIMAAAAJ',
 'Valerozo, Johnmel A.':'w8SoNIQAAAAJ','Campano, Love Grace dC.':'j5VnAW4AAAAJ','Rosario, Joselito I.':'BQBNWBMAAAAJ'}
def get(url):
    r = subprocess.run(['curl','-s','-A',UA,'-H','Accept-Language: en-US','--max-time','60',url],capture_output=True,text=True)
    return r.stdout
def txt(s): return html.unescape(re.sub('<[^>]+>','',s)).strip()
out = {}
for name, sid in SCHOLAR.items():
    rows=[]; start=0; meta={}
    while True:
        h = get(f"https://scholar.google.com/citations?user={sid}&hl=en&cstart={start}&pagesize=100&sortby=pubdate")
        open(f'gs/{sid}_{start}.html','w').write(h)
        if 'gsc_a_tr' not in h and start==0:
            print('BLOCKED/empty', name, len(h), 'sorry' in h); break
        if start==0:
            m=re.search(r'<div id="gsc_prf_in">(.*?)</div>',h); meta['name']=txt(m.group(1)) if m else None
            m=re.search(r'<div class="gsc_prf_il">(.*?)</div>',h); meta['affil']=txt(m.group(1)) if m else None
            meta['cites_table']=[txt(x) for x in re.findall(r'<td class="gsc_rsb_std">(.*?)</td>',h)]
            yrs=[txt(x) for x in re.findall(r'<span class="gsc_g_t"[^>]*>(.*?)</span>',h)]
            vals=re.findall(r'<a href="[^"]*" class="gsc_g_a"[^>]*style="[^"]*z-index:(\d+)[^"]*"[^>]*><span class="gsc_g_al">(\d+)</span>',h)
            meta['hist_years']=yrs; meta['hist_raw']=vals
        trs = re.findall(r'<tr class="gsc_a_tr">(.*?)</tr>', h, re.S)
        for tr in trs:
            a = re.search(r'<a href="([^"]*)" class="gsc_a_at">(.*?)</a>', tr, re.S)
            grays = [txt(g) for g in re.findall(r'<div class="gs_gray">(.*?)</div>', tr, re.S)]
            c = re.search(r'class="gsc_a_ac gs_ibl"[^>]*>([^<]*)<', tr)
            y = re.search(r'<span class="gsc_a_h gsc_a_hc gs_ibl">([^<]*)<', tr)
            href = html.unescape(a.group(1)) if a else ''
            cfv = re.search(r'citation_for_view=([^&]+)', href)
            rows.append({'title':txt(a.group(2)) if a else '', 'cfv':cfv.group(1) if cfv else None,
                         'authors':grays[0] if grays else '', 'venue':grays[1] if len(grays)>1 else '',
                         'cites':int(c.group(1)) if c and c.group(1).strip().isdigit() else 0,
                         'year':y.group(1).strip() if y else ''})
        if len(trs) < 100: break
        start += 100; time.sleep(4)
    out[name] = {'sid':sid, 'meta':meta, 'rows':rows}
    print(name, len(rows), meta.get('cites_table'))
    json.dump(out, open('gs_profiles.json','w'), indent=1)
    time.sleep(5)
