import json,re
cl=json.load(open('gs_clusters.json'))
works=[]
def best(c):
    # prefer row with venue containing journal-like info and a year
    return sorted(c,key=lambda r:(bool(r['venue']), bool(r['year']), 'preprint' not in r['venue'].lower() and 'ssrn' not in r['venue'].lower(), len(r['venue'])),reverse=True)[0]
for i,c in enumerate(cl):
    b=best(c)
    works.append({'id':f'W{i:03d}','title':b['title'],'gs_venue':b['venue'],'gs_year':b['year'],'gs_authors':b['authors'],
                  'gs_cites':max(r['cites'] for r in c),'cfv':sorted({(r['profile'],r['cfv']) for r in c if r['cfv']}),
                  'profiles':sorted({r['profile'] for r in c}),'variants':[(r['title'],r['venue'],r['year']) for r in c]})
extra=[('Floral Diversity in a Coffee-based Agroforestry System in Abra, Philippines',['Cacactin, Charlie Maine G.']),
 ('A Case Assessment of the Physico-chemical Properties of Selected Shallow Tube Wells in an Irrigated Area',['Pungtilan, Aira Lilac I.']),
 ('Ultraviolet-B induced flavonoid production in in vitro cultures of shallot (Allium cepa var. Aggregatum G. Don cv Batanes)',['Malab, Geovannie Stanley S.']),
 ("Farmers' attitudes and level of knowledge on organic farming in the Ilocos Region, Philippines",['Pastor, Floramante C.']),
 ("'MMSU Gold', a new 'Carabao' mango (Mangifera indica L.) strain",['Rosario, Joselito I.'])]
for k,(t,f) in enumerate(extra):
    works.append({'id':f'X{k:02d}','title':t,'gs_venue':'','gs_year':'','gs_authors':'','gs_cites':0,'cfv':[],'profiles':[],'variants':[],'fixed_fac':f})
json.dump(works,open('works.json','w'),indent=0)
print(len(works))
