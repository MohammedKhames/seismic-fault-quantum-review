"""Download PDFs from links found by the third look-up pass (OpenAlex title search,
Europe PMC, arXiv exact-title search; found_links_pass3.json) for records still missing.
Usage: python3 fetch_found.py <review_folder>"""
import csv, json, os, re, sys, requests
ROOT = sys.argv[1]
LOG = os.path.join(ROOT, 'Screening', 'Retrieval_Log.csv')
found = json.load(open(os.path.join(ROOT, 'Protocol', 'scripts', 'found_links_pass3.json')))
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) '
                   'Chrome/120.0 Safari/537.36', 'Accept': 'application/pdf,*/*;q=0.8'}
rows = list(csv.DictReader(open(LOG, encoding='utf-8')))


def get(url, path, depth=0):
    try:
        r = requests.get(url, headers=H, timeout=25, allow_redirects=True)
    except Exception:
        return False
    if r.status_code == 200 and r.content[:5] == b'%PDF-' and len(r.content) > 20000:
        open(path, 'wb').write(r.content); return True
    m = re.search(rb'citation_pdf_url"\s+content="([^"]+)"', r.content[:300000]) if r.status_code == 200 else None
    if m and depth == 0:
        return get(m.group(1).decode(), path, 1)
    return False


new = 0
for r in rows:
    f = found.get(r['record_id'])
    if r['status'] == 'retrieved' or not f:
        continue
    if f.get('doi') and not r['doi']:
        r['doi'] = f['doi']
    path = os.path.join(ROOT, 'Full Texts', 'Strand ' + r['strand'][0], r['record_id'] + '.pdf')
    for u in list(dict.fromkeys(f['links']))[:5]:
        if get(u, path):
            r['status'], r['source'] = 'retrieved', u + ' (third pass)'; new += 1; break
with open(LOG, 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
from collections import Counter
print('new', new, Counter(r['status'] for r in rows))
