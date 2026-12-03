"""Strand B extraction, first pass (keyword evidence) for the included studies.

Usage: python3 extract_B.py <raw_text_folder> <FT_Screening_B.csv> <TA_Screening.csv> <out.csv>
Every 'yes?' carries the supporting sentence so it can be checked by hand.
"""
import csv, re, sys, os

TXT, FT, TA, OUT = sys.argv[1:5]
inc = [r for r in csv.DictReader(open(FT, encoding='utf-8')) if r['ft_decision'] == 'include']
ta = {r['record_id']: r for r in csv.DictReader(open(TA, encoding='utf-8'))}


def sents(rid):
    t = open(os.path.join(TXT, rid + '.txt'), encoding='utf-8', errors='ignore').read()
    t = re.split(r'\n\s*(References|REFERENCES|Bibliography)\s*\n', t)[0]
    t = re.sub(r'-\n(?=[a-z])', '', t); t = re.sub(r'\s+', ' ', t)
    return t, re.split(r'(?<=[.!?])\s+(?=[A-Z(])', t)


def first(ss, p, skip=r'(future work|in the future|will be |could be|may be)'):
    for s in ss:
        if re.search(p, s, re.I) and not re.search(skip, s, re.I):
            return s[:240]
    return ''


FW = [('PennyLane', r'pennylane'), ('Qiskit', r'qiskit'), ('TensorFlow Quantum', r'tensorflow quantum|\btfq\b'),
      ('Cirq', r'\bcirq\b'), ('D-Wave', r'd-?wave'), ('TorchQuantum', r'torchquantum'), ('CUDA-Q', r'cuda-?q'),
      ('Strawberry Fields', r'strawberry fields'), ('MindQuantum', r'mindquantum'), ('Qibo', r'\bqibo\b')]
COMP = [('quantum annealing / QUBO', r'anneal|qubo|d-?wave'),
        ('quantum kernel / QSVM', r'quantum kernel|qsvm|qsvc|quantum support vector|projected quantum kernel'),
        ('quanvolution', r'quanvolution|quanvolutional|quantum convolution(al)? (layer|filter|kernel)'),
        ('QCNN (fully quantum convolutional circuit)', r'\bqcnn\b|quantum convolutional neural network'),
        ('quantum GAN / generative', r'quantum gan|\bqgan\b|quantum generative|quantum diffusion|quantum boltzmann'),
        ('variational circuit layer (VQC/PQC)', r'variational quantum|\bvqc\b|parameteri[sz]ed quantum circuit|\bpqc\b|quantum layer|dressed quantum|quantum neural network|\bqnn\b|hybrid quantum')]
TASK = [('segmentation', r'segmentation|u-?net|pixel-?wise|dice'), ('detection', r'object detection|yolo|bounding box'),
        ('generation / restoration', r'denois|super-?resolution|generation|synthesi[sz]|compression|restoration|reconstruction'),
        ('regression', r'regression|rmse|forecast'), ('classification', r'classif')]
DOM = [('seismic / geophysics', r'seismic|geophys'), ('remote sensing', r'remote sensing|satellite|sentinel|hyperspectral|multispectral|\bsar\b|earth observation|eurosat|aerial|uav'),
       ('industrial inspection', r'defect|crack|inspection|weld|wafer|manufactur|industrial'),
       ('medical', r'mri|\bct\b|x-?ray|patholog|tumou?r|cancer|lesion|retin|skin|medical|clinical|patient')]
CRIT = {
    'real_hardware': r'(ibm[_ ]?(q|quantum)?[_ ]?(brisbane|kyiv|sherbrooke|osaka|kyoto|torino|marrakesh|nairobi|lagos|perth|cairo|hanoi|lima|manila|quito|belem|jakarta|eagle|heron|falcon)|real (quantum )?(hardware|device|processor|qpu|quantum computer)|on (a |the )?(physical|actual) quantum|ionq|rigetti|quantinuum|d-?wave (advantage|2000q)|executed on (an? )?(ibm|quantum (processor|computer|hardware)))',
    'noise_studied': r'(noise model|noisy simulat|depolari[sz]|amplitude damping|readout error|shot noise|finite shots|decoherence|nisq noise|noise robustness)',
    'gradient_rule': r'(parameter[- ]shift|adjoint (method|differentiation)|backprop\w* through (the )?(quantum|simulat)|finite[- ]difference|spsa)',
    'param_matched_control': r'(same (number of|parameter)|similar number of parameters|parameter[- ]matched|matched (number of )?parameters|equal number of (trainable )?parameters|comparable (number of )?parameters|identical (architecture|backbone) (but|without|except)|replac\w+ the quantum (layer|circuit) (with|by) (a )?classical)',
    'repeated_runs': r'(random seeds|different seeds|independent (runs|trials)|repeated (\w+ )?(three|five|ten|\d+) times|(three|five|ten|\d+) (independent |repeated )?(runs|trials)|cross-validation|k-?fold|mean ?± ?|\d\.\d+ ?± ?\d)',
    'statistical_test': r'(t-test|wilcoxon|mcnemar|mann[- ]whitney|anova|p-?value|p ?[<=] ?0\.0|statistically significant|confidence interval|bootstrap)',
    'public_benchmark': r'(eurosat|uc ?merced|indian pines|pavia|salinas|brats|isic|ham10000|chestx|chest x-ray|kaggle|medmnist|figshare|sentinel-2|lidc|ddsm|mias|bach|breakhis|aptos|messidor|oasis|adni|thebe|faultseg|neu-?det|mvtec|magnetic tile|sdnet|public(ly)? (available )?data ?set|open-?source data ?set)',
    'code_available': r'(github\.com|gitlab|zenodo\.org|code (is|are|will be) (publicly |openly |freely )?(available|released|accessible)|source code (is|are) available)',
}
rows = []
for r in inc:
    rid = r['record_id']; full, ss = sents(rid); low = full.lower()
    qn = sorted({int(x) for x in re.findall(r'\b(\d{1,3})[- ]qubits?\b', low) if 0 < int(x) <= 200})
    row = dict(record_id=rid, title=ta[rid]['title'][:150], year=ta[rid]['year'], peer_reviewed=ta[rid]['peer_reviewed'],
               domain=next((k for k, p in DOM if re.search(p, ta[rid]['title'].lower() + ' ' + (ta[rid]['abstract'] or '').lower())), ''),
               task=next((k for k, p in TASK if re.search(p, ta[rid]['title'].lower() + ' ' + (ta[rid]['abstract'] or '').lower())), ''),
               quantum_component='; '.join(k for k, p in COMP if re.search(p, low))[:150],
               framework='; '.join(k for k, p in FW if re.search(p, low)),
               qubits_mentioned=', '.join(map(str, qn[:6])))
    for k, p in CRIT.items():
        e = first(ss, p)
        row[k] = 'yes?' if e else 'no?'; row[k + '_evidence'] = e
    rows.append(row)
with open(OUT, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows))
