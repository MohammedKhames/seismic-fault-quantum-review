import requests, csv, time, json, sys
Q=('("quantum machine learning" OR "quantum neural network" OR "variational quantum" OR "parameterized quantum circuit" OR "parametrized quantum circuit" OR "quantum convolutional" OR quanvolutional OR quanvolution OR "hybrid quantum" OR "quantum-classical" OR "classical-quantum" OR "quantum annealing" OR "quantum kernel" OR "quantum transfer learning") AND ("image classification" OR "image segmentation" OR "semantic segmentation" OR "medical image" OR "medical imaging" OR "remote sensing" OR "earth observation" OR satellite OR hyperspectral OR "land cover" OR seismic OR "defect detection" OR "defect classification" OR "visual inspection" OR "crack detection" OR MRI OR "X-ray" OR histopathology OR histopathological OR "brain tumor" OR "brain tumour")')
F=f'title_and_abstract.search:{Q},publication_year:2023-2027,language:en,type:article|review|book-chapter'
def inv(ii):
    if not ii: return ''
    pos={p:w for w,ps in ii.items() for p in ps}; return ' '.join(pos[i] for i in sorted(pos))
url='https://api.openalex.org/works'; page=1; rows=[]
while True:
    r=requests.get(url,params={'filter':F,'per-page':200,'page':page},timeout=60); r.raise_for_status(); d=r.json()
    if page==1: print('count',d['meta']['count'])
    for w in d['results']:
        loc=(w.get('primary_location') or {}).get('source') or {}
        rows.append({'openalex_id':w['id'],'doi':(w.get('doi') or '').replace('https://doi.org/',''),'title':w.get('title') or '','year':w.get('publication_year'),
                     'type':w.get('type'),'venue':loc.get('display_name',''),'venue_type':loc.get('type',''),'abstract':inv(w.get('abstract_inverted_index')),
                     'authors':'; '.join(a['author']['display_name'] for a in w.get('authorships',[])),'cited_by':w.get('cited_by_count')})
    page+=1; time.sleep(0.5)
    if len(rows)>=d['meta']['count'] or not d['results']: break
out=sys.argv[1]
with open(out,'w',newline='',encoding='utf-8') as f:
    wr=csv.DictWriter(f,fieldnames=list(rows[0].keys())); wr.writeheader(); wr.writerows(rows)
print('written',len(rows))
import collections; print(collections.Counter(r['type'] for r in rows)); print(collections.Counter(r['year'] for r in rows)); print(collections.Counter(r['venue_type'] for r in rows)); print(sum(1 for r in rows if r['abstract']),'with abstract')
