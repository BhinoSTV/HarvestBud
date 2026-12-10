import json,subprocess,sys,re
def aci(title):
    t=re.sub(r'[^\w\s-]',' ',title)[:120]
    r=subprocess.run(['curl','-s','https://search.asean-cites.org/php/search/advance_search.php','--data-urlencode','cur_page=1','--data-urlencode','page_size=5',
      '--data-urlencode','perform_advance_search=true','--data-urlencode','opt[]=or','--data-urlencode',f'keyword[]={" ".join(t.split()[:10])}',
      '--data-urlencode','criteria[]=title','--data-urlencode','year_filter=[]','--data-urlencode','country_filter=[]','--data-urlencode','year_num=20'],capture_output=True,text=True).stdout
    try: j=json.loads(r)
    except Exception: return None
    res=[]
    for aid in j.get('article_ids',[])[:3]:
        a=subprocess.run(['curl','-s','-G','https://search.asean-cites.org/php/search/search_result.php','--data-urlencode','get_article_info=true','--data-urlencode',f'article_id={aid}','--data-urlencode','search_keyword='],capture_output=True,text=True).stdout
        try: x=json.loads(a)[0]; res.append({'id':aid,'title':x.get('title_eng'),'journal':x.get('journal_eng'),'year':x.get('year'),'cited':x.get('cited')})
        except Exception: pass
    return res
if __name__=='__main__':
    for t in sys.argv[1:]: print(t[:50],'->',aci(t))
