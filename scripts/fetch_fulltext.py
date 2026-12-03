"""Retrieve open-access full texts for the records sent to full-text screening.

Usage: python3 fetch_fulltext.py <review_folder>

Reads Screening/TA_Screening_2026-11-23.csv (ft_track == 'full text'), looks up every
DOI in OpenAlex for open-access PDF locations, uses arXiv for preprints, downloads each
PDF to "Full Texts/<strand>/<record_id>.pdf" and keeps only files that really are PDFs.
Writes Screening/Retrieval_Log.csv (one row per record) and can be re-run: records
already downloaded are skipped.
"""
import csv, os, sys, time, json, re
import requests

ROOT = sys.argv[1]
BUDGET = float(sys.argv[2]) if len(sys.argv) > 2 else 1e9   # seconds; stop cleanly and resume next run
T0 = time.time()
SRC = os.path.join(ROOT, 'Screening', 'TA_Screening_2026-11-23.csv')
OUT = os.path.join(ROOT, 'Full Texts')
LOG = os.path.join(ROOT, 'Screening', 'Retrieval_Log.csv')
UA = {'User-Agent': 'Mozilla/5.0 (systematic review full-text retrieval; academic use)'}

rows = [r for r in csv.DictReader(open(SRC, encoding='utf-8')) if r['ft_track'] == 'full text']
done = {}
if os.path.exists(LOG):
    for r in csv.DictReader(open(LOG, encoding='utf-8')):
        if r['status'] != 'pending':
            done[r['record_id']] = r

# 1. OpenAlex look-up of open-access PDF links, 40 DOIs per request
cache_f = os.path.join(ROOT, 'Screening', 'openalex_oa_cache.json')
cache = json.load(open(cache_f)) if os.path.exists(cache_f) else {}
dois = sorted({r['doi'] for r in rows if r['doi'] and r['doi'] not in cache})
for i in range(0, len(dois), 40):
    chunk = dois[i:i + 40]
    url = 'https://api.openalex.org/works?per-page=50&filter=doi:' + '|'.join(chunk)
    try:
        js = requests.get(url, headers=UA, timeout=60).json()
    except Exception as e:
        print('openalex error', e); continue
    for w in js.get('results', []):
        d = (w.get('doi') or '').lower().replace('https://doi.org/', '')
        links = []
        for loc in [w.get('best_oa_location')] + (w.get('locations') or []):
            if loc and loc.get('pdf_url'):
                links.append(loc['pdf_url'])
            if loc and loc.get('landing_page_url') and 'arxiv.org/abs/' in loc['landing_page_url']:
                links.append(loc['landing_page_url'].replace('/abs/', '/pdf/'))
        cache[d] = {'oa': (w.get('open_access') or {}).get('is_oa', False),
                    'links': list(dict.fromkeys(links))}
    for d in chunk:
        cache.setdefault(d, {'oa': False, 'links': []})
    time.sleep(0.3)
json.dump(cache, open(cache_f, 'w'))


def get_pdf(url, path):
    try:
        r = requests.get(url, headers=UA, timeout=20, allow_redirects=True)
    except Exception:
        return False
    if r.status_code == 200 and r.content[:5] == b'%PDF-' and len(r.content) > 20000:
        open(path, 'wb').write(r.content)
        return True
    return False


log = []
for n, r in enumerate(rows, 1):
    rid = r['record_id']
    strand = 'A' if r['strand'].startswith('A') else 'B'
    folder = os.path.join(OUT, f'Strand {strand}')
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, rid + '.pdf')
    if os.path.exists(path):
        log.append(dict(record_id=rid, strand=r['strand'], status='retrieved',
                         source=done.get(rid, {}).get('source', 'earlier run'),
                         doi=r['doi'], title=r['title'])); continue
    if rid in done or time.time() - T0 > BUDGET:      # already tried, or out of time
        prev = done.get(rid)
        log.append(prev if prev else dict(record_id=rid, strand=r['strand'], status='pending',
                                          source='', doi=r['doi'], title=r['title'])); continue
    links = []
    if r['arxiv']:
        links.append(f"https://arxiv.org/pdf/{r['arxiv']}")
    if r['doi']:
        links += cache.get(r['doi'], {}).get('links', [])
    ok, src = False, ''
    for u in links[:3]:
        if get_pdf(u, path):
            ok, src = True, u; break
        time.sleep(0.5)
    log.append(dict(record_id=rid, strand=r['strand'],
                    status='retrieved' if ok else ('open access, download blocked' if links else 'not open access'),
                    source=src, doi=r['doi'], title=r['title']))
    if n % 25 == 0:
        print(n, 'of', len(rows), flush=True)
    if True:   # save after every record so an interrupted run loses nothing
        with open(LOG, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=list(log[0])); w.writeheader(); w.writerows(log)

with open(LOG, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(log[0])); w.writeheader(); w.writerows(log)
from collections import Counter
print(Counter(x['status'] for x in log))
