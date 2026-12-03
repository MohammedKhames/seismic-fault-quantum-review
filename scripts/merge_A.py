"""Add the hand-checked descriptive coding (verified_A.csv) to Extraction_A.xlsx and
write a Summary sheet. Dimensions marked '?' in verified_A.csv are resolved from the
full text (3D if three-dimensional input is mentioned at least 10 times, 2.5D if 2.5D
is mentioned, otherwise 2D) and labelled 'from text'.

Usage: python3 merge_A.py <review_folder> <raw_text_folder>
"""
import csv, os, re, sys, collections
import openpyxl
from openpyxl.styles import Font, PatternFill

ROOT, TXT = sys.argv[1:3]
X = os.path.join(ROOT, 'Extraction', 'Extraction_A.xlsx')
ver = {r['record_id']: r for r in csv.DictReader(open(os.path.join(ROOT, 'Protocol', 'scripts', 'verified_A.csv'), encoding='utf-8'))}
ta = {r['record_id']: r for r in csv.DictReader(open(os.path.join(ROOT, 'Screening', 'TA_Screening_2026-11-23.csv'), encoding='utf-8'))}

wb = openpyxl.load_workbook(X); ws = wb['Extraction A']
hdr = [c.value for c in ws[1]]
for name in ['year', 'peer reviewed', 'architecture family (checked)', 'dimension (checked)', 'contribution type (checked)']:
    if name not in hdr:
        ws.cell(1, len(hdr) + 1, name); hdr.append(name)
        c = ws.cell(1, len(hdr)); c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='7F6000')
col = {h: i + 1 for i, h in enumerate(hdr)}
rows = []
for r in range(2, ws.max_row + 1):
    rid = ws.cell(r, 1).value; v = ver[rid]; dim = v['dimension']
    if dim.endswith('?'):
        t = open(os.path.join(TXT, rid + '.txt'), encoding='utf-8', errors='ignore').read().lower()
        n3 = len(re.findall(r'\b3-?d\b|three-dimensional', t)); n25 = len(re.findall(r'2\.5-?d', t))
        dim = ('3D' if n3 >= 10 else '2.5D' if n25 >= 2 else '2D') + ' (from text)'
    vals = {'year': ta[rid]['year'], 'peer reviewed': ta[rid]['peer_reviewed'],
            'architecture family (checked)': v['architecture_family'], 'dimension (checked)': dim,
            'contribution type (checked)': v['contribution']}
    for k, x in vals.items():
        ws.cell(r, col[k], x)
    rows.append({h: ws.cell(r, col[h]).value for h in hdr})

if 'Summary' in wb.sheetnames:
    del wb['Summary']
S = wb.create_sheet('Summary', 0)
line = 1


def block(title, counter, total):
    global line
    S.cell(line, 1, title).font = Font(bold=True); line += 1
    for k, n in counter.most_common():
        S.cell(line, 1, str(k)); S.cell(line, 2, n); S.cell(line, 3, f'{100 * n / total:.0f}%'); line += 1
    line += 1


N = len(rows)
S.cell(line, 1, f'Strand A: {N} included studies').font = Font(bold=True, size=13); line += 2
block('Year', collections.Counter(str(r['year']) for r in rows), N)
block('Architecture family', collections.Counter(r['architecture family (checked)'] for r in rows), N)
block('Input dimension', collections.Counter(r['dimension (checked)'].replace(' (from text)', '') for r in rows), N)
block('Contribution type', collections.Counter(r['contribution type (checked)'].split(' (')[0] for r in rows), N)
block('Training data (first pass)', collections.Counter(r['training data'] for r in rows), N)
for h in hdr:
    if re.match(r'C\d ', h) and 'evidence' not in h:
        block(h, collections.Counter(r[h] for r in rows), N)
block('Rigor score (0-9)', collections.Counter(r['rigor score (0-9)'] for r in rows), N)
S.column_dimensions['A'].width = 60
wb.save(X)
print('saved', N)
