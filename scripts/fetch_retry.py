"""Third retrieval pass for records still missing a full text.

Usage: python3 fetch_retry.py <review_folder> [seconds_budget]

Sources, in order, for each missing record:
  1. records without a DOI: OpenAlex title search (exact-title match) to find DOI and OA links
  2. every OpenAlex OA location (not only the first three), with browser-like headers
  3. Europe PMC open-access PDF (biomedical papers)
  4. arXiv exact-title search (preprint version of a published paper)
Resumable: tried records are stored in Screening/retry_state.json. Updates Retrieval_Log.csv.
"""
import csv, json, os, re, sys, time, urllib.parse
import requests

ROOT = sys.argv[1]
BUDGET = float(sys.argv[2]) if len(sys.argv) > 2 else 1e9
T0 = time.time()
LOG = os.path.join(ROOT, 'Screening', 'Retrieval_Log.csv')
STATE = os.path.join(ROOT, 'Screening', 'retry_state.json')
CACHE = os.path.join(ROOT, 'Screening', 'openalex_oa_cache.json')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                   '(KHTML, like Gecko) Chrome/120.0 Safari/537.36',
     'Accept': 'application/pdf,text/html;q=0.9,*/*;q=0.8'}
API = {'User-Agent': 'systematic-review-retrieval/1.0 (academic use)'}

rows = list(csv.DictReader(open(LOG, encoding='utf-8')))
state = json.load(open(STATE)) if os.path.exists(STATE) else {}
cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}


def norm(t):
    return re.sub(r'[^a-z0-9]', '', (t or '').lower())


def save_pdf(url, path, referer=None):
    h = dict(H)
    if referer:
        h['Referer'] = referer
    try:
        r = requests.get(url, headers=h, timeout=25, allow_redirects=True)
    except Exception:
        return False
    if r.status_code == 200 and r.content[:5] == b'%PDF-' and len(r.content) > 20000:
        open(path, 'wb').write(r.content)
        return True
    # some repositories return an HTML page with a citation_pdf_url meta tag
    if r.status_code == 200 and b'citation_pdf_url' in r.content[:200000]:
        m = re.search(rb'citation_pdf_url"\s+content="([^"]+)"', r.content)
        if m and m.group(1).decode() != url:
            return save_pdf(m.group(1).decode(), path, referer=url)
    return False


def openalex_by_title(title):
    q = urllib.parse.quote(title[:200])
    try:
        js = requests.get(f'https://api.openalex.org/works?search={q}&per-page=5', headers=API, timeout=30).json()
    except Exception:
        return None, []
    for w in js.get('results', []):
        if norm(w.get('title')) == norm(title):
            links = [loc['pdf_url'] for loc in (w.get('locations') or []) if loc and loc.get('pdf_url')]
            return (w.get('doi') or '').replace('https://doi.org/', '').lower(), links
    return None, []


def europepmc(doi):
    try:
        js = requests.get('https://www.ebi.ac.uk/europepmc/webservices/rest/search',
                          params={'query': f'DOI:"{doi}"', 'resultType': 'core', 'format': 'json'},
                          headers=API, timeout=30).json()
    except Exception:
        return []
    out = []
    for res in js.get('resultList', {}).get('result', []):
        for u in (res.get('fullTextUrlList') or {}).get('fullTextUrl', []):
            if u.get('documentStyle') == 'pdf' and u.get('availabilityCode') in ('OA', 'F'):
                out.append(u['url'])
        if res.get('pmcid'):
            out.append(f"https://europepmc.org/articles/{res['pmcid']}?pdf=render")
    return out


def arxiv_by_title(title):
    t = re.sub(r'[^A-Za-z0-9 ]', ' ', title)
    t = ' '.join(t.split()[:14])
    q = urllib.parse.quote(f'ti:"{t}"')
    try:
        x = requests.get(f'https://export.arxiv.org/api/query?search_query={q}&max_results=3',
                         headers=API, timeout=30).text
    except Exception:
        return []
    out = []
    for e in re.findall(r'<entry>(.*?)</entry>', x, re.S):
        et = re.search(r'<title>(.*?)</title>', e, re.S)
        ei = re.search(r'<id>https?://arxiv.org/abs/(.*?)</id>', e)
        if et and ei and norm(et.group(1)) == norm(title):
            out.append(f'https://arxiv.org/pdf/{ei.group(1)}')
    return out


def write_log():
    with open(LOG, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    json.dump(state, open(STATE, 'w'))


new = 0
for r in rows:
    if r['status'] == 'retrieved' or r['record_id'] in state:
        continue
    if time.time() - T0 > BUDGET:
        break
    rid = r['record_id']
    path = os.path.join(ROOT, 'Full Texts', 'Strand ' + r['strand'][0], rid + '.pdf')
    doi, links, how = r['doi'], [], ''
    if not doi:
        d2, l2 = openalex_by_title(r['title'])
        if d2:
            r['doi'] = doi = d2
        links += l2
    if doi:
        links += cache.get(doi, {}).get('links', [])
        links += europepmc(doi)
    ok = False
    for u in dict.fromkeys(links):
        if save_pdf(u, path, referer=f'https://doi.org/{doi}' if doi else None):
            ok, how = True, u; break
        time.sleep(0.5)
    if not ok:
        time.sleep(3)                      # arXiv asks for at most one request every 3 s
        for u in arxiv_by_title(r['title']):
            if save_pdf(u, path):
                ok, how = True, u; break
    state[rid] = 'retrieved' if ok else 'tried'
    if ok:
        r['status'], r['source'] = 'retrieved', how + ' (third pass)'
        new += 1
    write_log()

write_log()
left = sum(1 for r in rows if r['status'] != 'retrieved' and r['record_id'] not in state)
from collections import Counter
print('new this run', new, '| not yet tried', left, '|', Counter(r['status'] for r in rows))
