"""Match manually downloaded PDFs to their records and file them.

Usage: python3 sort_inbox.py <review_folder>

Put downloaded PDFs (any file name) in "Full Texts/Inbox". For each PDF the script reads
the first two pages, looks for the DOI of a record that is still missing, and otherwise
compares the PDF title (metadata or first lines) with the missing titles. Matched files
are moved to "Full Texts/Strand A|B/<record_id>.pdf" and the Retrieval_Log is updated.
Files that cannot be matched stay in the Inbox and are listed.
"""
import csv, os, re, shutil, subprocess, sys, difflib

ROOT = sys.argv[1]
INBOX = os.path.join(ROOT, 'Full Texts', 'Inbox')
LOG = os.path.join(ROOT, 'Screening', 'Retrieval_Log.csv')
os.makedirs(INBOX, exist_ok=True)
rows = list(csv.DictReader(open(LOG, encoding='utf-8')))
missing = [r for r in rows if r['status'] != 'retrieved']


def norm(t):
    return re.sub(r'[^a-z0-9]', '', (t or '').lower())


by_doi = {r['doi'].lower(): r for r in missing if r['doi']}
titles = {norm(r['title']): r for r in missing}


def text_of(pdf):
    try:
        return subprocess.run(['pdftotext', '-l', '2', pdf, '-'], capture_output=True,
                              text=True, timeout=60).stdout
    except Exception:
        return ''


def meta_title(pdf):
    try:
        out = subprocess.run(['pdfinfo', pdf], capture_output=True, text=True, timeout=30).stdout
        m = re.search(r'^Title:\s*(.+)$', out, re.M)
        return m.group(1) if m else ''
    except Exception:
        return ''


matched, unmatched = [], []
for f in sorted(os.listdir(INBOX)):
    if not f.lower().endswith('.pdf'):
        continue
    p = os.path.join(INBOX, f)
    txt = text_of(p)
    hit = None
    for d in re.findall(r'10\.\d{4,9}/[^\s"<>]+', txt):
        d = d.rstrip('.,;)').lower()
        if d in by_doi:
            hit = by_doi[d]; break
    if not hit:
        flat = norm(txt[:3000])
        for nt, r in titles.items():           # exact title inside the first page
            if len(nt) > 30 and nt in flat:
                hit = r; break
    if not hit:
        cand = [norm(meta_title(p))] + [norm(l) for l in txt.splitlines()[:15] if len(l) > 20]
        best, score = None, 0
        for c in cand:
            for nt, r in titles.items():
                s = difflib.SequenceMatcher(None, c, nt).ratio()
                if s > score:
                    best, score = r, s
        if score >= 0.9:
            hit = best
    if hit and hit['status'] != 'retrieved':
        dest = os.path.join(ROOT, 'Full Texts', 'Strand ' + hit['strand'][0], hit['record_id'] + '.pdf')
        shutil.move(p, dest)
        hit['status'], hit['source'] = 'retrieved', 'manual download (' + f + ')'
        matched.append((f, hit['record_id']))
    else:
        unmatched.append(f)

with open(LOG, 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print('matched', len(matched))
for f, rid in matched:
    print('  ', rid, '<-', f)
print('not matched (left in Inbox):', len(unmatched))
for f in unmatched:
    print('  ', f)
print('still missing:', sum(1 for r in rows if r['status'] != 'retrieved'))
