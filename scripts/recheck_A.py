"""Strand A re-check after the second-reviewer extraction check (3 Dec 2026).

Applies the consensus decisions for the 18 double-coded studies and the same rules to all
90 included studies; every change listed here was read in the full text. Then run
merge_A.py <review_folder> <raw_text_folder> to rebuild the Summary sheet.
Usage: python3 recheck_A.py <review_folder>
"""
import csv, os, re, sys, openpyxl
ROOT = sys.argv[1]
S = lambda s: set(s.split())
SET = {
 'C1 baseline retrained under same protocol': {**{r: 'yes' for r in S('R0056 R0211 R0229 R0253 R0351 R0384 R0095 R0160 R0277')},
                                               **{r: 'no learned baseline' for r in S('R0322 R0375')}},
 'C2 repeated runs with variance': {r: 'yes' for r in S('R0171 R0180 R0277')},
 'C3 statistical test': {r: 'yes' for r in S('R0171')},
 'C4 field data with expert labels': {**{r: 'yes' for r in S('R0095 R0277 R0322')}, **{r: 'no' for r in S('R0195 R0324')}},
 'C5 test on survey not used in training': {**{r: 'same-survey hold-out only' for r in S(
     'R0050 R0065 R0069 R0071 R0114 R0121 R0139 R0184 R0193 R0244 R0260 R0266 R0294 R0303 R0317 R0375 R0160 R0185 R0277 R0322')},
     **{r: 'no' for r in S('R0195 R0297')}},
 'C6 public benchmark': {**{r: 'no' for r in S('R0003 R0063 R0095 R0160 R0161 R0179 R0208 R0278 R0356 R0387 R0375')}, **{r: 'yes' for r in S('R0351')}},
 'C7 code available': {r: 'yes' for r in S('R0216 R0133 R0229 R0386')},
 'C8 ablation': {**{r: 'yes' for r in S('R0095 R0277')}, **{r: 'no' for r in S('R0185 R0351')}},
 'C9 computational cost': {**{r: 'yes' for r in S('R0160 R0277')}, **{r: 'no' for r in S('R0270')}},
}
NOTE = 'set by re-check after second-reviewer extraction check (3 Dec 2026)'
X = os.path.join(ROOT, 'Extraction', 'Extraction_A.xlsx')
wb = openpyxl.load_workbook(X); ws = wb['Extraction A']
h = [c.value for c in ws[1]]; col = {k: i + 1 for i, k in enumerate(h)}
n = 0
for r in range(2, ws.max_row + 1):
    rid = ws.cell(r, 1).value
    for k, d in SET.items():
        if rid in d and ws.cell(r, col[k]).value != d[rid]:
            ws.cell(r, col[k]).value = d[rid]; n += 1
            ev = k.split()[0] + ' evidence'
            if ev in col: ws.cell(r, col[ev]).value = NOTE
    ws.cell(r, col['rigor score (0-9)']).value = sum(str(ws.cell(r, col[k]).value) == 'yes' for k in h if re.match(r'C\d ', k) and 'evidence' not in k)
wb.save(X)
# descriptive coding fixes
V = os.path.join(ROOT, 'Protocol', 'scripts', 'verified_A.csv')
rows = list(csv.DictReader(open(V, encoding='utf-8')))
ARCH = {'R0065': 'CNN (DeepLabV3)', 'R0270': 'U-Net variant (multitask)', 'R0324': 'U-Net (plain)', 'R0375': 'U-Net (plain)'}
DIM = {'R0032': '2.5D', 'R0095': '2D', 'R0277': '2D+3D', 'R0375': '3D'}
for x in rows:
    x['architecture_family'] = ARCH.get(x['record_id'], x['architecture_family'])
    x['dimension'] = DIM.get(x['record_id'], x['dimension'])
w = csv.DictWriter(open(V, 'w', newline='', encoding='utf-8'), fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print('cells changed', n)
