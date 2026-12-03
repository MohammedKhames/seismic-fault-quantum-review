import requests, csv, time, xml.etree.ElementTree as ET, sys
q='(abs:"quantum machine learning" OR abs:"quantum neural network" OR abs:"variational quantum" OR abs:"parameterized quantum circuit" OR abs:"quantum convolutional" OR abs:quanvolutional OR abs:"hybrid quantum" OR abs:"quantum-classical" OR abs:"quantum annealing" OR abs:"quantum kernel") AND (abs:"image classification" OR abs:"image segmentation" OR abs:"semantic segmentation" OR abs:"medical imaging" OR abs:"medical image" OR abs:"remote sensing" OR abs:"earth observation" OR abs:satellite OR abs:hyperspectral OR abs:seismic OR abs:"defect detection" OR abs:"crack detection" OR abs:MRI OR abs:"X-ray" OR abs:histopathology) AND submittedDate:[202301010000 TO 202611232359]'
ns={'a':'http://www.w3.org/2005/Atom','arxiv':'http://arxiv.org/schemas/atom'}
rows=[]; start=0
while True:
    r=requests.get('https://export.arxiv.org/api/query',params={'search_query':q,'start':start,'max_results':200,'sortBy':'submittedDate','sortOrder':'descending'},timeout=60); r.raise_for_status()
    root=ET.fromstring(r.text); tot=int(root.find('{http://a9.com/-/spec/opensearch/1.1/}totalResults').text)
    es=root.findall('a:entry',ns)
    for e in es:
        rows.append({'arxiv_id':e.find('a:id',ns).text.split('/abs/')[-1],'title':' '.join(e.find('a:title',ns).text.split()),
                     'year':e.find('a:published',ns).text[:4],'published':e.find('a:published',ns).text[:10],
                     'doi':(e.find('arxiv:doi',ns).text if e.find('arxiv:doi',ns) is not None else ''),
                     'journal_ref':(e.find('arxiv:journal_ref',ns).text if e.find('arxiv:journal_ref',ns) is not None else ''),
                     'categories':' '.join(c.get('term') for c in e.findall('a:category',ns)),
                     'authors':'; '.join(a.find('a:name',ns).text for a in e.findall('a:author',ns)),
                     'abstract':' '.join(e.find('a:summary',ns).text.split())})
    start+=len(es)
    if not es or start>=tot: break
    time.sleep(3)
print('total',tot,'written',len(rows))
with open(sys.argv[1],'w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
import collections; print(collections.Counter(r['year'] for r in rows)); print(sum(1 for r in rows if r['doi'] or r['journal_ref']),'with DOI/journal ref')
