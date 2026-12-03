"""Build the blind second-reviewer extraction check (random 20% of included studies).

Usage: python3 reviewer2_extraction.py <review_folder>
Writes Extraction/Reviewer 2/Second_Reviewer_Extraction.xlsx (blank answer columns) and
Extraction/Reviewer 2/Key (open only after finishing)/Extraction_Key.csv (first reviewer's coding).
"""
import os, random, sys, csv
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = sys.argv[1]
OUTD = os.path.join(ROOT, 'Extraction', 'Reviewer 2'); KEYD = os.path.join(OUTD, 'Key (open only after finishing)')
os.makedirs(KEYD, exist_ok=True)
random.seed(20261126)


def load(name, sheet):
    ws = openpyxl.load_workbook(os.path.join(ROOT, 'Extraction', name))[sheet]
    h = [c.value for c in ws[1]]
    return [dict(zip(h, [c.value for c in r])) for r in ws.iter_rows(min_row=2)]


A = load('Extraction_A.xlsx', 'Extraction A'); B = load('Extraction_B.xlsx', 'Extraction B')
sa = sorted(random.sample(A, round(0.2 * len(A))), key=lambda r: r['record_id'])
sb = sorted(random.sample(B, round(0.2 * len(B))), key=lambda r: r['record_id'])

QA = [('Architecture family', 'arch', 'architecture family (checked)'),
      ('Input dimension', 'dim', 'dimension (checked)'),
      ('C1 Baselines trained under the same protocol (stated)', 'yn3', 'C1 baseline retrained under same protocol'),
      ('C2 Training repeated (seeds/trials/folds) with variability reported', 'yn', 'C2 repeated runs with variance'),
      ('C3 Statistical test or confidence interval on the difference', 'yn', 'C3 statistical test'),
      ('C4 Field data with expert/manual labels used for evaluation', 'yn', 'C4 field data with expert labels'),
      ('C5 Metrics on a survey not used for training', 'c5', 'C5 test on survey not used in training'),
      ('C6 Public benchmark (FaultSeg3D, Thebe, F3, Kerry)', 'yn', 'C6 public benchmark'),
      ('C7 Authors release their own code', 'yn', 'C7 code available'),
      ('C8 Ablation of the proposed component', 'yn', 'C8 ablation'),
      ('C9 Computational cost reported', 'yn', 'C9 computational cost')]
QB = [('Domain', 'domB', 'domain'),
      ('Task', 'task', 'task (first pass)'),
      ('Q1 Run on a real quantum processor/annealer', 'yn', 'Q1 real quantum hardware'),
      ('Q2 Noise studied (noise model, shots, robustness)', 'yn', 'Q2 noise studied (first pass)'),
      ('Q3 Gradient method stated', 'yn', 'Q3 gradient rule stated (first pass)'),
      ('Q4 Classical control with matched parameters', 'yn', 'Q4 parameter-matched classical control'),
      ('Q5 Training repeated or k-fold cross-validation', 'yn', 'Q5 repeated runs or cross-validation'),
      ('Q6 Statistical test or confidence interval', 'yn', 'Q6 statistical test'),
      ('Q7 Named public dataset', 'yn', 'Q7 public benchmark (first pass)'),
      ('Q8 Authors release their own code', 'yn', 'Q8 code available')]
LISTS = {'yn': 'yes,no', 'yn3': 'yes,not stated,no learned baseline', 'c5': 'yes,same-survey hold-out only,no',
         'dim': '2D,2.5D,3D,2D and 3D', 'arch': 'U-Net family,plain CNN,CNN-Transformer hybrid,Transformer,foundation model,GAN or diffusion,graph network,Mamba,other',
         'domB': 'medical,remote sensing,industrial inspection,seismic / geophysics', 'task': 'classification,segmentation,detection,generation / restoration,regression'}

wb = openpyxl.Workbook(); ins = wb.active; ins.title = 'How to'
lines = [
    'Second-reviewer check of data extraction (blind, random 20%)', '',
    'Sheet "Strand A": 18 seismic-fault studies. Sheet "Strand B": 39 quantum/hybrid imaging studies.',
    'For each study: click the PDF link, read the methods, experiments and results (abstract alone is not enough), then pick one answer per column from the drop-down list.',
    'Answer what the PAPER reports, not what you think it should have done. If something is not stated, answer "no".',
    'Use the "notes" column for anything unsure (page or table number helps).', '',
    'Definitions:',
    'C1 / Q4: yes only if the paper says the compared models were trained on the same data and settings (C1) or have a matched number of parameters / the quantum layer was replaced by a classical one (Q4).',
    'C2 / Q5: training repeated with different seeds, independent runs or k-fold folds, and the spread (± or std) or average is reported. Normalising data by mean and standard deviation does NOT count.',
    'C3 / Q6: a significance test (t-test, Wilcoxon, McNemar, ANOVA), p-value, bootstrap or confidence interval on performance.',
    'C4: metrics computed on real (field) seismic data with labels made by interpreters (e.g. Thebe, or manually picked faults).',
    'C5: metrics computed on a survey/dataset that was not used for training. Pictures on another survey without numbers = no. Held-out lines of the same survey = "same-survey hold-out only".',
    'C7 / Q8: the authors give a link to their OWN code. Links to someone else\'s code or to data = no. "Available on request" = no.',
    'Q1: an experiment actually executed on IBM, IonQ, D-Wave, Rigetti, AWS hardware. Noisy simulators (e.g. FakeKyiv) = no. Mentions of future hardware = no.',
    '', 'Do not open the "Key" folder until you have finished both sheets. Then tell Reviewer 1: agreement (Cohen\'s kappa) is computed per column and disagreements are resolved together.']
for i, l in enumerate(lines, 1):
    ins.cell(i, 1, l)
ins.cell(1, 1).font = Font(bold=True, size=13); ins.column_dimensions['A'].width = 170

key = []


def sheet(name, rows, Q, strand):
    ws = wb.create_sheet(name)
    hdr = ['record_id', 'title', 'PDF'] + [q[0] for q in Q] + ['notes']
    ws.append(hdr)
    for r in rows:
        ws.append([r['record_id'], r['title'], 'open PDF'] + [''] * len(Q) + [''])
        c = ws.cell(ws.max_row, 3); c.hyperlink = f'../../Full Texts/Strand {strand}/{r["record_id"]}.pdf'; c.style = 'Hyperlink'
        key.append({'strand': strand, 'record_id': r['record_id'], **{q[0]: r[q[2]] for q in Q}})
    n = ws.max_row
    for j, q in enumerate(Q, start=4):
        dv = DataValidation(type='list', formula1=f'"{LISTS[q[1]]}"', allow_blank=True); ws.add_data_validation(dv)
        col = openpyxl.utils.get_column_letter(j); dv.add(f'{col}2:{col}{n}')
        ws.column_dimensions[col].width = 18
    ws.column_dimensions['A'].width = 9; ws.column_dimensions['B'].width = 55; ws.column_dimensions['C'].width = 10
    ws.column_dimensions[openpyxl.utils.get_column_letter(len(hdr))].width = 30
    for c in ws[1]:
        c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='1F4E79'); c.alignment = Alignment(wrap_text=True, vertical='top')
    ws.row_dimensions[1].height = 75
    for row in ws.iter_rows(min_row=2, max_col=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical='top')
    ws.freeze_panes = 'D2'


sheet('Strand A', sa, QA, 'A'); sheet('Strand B', sb, QB, 'B')
wb.save(os.path.join(OUTD, 'Second_Reviewer_Extraction.xlsx'))
cols = sorted({k for r in key for k in r}, key=lambda k: (k not in ('strand', 'record_id'), k))
with open(os.path.join(KEYD, 'Extraction_Key.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(key)
print(len(sa), len(sb))
