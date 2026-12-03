"""Strand A data extraction, first pass: keyword evidence from the full texts.

Usage: python3 extract_A.py <raw_text_folder> <FT_Screening_A.csv> <out.csv>

For every included study it records candidate values and the sentence that supports
each appraisal criterion. The first pass is checked by hand; the checked sheet is the
one used in the review (Extraction_A.xlsx).
"""
import csv, re, sys, os

TXT, FT, OUT = sys.argv[1:4]
inc = [r for r in csv.DictReader(open(FT, encoding='utf-8')) if r['ft_decision'] == 'include']


def body_of(t):
    return re.split(r'\n\s*(References|REFERENCES|Bibliography|REFERENCE|Literature Cited)\s*\n', t)[0]


def sents(t):
    t = re.sub(r'-\n(?=[a-z])', '', t)
    t = re.sub(r'\s+', ' ', t)
    return re.split(r'(?<=[.!?])\s+(?=[A-Z(])', t)


def ev(ss, pat, n=1):
    out = [s.strip()[:260] for s in ss if re.search(pat, s, re.I)]
    return ' || '.join(out[:n])


DATA = {
    'FaultSeg3D (Wu 2019 synthetic)': r'wu et al\.?,? \(?2019|faultseg3d|200 (pairs of )?synthetic|faultseg\b',
    'Thebe': r'thebe', 'F3 Netherlands': r'\bf3\b|netherlands', 'Kerry': r'\bkerry', 'Opunake': r'opunake',
    'Parihaka': r'parihaka', 'Clyde': r'\bclyde', 'Costa Rica': r'costa rica', 'Groningen': r'groningen',
    'Poseidon': r'poseidon', 'Penobscot': r'penobscot', 'Delft': r'\bdelft', 'SEAM': r'\bseam\b',
    'Mississippi': r'mississippi', 'Volve': r'\bvolve\b', 'Tarim': r'tarim', 'Sichuan': r'sichuan',
    'Bohai': r'bohai', 'Ordos': r'ordos', 'Browse Basin': r'browse basin', 'Taranaki': r'taranaki',
}
ARCH = [('foundation model / SAM', r'segment anything|\bsam\b|foundation model'),
        ('Mamba', r'mamba'), ('Kolmogorov-Arnold', r'kolmogorov|\bkan\b'),
        ('transformer', r'transformer|swin|\bvit\b|self-attention'),
        ('graph neural network', r'graph (convolutional|neural)|\bgnn\b|\bgcn\b'),
        ('GAN / diffusion', r'\bgan\b|generative adversarial|diffusion'),
        ('U-Net family', r'u-?net'), ('CNN', r'\bcnn\b|convolutional')]
LEARN = [('self-supervised / contrastive', r'self-supervised|contrastive|masked (image|autoencoder)|pre-?train'),
         ('semi / weakly supervised', r'semi-supervised|weakly supervised|pseudo-?label|sparse annotation|barely supervised|incomplete label'),
         ('active learning', r'active learning'), ('domain adaptation / transfer', r'domain adaptation|transfer learning|fine-?tun')]
CRIT = {
    'retrained_baselines': r'(re-?train|trained (all|each|the) (models|networks|baselines|methods)|same (training|experimental) (set|data|settings|conditions|protocol|configuration)|under (the )?same|identical (training|settings|conditions))',
    'repeated_runs': r'(\b(three|five|ten|3|5|10|\d+) (independent |random |repeated )?(runs|trials|seeds|repetitions)\b|random seeds|mean\s?±|± ?\d|standard deviation|\bstd\b)',
    'statistical_test': r'(t-test|wilcoxon|mann[- ]whitney|anova|p-?value|p ?[<=] ?0\.0|statistically significant|confidence interval|bootstrap)',
    'field_expert_labels': r'((manual(ly)?|expert|interpreter)[^.]{0,60}(label|annotat|interpret|picked)|(label|annotat)[^.]{0,40}(expert|interpreter|geolog))',
    'unseen_survey_test': r'(unseen|blind test|not (used|seen|included) (in|during|for) (the )?training|without (any )?(re-?training|fine-?tuning)|cross-(survey|domain|dataset)|generali[sz](e|ed|ation|ability) (to|on|across) (other|new|different|unseen|field))',
    'code_available': r'(github\.com|gitlab|zenodo\.org|code (is|are|will be) (publicly |openly |freely )?(available|released|accessible)|source code (is|are) available|available at https?://)',
    'ablation': r'ablation',
    'cost_reported': r'(flops|gflops|inference time|training time|number of (trainable )?parameters|params\b|memory (usage|consumption|footprint)|run ?time)',
}
rows = []
for r in inc:
    rid = r['record_id']
    t = open(os.path.join(TXT, rid + '.txt'), encoding='utf-8', errors='ignore').read()
    b = body_of(t); low = b.lower(); ss = sents(b)
    d3 = len(re.findall(r'\b3-?d\b|three-dimensional', low)); d25 = len(re.findall(r'2\.5-?d', low))
    title = r['title'].lower()
    dim = '3D' if ('3d' in title.replace('-', '') or 'three-dimensional' in title or d3 > 25) else ('2.5D' if d25 > 3 else ('2D' if d3 < 8 else '2D/3D unclear'))
    syn = len(re.findall(r'synthetic', low)); fld = len(re.findall(r'field data|real data|field seismic|real seismic|field survey', low))
    data = [k for k, p in DATA.items() if re.search(p, low)]
    arch = [k for k, p in ARCH if re.search(p, low)]
    learn = [k for k, p in LEARN if re.search(p, low)]
    mets = sorted(set(m.lower() for m in re.findall(r'\b(precision|recall|f1|iou|miou|dice|auc|ap|ods|ois|mcc|accuracy|ssim|hausdorff)\b', low)))
    row = dict(record_id=rid, title=r['title'][:150], dimension=dim,
               architecture=arch[0] if arch else '', other_architecture='; '.join(arch[1:4]),
               learning_regime='; '.join(learn) or 'supervised',
               training_data=('synthetic + field' if syn > 5 and fld > 3 else 'synthetic' if syn > 5 else 'field' if fld > 0 else 'unclear'),
               datasets='; '.join(data), metrics='; '.join(mets))
    for k, p in CRIT.items():
        e = ev(ss, p, 2)
        row[k] = 'yes?' if e else 'no?'
        row[k + '_evidence'] = e
    m = re.findall(r'https?://(?:github\.com|gitlab\.com|zenodo\.org)/[^\s)\]]+', b)
    row['repo_links'] = ' '.join(dict.fromkeys(m))[:300]
    rows.append(row)
with open(OUT, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows))
