"""Second retrieval pass: links found through Semantic Scholar (open-access PDF or arXiv id
by DOI) and arXiv title search for records the first pass could not retrieve.
Usage: python3 fetch_extra.py <review_folder>"""
import csv, json, os, sys, requests
ROOT=sys.argv[1]; LOG=os.path.join(ROOT,'Screening','Retrieval_Log.csv')
links=json.load(open(os.path.join(ROOT,'Protocol','scripts','extra_links.json')))
UA={'User-Agent':'Mozilla/5.0 (systematic review full-text retrieval; academic use)'}
rows=list(csv.DictReader(open(LOG,encoding='utf-8')))
for r in rows:
    if r['status']=='retrieved' or r['record_id'] not in links: continue
    path=os.path.join(ROOT,'Full Texts','Strand '+r['strand'][0],r['record_id']+'.pdf')
    for u in links[r['record_id']][:3]:
        try: x=requests.get(u,headers=UA,timeout=20)
        except Exception: continue
        if x.status_code==200 and x.content[:5]==b'%PDF-' and len(x.content)>20000:
            open(path,'wb').write(x.content); r['status']='retrieved'; r['source']=u+' (second pass)'; break
with open(LOG,'w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
from collections import Counter; print(Counter(r['status'] for r in rows))
