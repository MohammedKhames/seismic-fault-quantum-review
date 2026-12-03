"""Full-text indicators to support full-text screening and data extraction.
Usage: python3 ft_indicators.py <text_folder> <TA_Screening.csv> <out.csv>
Each indicator is a keyword signal only; every decision is checked by reading the paper."""
import csv, os, re, sys
TXT, TA, OUT = sys.argv[1:4]
ta = {r['record_id']: r for r in csv.DictReader(open(TA, encoding='utf-8'))}
P = {
 'metric': r'\bprecision\b|\brecall\b|\bf1\b|f1-score|f-score|f-measure|\biou\b|intersection over union|\bdice\b|\bauc\b|\bods\b|\bois\b|\bmcc\b|accuracy',
 'dl': r'neural network|deep learning|\bcnn\b|u-net|unet|transformer|convolutional',
 'fault': r'\bfaults?\b',
 'dim3': r'\b3-?d\b|three-dimensional|volume',
 'synthetic': r'synthetic',
 'faultseg3d': r'wu et al\.?,? ?\(?2019|faultseg|200 (synthetic|pairs)|faultseg3d',
 'thebe': r'thebe',
 'f3': r'\bf3\b|netherlands',
 'kerry': r'kerry|opunake|taranaki',
 'code': r'github|gitlab|zenodo|code (is|are) (publicly )?available|available at https?',
 'runs': r'standard deviation|\bstd\b|±|mean of (three|five|ten|\d+) runs|random seeds?|repeated (\w+ )?times|(three|five|ten|\d+) (independent )?runs',
 'stats': r't-test|wilcoxon|p-value|p ?< ?0\.0|statistically significant|anova|mann-whitney',
 'ablation': r'ablation',
 'cost': r'flops|inference time|training time|number of parameters|params|gpu',
 'field': r'field data|real data|field seismic|real seismic',
}
rows = []
for f in sorted(os.listdir(TXT)):
    rid = f[:-4]; t = open(os.path.join(TXT, f), encoding='utf-8', errors='ignore').read()
    body = re.split(r'\n\s*(References|REFERENCES|Bibliography)\s*\n', t)[0]
    low = body.lower()
    cjk = len(re.findall(r'[一-鿿]', t)); n = max(len(t), 1)
    r = dict(record_id=rid, title=ta[rid]['title'][:120], doc_type=ta[rid]['doc_type'], pages=t.count('\f') + 1,
             words=len(body.split()), cjk_share=round(cjk / n, 3))
    for k, p in P.items():
        r[k] = len(re.findall(p, low))
    m = re.search(r'abstract[:.\s—-]*(.{0,900})', low, re.S)
    r['abstract_start'] = re.sub(r'\s+', ' ', m.group(1))[:500] if m else re.sub(r'\s+', ' ', low[:500])
    rows.append(r)
with open(OUT, 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows))
