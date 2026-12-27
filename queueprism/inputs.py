"""Strict keyed CSV alignment. No inner joins or implicit row deletion."""
import csv, math
from pathlib import Path

def _read(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as stream:
        reader=csv.reader(stream,strict=True)
        header=next(reader,[])
        if not header or len(header)!=len(set(header)) or any(not k or k.strip()!=k for k in header):
            raise ValueError('missing, duplicate or padded column')
        rows=[]
        for i,r in enumerate(reader,2):
            if len(r)!=len(header) or any(not k or k.strip()!=k for k in r):
                raise ValueError(f'incomplete or padded row {i}')
            rows.append(dict(zip(header,r)))
    if not rows:
        raise ValueError('empty input')
    return header,rows

def _by_id(rows):
    mapping={r['id']:r for r in rows}
    if len(mapping)!=len(rows):
        raise ValueError('duplicate id')
    return mapping

def load(path,extra=()):
    h,rows=_read(path)
    if h[:4]!=['id','bad','group','stratum']:
        raise ValueError('expected id,bad,group,stratum followed by scores')
    index=_by_id(rows)
    names=h[4:]
    for file in extra:
        cols,other=_read(file)
        if cols[0]!='id' or len(cols)<2 or set(cols[1:]).intersection(h+names):
            raise ValueError('expected id and new score names only')
        addition=_by_id(other)
        if addition.keys()!=index.keys():
            raise ValueError('unmatched id sets')
        for key,r in index.items():
            r.update(addition[key])
        names.extend(cols[1:])
    ordered=[index[i] for i in sorted(index)]
    if not names or any(r['bad'] not in ('0','1') for r in ordered):
        raise ValueError('need scores and binary 0/1 labels')
    scores={k:[float(r[k]) for r in ordered] for k in names}
    if any(not math.isfinite(v) for col in scores.values() for v in col):
        raise ValueError('nonfinite score')
    return ([int(r['bad']) for r in ordered],scores,
            [r['group'] for r in ordered],[r['stratum'] for r in ordered])
