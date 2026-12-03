"""Second-reviewer title/abstract check, round 2 (round 1 = calibration).

Usage: python3 reviewer2_screening_round2.py <review_folder>
Draws a new blind, stratified random 10% sample that excludes every round-1 record, and
writes one sheet per strand with that strand's own question and exclusion codes.
"""
import csv, os, random, sys
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = sys.argv[1]
D = os.path.join(ROOT, 'Screening', 'Reviewer 2')
KEYD = os.path.join(D, 'Key (open only after finishing)')
rows = list(csv.DictReader(open(os.path.join(ROOT, 'Screening', 'TA_Screening_2026-11-23.csv'), encoding='utf-8')))
r1 = {r['record_id'] for r in csv.DictReader(open(os.path.join(KEYD, 'Second_Reviewer_Key_2026-11-23.csv'), encoding='utf-8'))}
pool = [r for r in rows if r['record_id'] not in r1]
random.seed(20261129)
groups = {}
for r in pool:
    groups.setdefault((r['strand'][0], r['to_full_text']), []).append(r)
sample = []
for (s, f), g in groups.items():
    n = max(1, round(0.10 * len([x for x in rows if x['strand'][0] == s and x['to_full_text'] == f])))
    sample += random.sample(g, min(n, len(g)))
random.shuffle(sample)

wb = openpyxl.Workbook(); h = wb.active; h.title = 'How to'
txt = [
 'Round 2 of the second-reviewer screening (new records; round 1 is kept as a calibration round)', '',
 'Read title and abstract only. Choose Include, Unclear or Exclude. If Exclude, choose the reason code. If unsure, choose Unclear.', '',
 'STRAND A sheet - the question: does the study use deep learning (classical, quantum OR hybrid) to detect, segment or interpret FAULTS in SEISMIC data?',
 '   Classical deep learning (U-Net, CNN, transformer) IS included. A study does NOT need anything quantum to be included in strand A.',
 '   X1 = not fault interpretation in seismic data (machine faults, earthquakes/seismicity, denoising, horizons only, other tasks)',
 '   X2 = no deep learning (seismic attributes, random forest/SVM, clustering only)', '   X3 = review or survey   X4 = book or book chapter', '',
 'STRAND B sheet - the question: does the model contain a quantum circuit, quantum kernel or quantum annealing, applied to images in MEDICAL, REMOTE-SENSING, INDUSTRIAL or SEISMIC applications?',
 '   Medical images (MRI, CT, X-ray, histopathology, skin, retina...) ARE inside the protocol. Satellite, aerial, hyperspectral, SAR images ARE inside the protocol.',
 '   XB5 is ONLY for other domains: faces, emotions, vehicles, animals, leaves/fruit photographed close up, astronomy, particle physics.',
 '   XB1 = data are not images (signals, EEG, tabular, communications, chemistry)   XB2 = no quantum model (classical or "quantum-inspired" only)',
 '   XB3 = only MNIST/CIFAR/Fashion-MNIST/cats-dogs, no application   XB4 = no learned model (only quantum optimization, inversion, reconstruction, hardware)',
 '   X3 = review or survey   X4 = book or book chapter', '',
 'Do not open the Key folder. Tell Reviewer 1 when finished.']
for i, l in enumerate(txt, 1):
    h.cell(i, 1, l)
h.cell(1, 1).font = Font(bold=True, size=13); h.column_dimensions['A'].width = 175
CODES = {'A': 'X1,X2,X3,X4', 'B': 'XB1,XB2,XB3,XB4,XB5,X3,X4'}
key = []
for s in 'AB':
    ws = wb.create_sheet(f'Strand {s}')
    ws.append(['record_id', 'year', 'title', 'abstract', 'decision', 'reason_code', 'note'])
    for r in [x for x in sample if x['strand'][0] == s]:
        ab = (r['abstract'] or '(no abstract)')[:3000]
        ws.append([r['record_id'], r['year'], r['title'], ab, '', '', ''])
        key.append({'record_id': r['record_id'], 'strand': s, 'ta_decision': r['ta_decision']})
    n = ws.max_row
    dv = DataValidation(type='list', formula1='"Include,Unclear,Exclude"', allow_blank=True); ws.add_data_validation(dv); dv.add(f'E2:E{n}')
    dv2 = DataValidation(type='list', formula1=f'"{CODES[s]}"', allow_blank=True); ws.add_data_validation(dv2); dv2.add(f'F2:F{n}')
    for c, w in zip('ABCDEFG', [9, 6, 50, 110, 12, 12, 25]):
        ws.column_dimensions[c].width = w
    for c in ws[1]:
        c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='1F4E79')
    for row in ws.iter_rows(min_row=2, max_col=4):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical='top')
    ws.freeze_panes = 'E2'
wb.save(os.path.join(D, 'Second_Reviewer_Screening_Round2.xlsx'))
with open(os.path.join(KEYD, 'Round2_Key.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['record_id', 'strand', 'ta_decision']); w.writeheader(); w.writerows(key)
import collections
print(len(sample), collections.Counter(k['strand'] for k in key), collections.Counter((k['strand'], k['ta_decision'] in ('I', 'U')) for k in key))
