"""Figures for the systematic review manuscript (all numbers read from the review files)."""
import csv, collections, openpyxl, re
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

D = 'data/'; O = 'figs/'  # input folder (extraction and PRISMA files) and output folder
BLUE, ORANGE, AQUA, GRAY, INK, INK2 = '#257de0', '#f47230', '#00b894', '#c9c9c9', '#191919', '#666666'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.edgecolor': INK2, 'axes.labelcolor': INK,
                     'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False})


def sheet(f, s):
    ws = openpyxl.load_workbook(D + f, data_only=True)[s]
    h = [c.value for c in ws[1]]
    return [dict(zip(h, [c.value for c in r])) for r in ws.iter_rows(min_row=2)]


A = sheet('Extraction_A.xlsx', 'Extraction A'); B = sheet('Extraction_B.xlsx', 'Extraction B')
M = sheet('Mapping_B_medical_abstracts.xlsx', 'Mapping')
P = {r['stage']: r for r in csv.DictReader(open(D + 'PRISMA_Counts.csv', encoding='utf-8'))}
g = lambda stage, col: P[stage][col]

# ---------- Figure 1: PRISMA 2020 flow ----------
fig, ax = plt.subplots(figsize=(7.2, 8.6)); ax.set_xlim(0, 100); ax.set_ylim(0, 112); ax.axis('off')


def box(x, y, w, h, txt, fc='#ffffff', bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.4,rounding_size=1.2', fc=fc, ec=INK2, lw=0.8))
    ax.text(x + w / 2, y + h / 2, txt, ha='center', va='center', fontsize=7.4, color=INK, fontweight='bold' if bold else 'normal', linespacing=1.35)


def arrow(x1, y1, x2, y2):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle='-|>', color=INK2, lw=0.8))


for y, lab in [(99, 'Identification'), (77, 'Screening'), (40, 'Eligibility'), (8, 'Included')]:
    ax.text(1, y, lab, rotation=90, va='center', ha='left', fontsize=8, color=INK2, fontweight='bold')
box(6, 92, 54, 16, 'Records identified (search 23 Nov 2026)\n'
    f'Scopus: A {g("Records identified: Scopus","strand_A")}, B {g("Records identified: Scopus","strand_B")}\n'
    f'OpenAlex: A {g("Records identified: OpenAlex","strand_A")}, B {g("Records identified: OpenAlex","strand_B")}\n'
    f'arXiv: A {g("Records identified: arXiv","strand_A")}, B {g("Records identified: arXiv","strand_B")}\n'
    f'Total: {g("Records identified: all","total")}')
box(66, 94, 32, 12, f'Duplicates removed: {g("Duplicates removed","total")}\n(DOI 687, exact title 87,\nnear-identical title 4)')
arrow(60, 100, 66, 100)
box(6, 70, 54, 14, f'Records screened (title and abstract): {g("Records screened (title and abstract)","total")}\n'
    f'Strand A: {g("Records screened (title and abstract)","strand_A")}   Strand B: {g("Records screened (title and abstract)","strand_B")}')
arrow(33, 92, 33, 84)
box(66, 60, 32, 32, 'Records excluded: ' + g('Records excluded at title and abstract', 'total') + '\n'
    'A: not fault interpretation 121,\nno deep learning 19, review 18,\nbook 6\n'
    'B: generic benchmark 241,\nnot image data 218, review 158,\nno learned model 89,\nno quantum model 75,\noutside domain 74, book 45')
arrow(60, 77, 66, 77)
box(6, 48.5, 54, 14.5, f'Records passing screening: {int(g("Reports sought for retrieval","total")):,}\n'
    f'Strand B medical image classification\nmapped from abstracts only: {g("Strand B records mapped from abstract only (amendment 5)","total")}\n(amendment 5; 56 removed by\nthe re-check, amendment 7)', fc='#f4f8fd')
arrow(33, 70, 33, 62)
box(6, 32, 54, 13, f'Reports sought for retrieval: {g("Reports sought for full text after amendment 5","total")}\n'
    f'Strand A: {g("Reports sought for full text after amendment 5","strand_A")}   Strand B: {g("Reports sought for full text after amendment 5","strand_B")}')
arrow(33, 50, 33, 45)
box(66, 33, 32, 11, f'Reports not retrieved: {g("Reports not retrieved","total")}\n(A {g("Reports not retrieved","strand_A")}, B {g("Reports not retrieved","strand_B")}; mostly outside\nthe institutional subscription)')
arrow(60, 38.5, 66, 38.5)
box(6, 16, 54, 11, f'Reports assessed for eligibility: {g("Reports assessed for eligibility","total")}\n'
    f'Strand A: {g("Reports assessed for eligibility","strand_A")}   Strand B: {g("Reports assessed for eligibility","strand_B")}')
arrow(33, 32, 33, 27)
box(66, 10.5, 32, 21, 'Reports excluded: ' + g('Reports excluded (with reasons)', 'total') + '\n'
    'A: no quantitative evaluation 17,\nnot DL fault interpretation 4,\nnot in English 2, duplicate 1\n'
    'B: no quantitative evaluation 10,\nno quantum model 8,\nnot image data 7, other 13')
arrow(60, 21.5, 66, 21.5)
box(6, 1, 54, 10, f'Studies included: {g("Studies included","total")}\n'
    f'Strand A: {g("Studies included","strand_A")}   Strand B: {g("Studies included","strand_B")} (+{g("Strand B records mapped from abstract only (amendment 5)","total")} mapped)', fc='#eaf3fd', bold=True)
arrow(33, 16, 33, 11)
plt.savefig(O + 'Fig1_PRISMA.png', dpi=300, bbox_inches='tight'); plt.close()

# ---------- Figure 2: studies per year ----------
yrs = ['2023', '2024', '2025', '2026']
ca = collections.Counter(str(r['year']) for r in A); cb = collections.Counter(str(r['year']) for r in B)
cm = collections.Counter(str(r['year']) for r in M)
fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.6), sharey=False)
for axx, c, col, t in zip(axs, [ca, cb, cm], [BLUE, ORANGE, AQUA],
                          ['Strand A: seismic fault DL\n(included, n=%d)' % len(A), 'Strand B: quantum imaging\n(included, n=%d)' % len(B),
                           'Strand B: medical classification\n(mapped, n=%d)' % len(M)]):
    v = [c[y] for y in yrs]
    bars = axx.bar(yrs, v, color=col, width=0.62, edgecolor='white', linewidth=2)
    for b_, n in zip(bars, v):
        axx.text(b_.get_x() + b_.get_width() / 2, n, str(n), ha='center', va='bottom', fontsize=8, color=INK)
    axx.set_title(t, fontsize=8.5, color=INK); axx.set_ylim(0, max(v) * 1.18); axx.yaxis.grid(True, color='#eeeeee'); axx.set_axisbelow(True)
axs[0].set_ylabel('Studies')
fig.text(0.5, -0.04, '2026 counts cover January to 23 November; 1, 3 and 4 records dated 2027 (in press) are not shown.', ha='center', fontsize=7, color=INK2)
plt.tight_layout(); plt.savefig(O + 'Fig2_years.png', dpi=300, bbox_inches='tight'); plt.close()

# ---------- Figure 3: strand A architecture and contribution ----------
def fam(a):
    a = a.lower()
    if 'u-net' in a or 'mamba + u-net' in a: return 'U-Net family'
    if 'transformer' in a: return 'Transformer or CNN-Transformer'
    if 'foundation' in a: return 'Foundation model (incl. SAM)'
    if 'gan' in a or 'diffusion' in a or 'synthesis' in a: return 'Generative / data synthesis'
    if 'several' in a: return 'Several (comparison)'
    if 'graph' in a: return 'Graph neural network'
    return 'Other CNN'
fa = collections.Counter(fam(r['architecture family (checked)']) for r in A)
ct = collections.Counter(r['contribution type (checked)'].split(' (')[0] for r in A)
fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.8))
for axx, c, t in [(axs[0], fa, 'Architecture family'), (axs[1], ct, 'Type of contribution')]:
    items = c.most_common()[::-1]
    bars = axx.barh([k for k, _ in items], [v for _, v in items], color=BLUE, height=0.6, edgecolor='white', linewidth=2)
    for b_, (_, v) in zip(bars, items):
        axx.text(v + 0.6, b_.get_y() + b_.get_height() / 2, f'{v} ({100 * v / len(A):.0f}%)', va='center', fontsize=7.5, color=INK)
    axx.set_title(t, fontsize=9, color=INK); axx.set_xlim(0, max(c.values()) * 1.35); axx.tick_params(axis='y', labelsize=7.5)
    axx.xaxis.grid(True, color='#eeeeee'); axx.set_axisbelow(True)
plt.tight_layout(); plt.savefig(O + 'Fig3_strandA_methods.png', dpi=300, bbox_inches='tight'); plt.close()

# ---------- Figure 4: rigor criteria ----------
CA = [('C1', 'Baselines trained under the same protocol', 'C1 baseline retrained under same protocol', 'rule'),
      ('C2', 'Repeated runs with variability', 'C2 repeated runs with variance', 'hand'),
      ('C3', 'Statistical test or interval', 'C3 statistical test', 'hand'),
      ('C4', 'Field data with expert labels', 'C4 field data with expert labels', 'rule'),
      ('C5', 'Metrics on a survey not used in training', 'C5 test on survey not used in training', 'hand'),
      ('C6', 'Public benchmark', 'C6 public benchmark', 'rule'),
      ('C7', 'Own code released', 'C7 code available', 'hand'),
      ('C8', 'Ablation of proposed component', 'C8 ablation', 'rule'),
      ('C9', 'Computational cost reported', 'C9 computational cost', 'rule')]
CB = [('Q1', 'Run on real quantum hardware', 'Q1 real quantum hardware', 'hand'),
      ('Q2', 'Noise studied', 'Q2 noise studied (first pass)', 'rule'),
      ('Q3', 'Gradient method stated', 'Q3 gradient rule stated (first pass)', 'rule'),
      ('Q4', 'Parameter-matched classical control', 'Q4 parameter-matched classical control', 'hand'),
      ('Q5', 'Repeated runs or cross-validation', 'Q5 repeated runs or cross-validation', 'hand'),
      ('Q6', 'Statistical test or interval', 'Q6 statistical test', 'hand'),
      ('Q7', 'Named public dataset', 'Q7 public benchmark (first pass)', 'rule'),
      ('Q8', 'Own code released', 'Q8 code available', 'hand')]
fig, axs = plt.subplots(1, 2, figsize=(7.4, 3.5))
for axx, rows, crit, col, t in [(axs[0], A, CA, BLUE, f'Strand A (n={len(A)})'), (axs[1], B, CB, ORANGE, f'Strand B (n={len(B)})')]:
    labs, vals, hand = [], [], []
    for code, lab, key, how in crit:
        labs.append(f'{code} {lab}' + ('' if how == 'hand' else ' *')); vals.append(100 * sum(str(r[key]).startswith('yes') for r in rows) / len(rows)); hand.append(how == 'hand')
    labs, vals, hand = labs[::-1], vals[::-1], hand[::-1]
    bars = axx.barh(labs, vals, color=[col if h else '#ffffff' for h in hand], edgecolor=[col] * len(vals), linewidth=1.2, height=0.62, hatch=None)
    for b_, v, h in zip(bars, vals, hand):
        if not h: b_.set_hatch('////'); b_.set_edgecolor(col)
        axx.text(v + 1.5, b_.get_y() + b_.get_height() / 2, f'{v:.0f}%', va='center', fontsize=7.5, color=INK)
    axx.set_xlim(0, 105); axx.set_title(t, fontsize=9, color=INK); axx.tick_params(axis='y', labelsize=7.2)
    axx.set_xlabel('Studies meeting the criterion (%)'); axx.xaxis.grid(True, color='#eeeeee'); axx.set_axisbelow(True)
fig.text(0.01, -0.02, 'Solid bars: verified by reading the supporting passages. Hatched bars (*): coded by written rules from the full text; C1, C4, C6, Q2, Q3 and Q7 re-checked by reading.', fontsize=7, color=INK2)
plt.tight_layout(); plt.savefig(O + 'Fig4_rigor.png', dpi=300, bbox_inches='tight'); plt.close()

# ---------- Figure 5: verified-criteria score ----------
VA = [c[2] for c in CA if c[3] == 'hand']; VB = [c[2] for c in CB if c[3] == 'hand']
sa = collections.Counter(sum(str(r[k]).startswith('yes') for k in VA) for r in A)
sb = collections.Counter(sum(str(r[k]).startswith('yes') for k in VB) for r in B)
fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.5))
for axx, c, mx, col, t in [(axs[0], sa, len(VA), BLUE, f'Strand A: verified criteria C2, C3, C5, C7 (0-{len(VA)})'),
                           (axs[1], sb, len(VB), ORANGE, f'Strand B: verified criteria Q1, Q4, Q5, Q6, Q8 (0-{len(VB)})')]:
    xs = list(range(mx + 1)); v = [c[x] for x in xs]
    bars = axx.bar(xs, v, color=col, width=0.62, edgecolor='white', linewidth=2)
    for b_, n in zip(bars, v):
        axx.text(b_.get_x() + b_.get_width() / 2, n, str(n), ha='center', va='bottom', fontsize=8, color=INK)
    axx.set_xticks(xs); axx.set_title(t, fontsize=8.5, color=INK); axx.set_xlabel('Number of verified criteria met'); axx.set_ylim(0, max(v) * 1.18)
    axx.yaxis.grid(True, color='#eeeeee'); axx.set_axisbelow(True)
axs[0].set_ylabel('Studies')
plt.tight_layout(); plt.savefig(O + 'Fig5_scores.png', dpi=300, bbox_inches='tight'); plt.close()
print('A score', sorted(sa.items()), 'B score', sorted(sb.items()))
print('fam', fa.most_common()); print('ct', ct.most_common())
