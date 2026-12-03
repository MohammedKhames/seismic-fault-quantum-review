"""Strand A appraisal coding: applies written coding rules to the full texts and writes
Extraction_A.xlsx (one row per included study, with the supporting sentence for each
criterion). Hand-verified values (VERIFIED below) override the rules.

Usage: python3 code_A.py <raw_text_folder> <Extraction_A_firstpass.csv> <out.xlsx>
"""
import csv, re, sys, os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

TXT, FIRST, OUT = sys.argv[1:4]
rows = list(csv.DictReader(open(FIRST, encoding='utf-8')))

# hand-verified after reading the matching passages (26 Nov 2026)
RUNS_YES = {'R0071': '3 seeds', 'R0164': '5-fold cross-validation, mean ± sd', 'R0179': '10 independent trials',
            'R0184': 'mean ± sd reported', 'R0271': '3 seeds', 'R0303': 'mean of 3 trials', 'R0334': '3 seeds (ablation)',
            'R0338': '10 trials', 'R0346': 'mean ± sd reported', 'R0372': '3 seeds', 'R0384': 'multiple seeds, averaged'}
STATS_YES = {'R0272': '95% confidence intervals over 20 validation volumes',
             'R0320': 'significance test (p < 0.001) and Cohen d'}
C5_VERIFIED = {r: 'yes' for r in 'R0164 R0185 R0271 R0320 R0328 R0337 R0384'.split()}
C5_VERIFIED.update({r: 'same-survey hold-out only' for r in 'R0095 R0186 R0309 R0372'.split()})
CODE_YES = {'R0038', 'R0065', 'R0071', 'R0164', 'R0186', 'R0193', 'R0253', 'R0260', 'R0277', 'R0297', 'R0309',
            'R0317', 'R0320', 'R0384'}

RT = r'((same|identical) (training )?(data ?sets?|data|settings|conditions|configurations?|hyper-?parameters|protocol|splits|training (data|set|settings|strategy|procedure|scheme))|trained (all|each|the|these) (models|networks|baselines|methods)|for (a )?fair comparison|retrain(ed)? (the |all |each )?(baseline|comparison|competing))'
CMP = r'(compar\w* (with|against|to)[^.]{0,80}(u-?net|faultseg|cnn|transformer|swin|deeplab|hrnet|fcn|v-?net|network|model|method))|outperform'
UNS = r'(unseen (survey|field|data ?set|volume)|held[- ]out (survey|field|data ?set|volume)|zero-shot|without (any )?(re-?training|fine-?tuning|additional training)|not (used|seen|involved|included) (in|during|for) (the )?training[^.]{0,40}(survey|data ?set|field|volume)|cross-(survey|domain|dataset)|another (survey|field|basin|work area))'
HOLD = r'(section|inline|crossline|profile|region|slice|part)s? (that (was|were) |which (was|were) )?not (used|seen|involved|included) (in|during|for) (the )?training|blind (test|section)'
FLD = r'(thebe|(manual(ly)?|expert|interpreter)[^.]{0,40}(mapped|labell?ed|annotated|interpreted|picked) faults?[^.]{0,80}(dice|iou|precision|recall|f1|accuracy|ground[- ]truth)|(dice|iou|precision|recall|f1)[^.]{0,80}(manual(ly)?|expert|interpreter)[^.]{0,30}(label|annotat|interpret|mapped))'
COST = r'(flops|gflops|inference time|training time|number of (trainable )?parameters|\bparams\b|parameter count|memory (usage|consumption|footprint)|runtime|run time)'


def sents(rid):
    t = open(os.path.join(TXT, rid + '.txt'), encoding='utf-8', errors='ignore').read()
    t = re.split(r'\n\s*(References|REFERENCES)\s*\n', t)[0]
    t = re.sub(r'-\n(?=[a-z])', '', t); t = re.sub(r'\s+', ' ', t)
    return re.split(r'(?<=[.!?])\s+(?=[A-Z(])', t)


SPEC = r'(future work|in the future|will (be )?|could |may |should |would )'


def first(ss, p, excl=None):
    for s in ss:
        if re.search(SPEC, s, re.I) and p in (UNS, HOLD, FLD):
            continue
        if re.search(p, s, re.I) and not (excl and re.search(excl, s, re.I)):
            return s[:250]
    return ''


out = []
for r in rows:
    rid = r['record_id']; ss = sents(rid)
    cmp_ = first(ss, CMP); rt = first(ss, RT, r'pre-?train')
    base = 'yes' if (rt and cmp_) else ('not stated' if cmp_ else 'no learned baseline')
    un = first(ss, UNS); ho = first(ss, HOLD)
    unseen = C5_VERIFIED.get(rid, 'no')   # rule hits were read one by one; only quantitative cross-survey tests count
    fl = first(ss, FLD)
    field = 'yes' if fl else 'no'
    abl = first(ss, r'ablation')
    cost = first(ss, COST)
    out.append({
        'record_id': rid, 'title': r['title'], 'dimension': r['dimension'], 'architecture (first pass)': r['architecture'],
        'other architecture terms': r['other_architecture'], 'learning regime': r['learning_regime'],
        'training data': r['training_data'], 'datasets named': r['datasets'], 'metrics named': r['metrics'],
        'C1 baseline retrained under same protocol': base, 'C1 evidence': rt or cmp_,
        'C2 repeated runs with variance': 'yes' if rid in RUNS_YES else 'no', 'C2 evidence': RUNS_YES.get(rid, ''),
        'C3 statistical test': 'yes' if rid in STATS_YES else 'no', 'C3 evidence': STATS_YES.get(rid, ''),
        'C4 field data with expert labels': field, 'C4 evidence': fl,
        'C5 test on survey not used in training': unseen, 'C5 evidence': un or ho,
        'C6 public benchmark': 'yes' if re.search(r'FaultSeg3D|Thebe|F3|Kerry', r['datasets']) else 'no',
        'C7 code available': 'yes' if rid in CODE_YES else 'no',
        'C8 ablation': 'yes' if abl else 'no', 'C8 evidence': abl,
        'C9 computational cost': 'yes' if cost else 'no', 'C9 evidence': cost,
    })
yes = lambda v: v == 'yes'
for o in out:
    o['rigor score (0-9)'] = sum(yes(o[k]) for k in o if re.match(r'C\d ', k) and 'evidence' not in k)

wb = Workbook(); ws = wb.active; ws.title = 'Extraction A'
cols = list(out[0]); ws.append(cols)
for o in out: ws.append([o[c] for c in cols])
for c in ws[1]:
    c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='1F4E79')
    c.alignment = Alignment(wrap_text=True, vertical='top')
for col in ws.columns:
    ws.column_dimensions[col[0].column_letter].width = 45 if 'evidence' in col[0].value or col[0].value == 'title' else 16
ws.freeze_panes = 'C2'; ws.auto_filter.ref = ws.dimensions
n = wb.create_sheet('Coding rules')
for i, l in enumerate([
    'C1 yes: the paper compares with at least one other learned model AND states that the compared models were trained on the same data/settings; "not stated": comparison without that statement; "no learned baseline": no comparison with another learned model.',
    'C2 yes: training repeated (seeds, trials or cross-validation folds) and variability reported. Verified by hand.',
    'C3 yes: significance test, p-value or confidence interval on the performance difference. Verified by hand.',
    'C4 yes: field (real) data with labels from Thebe or from manual/expert interpretation.',
    'C5 yes: metrics computed on a survey or dataset not used for training (visual results on another survey do not count); "same-survey hold-out only": held-out sections of the training survey. Verified by hand.',
    'C6 yes: FaultSeg3D, Thebe, F3 or Kerry used.', 'C7 yes: the authors release their own code (link or availability statement). Verified by hand; "available on request" = no.',
    'C8 yes: ablation of the proposed component reported.', 'C9 yes: parameters, FLOPs, time or memory reported.',
    'C1, C4, C6, C8, C9 are coded by rules on the full text with the supporting sentence shown (spot-checked on a random sample); C2, C3, C5, C7 were verified by reading the passages. Architecture and dimension columns are a first pass to be checked.'], 1):
    n.cell(i, 1, l)
n.column_dimensions['A'].width = 160
wb.save(OUT)
import collections
for k in cols:
    if re.match(r'C\d ', k) and 'evidence' not in k:
        print(k, dict(collections.Counter(o[k] for o in out)))
print('score', sorted(collections.Counter(o['rigor score (0-9)'] for o in out).items()))
