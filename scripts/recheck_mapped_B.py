"""Re-check of the strand B records mapped from abstracts (amendment 7, 3 Dec 2026).

The round-2 second-reviewer screening found 6 of 48 sampled mapped records outside the protocol.
All 435 mapped records were then screened again by Reviewer 1: keyword flags (signals, reviews,
generic benchmarks, other domains, no learned model) followed by reading the full abstract of every
flagged or ambiguous record, and the titles of all others. Records excluded here move from
'mapped' to 'excluded at title and abstract'. Usage: python3 recheck_mapped_B.py <review_folder>
"""
import csv, os, sys
ROOT = sys.argv[1]
REASON = {'XB1': 'not image or image-derived data (signals, tabular, communications, physics, chemistry)',
          'XB2': 'no quantum model (quantum-inspired or classical only)',
          'XB3': 'generic benchmark only (MNIST, CIFAR, Fashion-MNIST, cats/dogs, iris) or no application domain',
          'XB4': 'no learned model (quantum optimization, inversion, reconstruction or hardware)',
          'XB5': 'application domain outside protocol (faces, vehicles, plants, astronomy, particle physics, other)',
          'X3': 'review, survey, overview or opinion'}
EX = {
 'XB1': 'R0696 R0927 R1122 R1178 R1755 R1231 R1009 R1798 R0660 R1731 R2003 R2021',
 'XB2': 'R0736 R1820',
 'XB3': 'R0408 R0486 R0591 R0650 R1013 R1216 R1423 R1475 R1566 R1652 R1802 R1838 R2001 R0526 R0703 R0716 R0782 R1557 R1666',
 'XB4': 'R1320 R1242 R1784 R1794',
 'XB5': 'R0622 R0911 R1071 R1255 R1903 R1941',
 'X3': 'R0860 R0918 R1138 R1167 R1237 R1313 R1328 R1471 R1904 R0589 R0937 R1005 R1031'}
CODE = {i: c for c, ids in EX.items() for i in ids.split()}
F = os.path.join(ROOT, 'Screening', 'TA_Screening_2026-11-23.csv')
rows = list(csv.DictReader(open(F, encoding='utf-8')))
log = []
for r in rows:
    c = CODE.get(r['record_id'])
    if not c:
        continue
    assert r['ft_track'] == 'map from abstract', r['record_id']
    log.append({'record_id': r['record_id'], 'title': r['title'], 'before': r['ta_decision'], 'after': c, 'reason': REASON[c]})
    r.update(ta_decision=c, ta_reason=REASON[c], decided_by='recheck (amendment 7)', to_full_text='False', ft_track='')
with open(F, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
with open(os.path.join(ROOT, 'Screening', 'Recheck_Mapped_B_2026-12-03.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(log[0])); w.writeheader(); w.writerows(log)
print(len(log), 'records excluded;', sum(r['ft_track'] == 'map from abstract' for r in rows), 'remain mapped')
