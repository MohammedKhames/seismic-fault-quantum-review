"""Merge all search exports into one pool and remove duplicates.

Usage: python3 dedup.py <exports_dir> <out_dir>

Order of preference when records match: Scopus > OpenAlex > arXiv
(peer-reviewed metadata kept; an arXiv preprint of a published paper is an
earlier version of the same study and is dropped).

Matching rules, applied in order:
  1. same DOI (lower case, without https://doi.org/)
  2. same arXiv id (arXiv DOIs 10.48550/arXiv.X are mapped to the id)
  3. same normalized title (lower case, letters and digits only)
  4. fuzzy title: token-sort ratio >= 95 and |year difference| <= 1,
     titles of at least 30 normalized characters
A record found in both strands is kept once and tagged strand "A+B".
"""
import re, sys, os
import pandas as pd
from rapidfuzz import fuzz

src, out = sys.argv[1], sys.argv[2]
DATE = '2026-11-23'
RANK = {'Scopus': 0, 'OpenAlex': 1, 'arXiv': 2}


def ndoi(x):
    if not isinstance(x, str) or not x.strip():
        return ''
    x = x.strip().lower()
    x = re.sub(r'^https?://(dx\.)?doi\.org/', '', x)
    return x


def ntitle(x):
    if not isinstance(x, str):
        return ''
    x = re.sub(r'<[^>]+>', '', x)          # inline markup from some exports
    return re.sub(r'[^a-z0-9]', '', x.lower())


def arxiv_from_doi(d):
    m = re.match(r'10\.48550/arxiv\.(.+)$', d)
    return m.group(1) if m else ''


rows = []
for strand in 'AB':
    s = pd.read_csv(os.path.join(src, f'{strand}_Scopus_{DATE}.csv'))
    for _, r in s.iterrows():
        rows.append(dict(strand=strand, source='Scopus', source_id=r['EID'],
                         title=r['Title'], year=r['Year'], doi=ndoi(r['DOI']),
                         venue=r['Source title'], doc_type=r['Document Type'],
                         authors=r['Authors'], abstract=r['Abstract'],
                         keywords=r.get('Author Keywords', '')))
    o = pd.read_csv(os.path.join(src, f'{strand}_OpenAlex_{DATE}.csv'))
    for _, r in o.iterrows():
        rows.append(dict(strand=strand, source='OpenAlex', source_id=r['openalex_id'],
                         title=r['title'], year=r['year'], doi=ndoi(r['doi']),
                         venue=r['venue'], doc_type=r['type'],
                         authors=r['authors'], abstract=r['abstract'], keywords=''))
    a = pd.read_csv(os.path.join(src, f'{strand}_arXiv_{DATE}.csv'), dtype={'arxiv_id': str})
    for _, r in a.iterrows():
        rows.append(dict(strand=strand, source='arXiv', source_id=str(r['arxiv_id']),
                         title=r['title'], year=r['year'], doi=ndoi(r['doi']),
                         venue=r['journal_ref'] if isinstance(r['journal_ref'], str) else 'arXiv preprint',
                         doc_type='preprint', authors=r['authors'],
                         abstract=r['abstract'], keywords=r['categories']))

df = pd.DataFrame(rows)
df['ntitle'] = df.title.map(ntitle)
df['arxiv'] = [re.sub(r'v\d+$', '', sid.split('/abs/')[-1]) if src_ == 'arXiv' else arxiv_from_doi(d)
               for sid, src_, d in zip(df.source_id.astype(str), df.source, df.doi)]
df['rank'] = df.source.map(RANK)
df['has_abs'] = df.abstract.map(lambda x: isinstance(x, str) and len(x) > 50)
df = df.sort_values(['rank', 'has_abs'], ascending=[True, False]).reset_index(drop=True)
df['rec'] = range(len(df))

# union-find over matching records
parent = list(range(len(df)))
reason = [''] * len(df)


def find(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


def union(i, j, why):
    a, b = find(i), find(j)
    if a == b:
        return
    keep, drop = min(a, b), max(a, b)      # lower index = preferred source
    parent[drop] = keep
    if not reason[drop]:
        reason[drop] = why


REPO = ('10.48550/', '10.5281/zenodo', '10.34734/', '10.3204/pubdb', '10.13140/rg', '10.20944/preprints',
        '10.21203/rs', '10.2139/ssrn', '10.36227/techrxiv', '10.22541/au')


def compatible(i, j):
    """Two records with different, non-repository DOIs are separate publications
    (e.g. conference paper and later journal article); keep both for screening."""
    di, dj = df.at[i, 'doi'], df.at[j, 'doi']
    if not di or not dj or di == dj:
        return True
    return di.startswith(REPO) or dj.startswith(REPO)


for key, why in (('doi', 'DOI'), ('arxiv', 'arXiv id'), ('ntitle', 'exact title')):
    groups = {}
    for i, k in enumerate(df[key]):
        if not k or (key == 'ntitle' and len(k) < 30):
            continue
        groups.setdefault(k, []).append(i)
    for idx in groups.values():
        for x, j in enumerate(idx[1:], 1):
            for i in idx[:x]:
                if compatible(i, j):
                    union(i, j, why)
                    break

# fuzzy title pass on cluster representatives
reps = sorted({find(i) for i in range(len(df))})
fuzzy_pairs = []
for x, i in enumerate(reps):
    ti, yi = df.at[i, 'ntitle'], df.at[i, 'year']
    if len(ti) < 30:
        continue
    for j in reps[x + 1:]:
        tj = df.at[j, 'ntitle']
        if len(tj) < 30 or abs(len(ti) - len(tj)) > 0.1 * max(len(ti), len(tj)):
            continue
        try:
            if abs(int(yi) - int(df.at[j, 'year'])) > 1:
                continue
        except ValueError:
            pass
        if not compatible(i, j):
            continue
        s = fuzz.ratio(ti, tj)
        if s >= 95:
            fuzzy_pairs.append((df.at[i, 'title'], df.at[j, 'title'], round(s, 1)))
            union(i, j, f'fuzzy title ({s:.0f})')

df['cluster'] = [find(i) for i in range(len(df))]
df['dup_reason'] = reason

# cluster-level info: strands and sources covering each kept record
g = df.groupby('cluster')
strands = g.strand.agg(lambda s: '+'.join(sorted(set(s))))
sources = g.source.agg(lambda s: ';'.join(sorted(set(s), key=RANK.get)))
kept = df[df.rec == df.cluster].copy()
kept['strand'] = kept.cluster.map(strands)
kept['found_in'] = kept.cluster.map(sources)
# fill a missing abstract from a duplicate in the same cluster
for c, grp in g:
    if not kept.loc[kept.cluster == c, 'has_abs'].iloc[0]:
        alt = grp[grp.has_abs]
        if len(alt):
            kept.loc[kept.cluster == c, 'abstract'] = alt.abstract.iloc[0]
            kept.loc[kept.cluster == c, 'has_abs'] = True
kept['peer_reviewed'] = (kept.source != 'arXiv') & ~kept.doi.str.startswith(REPO)
kept = kept.sort_values(['strand', 'year', 'title'])
kept.insert(0, 'record_id', [f'R{i:04d}' for i in range(1, len(kept) + 1)])
cols = ['record_id', 'strand', 'found_in', 'source', 'source_id', 'peer_reviewed', 'year',
        'title', 'authors', 'venue', 'doc_type', 'doi', 'arxiv', 'abstract', 'keywords']
kept[cols].to_csv(os.path.join(out, f'Deduplicated_Records_{DATE}.csv'), index=False)

removed = df[df.rec != df.cluster].copy()
removed['kept_as'] = removed.cluster.map(dict(zip(kept.cluster, kept.record_id)))
removed[['kept_as', 'strand', 'source', 'source_id', 'dup_reason', 'year', 'title', 'doi']] \
    .to_csv(os.path.join(out, f'Duplicates_Removed_{DATE}.csv'), index=False)

# report
print('identified', len(df))
print(df.groupby(['strand', 'source']).size().to_string())
print('removed', len(removed), removed.dup_reason.str.replace(r' \(\d+\)', '', regex=True).value_counts().to_dict())
print('kept', len(kept))
print(kept.groupby(['strand', 'peer_reviewed']).size().to_string())
print('without abstract', (~kept.has_abs).sum())
print('fuzzy pairs', len(fuzzy_pairs))
for p in fuzzy_pairs:
    print('  ', p)
