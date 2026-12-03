"""Strand B appraisal sheet: first-pass extraction + hand-verified criteria -> Extraction_B.xlsx

Usage: python3 appraise_B_v4.py <review_folder>
v4 (3 Dec 2026): criteria re-checked on all included studies after the second-reviewer extraction check
(consensus rules; every change from v3 read in the full text). Run on a copy of the v3 output.
v3 (3 Dec 2026): adds the full-text exclusions found in the re-check after the second-reviewer screening
(amendment 7); domains that were inferred from text are read from the previous Extraction_B.xlsx.
Verified by reading the supporting passages (26 Nov 2026): real hardware, statistical test,
parameter-matched classical control, repeated runs, code. Noise, gradient rule, public
benchmark, framework, qubits, component and task are first-pass keyword coding.
"""
import csv, os, re, sys, collections
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

ROOT = sys.argv[1]
import openpyxl
_prev = openpyxl.load_workbook(os.path.join(ROOT, 'Extraction', 'Extraction_B.xlsx'))['Extraction B']
_h = [c.value for c in _prev[1]]
PREV_DOM = {r[0]: dict(zip(_h, r))['domain'] for r in _prev.iter_rows(min_row=2, values_only=True)}
DOM_FIX = {'R1976': 'medical (checked)'}  # also autonomous driving and faces; medical is the in-scope part
S = lambda s: set(s.split())
HW = S('R0423 R0543 R0572 R0604 R0678 R0683 R0714 R0740 R0788 R0917 R0943 R0955 R0990 R1017 R1021 R1194 R1936 R1966')
STATS = S('R0433 R0442 R0604 R0656 R0702 R1236 R1271 R1331 R1348 R1469 R1579 R1648 R1675 R1687 R1727 R1830 R1864 R2036 R2011 R1387')
PMATCH = S('R0656 R0679 R0899 R0982 R1000 R1211 R1327 R1332 R1544 R1554 R1727 R1789 R1864 R1935 R2020')
RUNS = S('R0423 R0463 R0488 R0604 R0641 R0656 R0679 R0683 R0694 R0699 R0702 R0704 R0740 R0747 R0776 R0801 R0887 R0899 R0935 R0982 R0990 R1014 R1021 R1081 R1082 R1101 R1121 R1128 R1186 R1194 R1211 R1236 R1259 R1332 R1394 R1415 R1418 R1448 R1519 R1521 R1535 R1536 R1554 R1579 R1603 R1636 R1645 R1675 R1698 R1705 R1761 R1767 R1789 R1830 R1879 R1935 R1936 R1976 R2036')
CODE = S('R0437 R0463 R0488 R0572 R0584 R0679 R0683 R0699 R0747 R0771 R0926 R0943 R0982 R1348 R1401 R1418 R1469 R1554 R1585 R1675 R1687 R1705 R1737 R1767')
LATE_EXCLUDE = {'R1408': 'FT3: numerical results are explicitly illustrative, not measured (found during extraction)',
    'R1608': 'XB3: MNIST digits 3 vs 8 only (re-check, amendment 7)',
    'R1418': 'XB3: MNIST, Fashion-MNIST and text data only, no application domain (re-check, amendment 7)',
    'R1115': 'X3: review (re-check, amendment 7)',
    'R1179': 'X3: literature review of 84 studies (re-check, amendment 7)',
    'R1348': 'XB4: quantum image representation/encoding, no learned model (re-check, amendment 7)',
    'R1981': 'XB4: QUBO segmentation by optimization, no learned model (re-check, amendment 7)',
    'R0584': 'XB1: tabular soil-temperature data, not images (re-check, amendment 7)',
    'R0772': 'XB1: tabular synthetic emission data, not images (re-check, amendment 7)',
    'R1803': 'XB1: synthetic sensor and vegetation-index data, not images (re-check, amendment 7)'}

# ---- v4 re-check after the second-reviewer extraction check (3 Dec 2026) ----
HW |= S('R0413 R0720 R0926 R1134 R1860 R1992 R1814')
STATS = (STATS - S('R0604')) | S('R0463 R1224 R1394 R1433 R1536 R1544 R1554 R1603 R1645 R1767 R1789 R1879 R1961 R1043')
PMATCH |= S('R0463 R1247 R1375 R1675 R1737 R2036 R0564 R0771 R1014 R1560 R1573 R1579 R1587 R1603 R1705 R1815 R1830 R1879')
RUNS |= S('R0442 R0413 R0422 R0559 R0678 R1020 R1080 R1092 R1104 R1185 R1224 R1387 R1433 R1435 R1544 R1560 R1687 R1727 R1773 R1815 R1961 R1966 R2011')
CODE |= S('R0678 R0695 R0827 R0899 R1092 R1206 R1435 R1448 R1648 R2026')
Q2_YES = S('R0463 R0617 R0738 R0740 R0926 R0943 R0990 R1266 R1387 R1433 R1544 R1585 R1603 R1618 R1636 R1654 R1727 R1879 R1966 R0604 R1014 R1017 R1394 R1814')
Q3_ADD = S('R0617 R0679 R0720 R0761 R0776 R1015 R1207 R1224 R1387 R1415 R1574 R1610 R1616 R1727 R1773 R2020')
Q3_DEL = S('R0423 R0899 R1331 R1687 R1815 R1950 R1961 R2002 R2026')
Q7_ADD = S('R0433 R0683 R0738 R0788 R0827 R1331 R1830 R2026 R2036 R1814')
Q7_DEL = S('R0542 R0990 R1014 R1092 R1134 R1155 R1579 R1587 R1961 R2020')
TASK_FIX = {'R0935': 'classification', 'R1117': 'generation / restoration', 'R1966': 'detection'}
LATE_EXCLUDE['R1814'] = 'XB3: Street View House Numbers digits only (second-reviewer extraction check)'

first = list(csv.DictReader(open(os.path.join(ROOT, 'Extraction', 'Extraction_B_firstpass.csv'), encoding='utf-8')))
DOM = [('seismic / geophysics', r'seismic|geophys'), ('remote sensing', r'remote sensing|satellite|sentinel|hyperspectral|multispectral|\bsar\b|earth observation|eurosat|aerial|uav'),
       ('industrial inspection', r'defect|crack|inspection|weld|wafer|manufactur'), ('medical', r'mri|\bct\b|x-?ray|patholog|tumou?r|cancer|lesion|retin|skin|medical|clinical')]
out = []
for r in first:
    rid = r['record_id']
    if rid in LATE_EXCLUDE:
        continue
    dom = DOM_FIX.get(rid) or r['domain'] or PREV_DOM[rid]
    o = {'record_id': rid, 'title': r['title'], 'year': r['year'], 'peer reviewed': r['peer_reviewed'], 'domain': dom,
         'task (first pass)': r['task'] or 'classification', 'quantum component (first pass)': r['quantum_component'],
         'framework (first pass)': r['framework'], 'qubit counts mentioned': r['qubits_mentioned'],
         'Q1 real quantum hardware': 'yes' if rid in HW else 'no (simulator)',
         'Q2 noise studied (first pass)': r['noise_studied'].rstrip('?'), 'Q2 evidence': r['noise_studied_evidence'],
         'Q3 gradient rule stated (first pass)': r['gradient_rule'].rstrip('?'), 'Q3 evidence': r['gradient_rule_evidence'],
         'Q4 parameter-matched classical control': 'yes' if rid in PMATCH else 'no',
         'Q5 repeated runs or cross-validation': 'yes' if rid in RUNS else 'no',
         'Q6 statistical test': 'yes' if rid in STATS else 'no',
         'Q7 public benchmark (first pass)': r['public_benchmark'].rstrip('?'), 'Q7 evidence': r['public_benchmark_evidence'],
         'Q8 code available': 'yes' if rid in CODE else 'no'}
    o['Q2 noise studied (first pass)'] = 'yes' if rid in Q2_YES else 'no'
    if rid in Q3_ADD: o['Q3 gradient rule stated (first pass)'] = 'yes'
    if rid in Q3_DEL: o['Q3 gradient rule stated (first pass)'] = 'no'
    if rid in Q7_ADD: o['Q7 public benchmark (first pass)'] = 'yes'
    if rid in Q7_DEL: o['Q7 public benchmark (first pass)'] = 'no'
    if rid in TASK_FIX: o['task (first pass)'] = TASK_FIX[rid]
    o['rigor score (0-8)'] = sum(o[k].startswith('yes') for k in o if re.match(r'Q\d ', k) and 'evidence' not in k)
    out.append(o)

X = os.path.join(ROOT, 'Extraction', 'Extraction_B.xlsx')
wb = Workbook(); sm = wb.active; sm.title = 'Summary'
ws = wb.create_sheet('Extraction B'); cols = list(out[0]); ws.append(cols)
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE  # strip control characters from PDF text
for o in out:
    ws.append([ILLEGAL_CHARACTERS_RE.sub('', v) if isinstance(v, str) else v for v in (o[c] for c in cols)])
for c in ws[1]:
    c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='1F4E79'); c.alignment = Alignment(wrap_text=True)
for col in ws.columns:
    ws.column_dimensions[col[0].column_letter].width = 45 if col[0].value in ('title',) or 'evidence' in col[0].value else 16
ws.freeze_panes = 'C2'; ws.auto_filter.ref = ws.dimensions
line = 1
N = len(out)


def block(title, counter):
    global line
    sm.cell(line, 1, title).font = Font(bold=True); line += 1
    for k, n in counter.most_common():
        sm.cell(line, 1, str(k)); sm.cell(line, 2, n); sm.cell(line, 3, f'{100 * n / N:.0f}%'); line += 1
    line += 1


sm.cell(line, 1, f'Strand B: {N} included studies (full-text track)').font = Font(bold=True, size=13); line += 2
block('Year', collections.Counter(str(o['year']) for o in out))
block('Peer reviewed', collections.Counter(o['peer reviewed'] for o in out))
block('Domain', collections.Counter(o['domain'].replace(' (from text)', '') for o in out))
block('Task (first pass)', collections.Counter(o['task (first pass)'] for o in out))
block('Framework mentioned (first pass; a study can use several)', collections.Counter(f for o in out for f in o['framework (first pass)'].split('; ') if f))
for k in cols:
    if re.match(r'Q\d ', k) and 'evidence' not in k:
        block(k, collections.Counter(o[k] for o in out))
block('Rigor score (0-8)', collections.Counter(o['rigor score (0-8)'] for o in out))
sm.column_dimensions['A'].width = 60
r = wb.create_sheet('Coding rules')
for i, l in enumerate([
    'Q1 yes: at least one experiment executed on a physical quantum processor or annealer (IBM, IonQ, D-Wave, AWS). Noisy simulators (e.g. FakeKyiv) count as no. Verified by hand.',
    'Q2 yes: quantum noise examined: noise-model simulation, varied shot counts, hardware noise effects or mitigation evaluated. Noise added to the images, or noise only mentioned, = no. Re-checked on all studies (3 Dec 2026).',
    'Q3 yes: the method used to train the quantum parameters is stated (parameter shift, adjoint, automatic differentiation/backpropagation through the circuit, SPSA, COBYLA, finite differences). Re-checked on all studies (3 Dec 2026).',
    'Q4 yes: classical control with matched parameter count or the quantum layer replaced by a classical one. Verified by hand.',
    'Q5 yes: training repeated over seeds/trials or k-fold cross-validation with averaged results. Verified by hand.',
    'Q6 yes: significance test, p-value, bootstrap or confidence interval on performance. Verified by hand.',
    'Q7 yes: a named public dataset. Imagery named only by sensor (Sentinel-2, WorldView-3, PRISMA, Capella, SEVIRI) = no. Re-checked on all studies (3 Dec 2026).', 'Q8 yes: the authors release their own code (link); "on request" = no. Verified by hand.',
    'R1408 was excluded during extraction: its numerical results are illustrative, not measured. R1814 was excluded after the second-reviewer check (SVHN digits only). Column names keep the label "first pass" for compatibility; Q2, Q3 and Q7 were re-checked on 3 Dec 2026.'], 1):
    r.cell(i, 1, l)
r.column_dimensions['A'].width = 160
wb.save(X)

# record the late exclusion in the full-text screening file
F = os.path.join(ROOT, 'Screening', 'Full-text', 'FT_Screening_B.csv')
fr = list(csv.DictReader(open(F, encoding='utf-8')))
for x in fr:
    if x['record_id'] in LATE_EXCLUDE:
        code = LATE_EXCLUDE[x['record_id']].split(':')[0]
        x['ft_decision'], x['ft_code'], x['ft_reason'] = 'exclude', code, LATE_EXCLUDE[x['record_id']]
with open(F, 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=list(fr[0])); w.writeheader(); w.writerows(fr)
for k in cols:
    if re.match(r'Q\d ', k) and 'evidence' not in k:
        print(k, dict(collections.Counter(o[k] for o in out)))
print('N', N, 'score', sorted(collections.Counter(o['rigor score (0-8)'] for o in out).items()))
