"""Abstract-level mapping of the strand B records not taken to full text (amendment 5).
Usage: python3 map_B_abstracts.py <TA_Screening.csv> <out.xlsx>
Keyword coding of title + abstract only; categories are descriptive, not appraised."""
import csv, re, sys, collections
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
TA, OUT = sys.argv[1:3]
rows = [r for r in csv.DictReader(open(TA, encoding='utf-8')) if r.get('ft_track') == 'map from abstract']
MOD = [('MRI', r'\bmri\b|magnetic resonance'), ('CT', r'\bct\b|computed tomograph'), ('chest X-ray', r'chest x-?ray|\bcxr\b'),
       ('X-ray (other)', r'x-?ray|radiograph'), ('histopathology / microscopy', r'histopath|patholog|microscop|blood cell|leuk|malaria|cytolog'),
       ('dermoscopy / skin', r'dermoscop|skin|melanoma'), ('fundus / retina / OCT', r'fundus|retin|\boct\b|optical coherence'),
       ('mammography / breast', r'mammogra|breast'), ('ultrasound', r'ultrasound|sonograph|echocardi'), ('other / unspecified', r'.')]
ORG = [('brain', r'brain|alzheimer|dementia|glioma|tumou?r detection|parkinson|stroke|sclerosis'), ('lung / chest', r'lung|chest|pneumonia|covid|tubercul'),
       ('breast', r'breast|mammogra'), ('skin', r'skin|melanoma|dermo'), ('eye', r'retin|fundus|glaucoma|ocular|eye'),
       ('blood', r'blood|leuk|malaria'), ('other', r'.')]
TASK = [('segmentation', r'segment'), ('detection', r'detection of|object detection|yolo'), ('generation / restoration', r'image generation|generative|synthes|denois|super-?resolution|image compression|reconstruct')]
COMP = [('quantum annealing / QUBO', r'anneal|qubo|d-?wave'), ('quantum kernel / QSVM', r'quantum kernel|qsvm|qsvc|quantum support vector'),
        ('quanvolution / QCNN', r'quanvolution|qcnn|quantum convolution'), ('quantum transfer learning', r'quantum transfer'),
        ('quantum GAN / generative', r'quantum gan|qgan|quantum generative'), ('variational circuit layer', r'variational|vqc|pqc|parameteri[sz]ed quantum|quantum layer|hybrid quantum|quantum neural')]
out = []
for r in rows:
    t = (r['title'] + ' . ' + (r['abstract'] or '')).lower()
    pick = lambda L: next(k for k, p in L if re.search(p, t)) if any(re.search(p, t) for k, p in L) else 'unspecified'
    out.append({'record_id': r['record_id'], 'year': r['year'], 'peer_reviewed': r['peer_reviewed'], 'title': r['title'],
                'modality': pick(MOD), 'organ / disease': pick(ORG), 'task': pick(TASK) if pick(TASK) != 'unspecified' else 'classification',
                'quantum component': pick(COMP),
                'hardware mentioned in abstract': 'yes' if re.search(r'ibm|ionq|rigetti|d-?wave|real quantum (hardware|device|computer)|quantum (processor|hardware)', t) else 'no',
                'framework in abstract': ', '.join(k for k, p in [('PennyLane', 'pennylane'), ('Qiskit', 'qiskit'), ('TFQ', 'tensorflow quantum'), ('Cirq', 'cirq')] if re.search(p, t)),
                'accuracy claim >= 99% in abstract': 'yes' if re.search(r'(99(\.\d+)? ?%|0\.99\d*|100 ?%)', t) else 'no'})
wb = Workbook(); s = wb.active; s.title = 'Summary'; d = wb.create_sheet('Mapping')
d.append(list(out[0]))
for o in out: d.append(list(o.values()))
for c in d[1]: c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='1F4E79')
d.column_dimensions['D'].width = 70; d.freeze_panes = 'E2'; d.auto_filter.ref = d.dimensions
line = 1; N = len(out)
s.cell(1, 1, f'Strand B, abstract-level map: {N} medical image-classification records (not appraised)').font = Font(bold=True, size=13); line = 3
for k in ['year', 'peer_reviewed', 'modality', 'organ / disease', 'task', 'quantum component', 'hardware mentioned in abstract', 'accuracy claim >= 99% in abstract']:
    s.cell(line, 1, k).font = Font(bold=True); line += 1
    for v, n in collections.Counter(o[k] for o in out).most_common():
        s.cell(line, 1, str(v)); s.cell(line, 2, n); s.cell(line, 3, f'{100*n/N:.0f}%'); line += 1
    line += 1
s.column_dimensions['A'].width = 50
wb.save(OUT)
for k in ['modality', 'organ / disease', 'task', 'quantum component', 'hardware mentioned in abstract', 'accuracy claim >= 99% in abstract', 'year']:
    print(k, dict(collections.Counter(o[k] for o in out).most_common()))
