"""Fixed-budget review of candidate requests. Lower scores are reviewed first."""
import numpy as np
from decimal import Decimal

def _slots(n,rate):
    """Half up on the supplied decimal representation, including exact ties."""
    a,b=Decimal(str(rate)).as_integer_ratio()
    return (2*int(n)*a+b)//(2*b)

def _resamples(repeats):
    if not isinstance(repeats,(int,np.integer)) or repeats<2:
        raise ValueError('at least two integer draws required')


def _check(bad, scores, fraction):
    y = np.asarray(bad)
    if y.ndim != 1 or not y.size or y.dtype.kind not in 'biu' or not np.isin(y,[0,1]).all():
        raise ValueError('expected a nonempty binary vector')
    if isinstance(fraction,(bool,np.bool_)) or not isinstance(fraction,(int,float,np.integer,np.floating)) or not 0 <= fraction <= 1:
        raise ValueError('invalid budget')
    if not isinstance(scores,dict) or not scores:
        raise ValueError('no methods')
    for s in scores.values():
        v = np.asarray(s)
        if v.shape != y.shape or v.dtype.kind not in 'fiu' or not np.isfinite(v).all():
            raise ValueError('invalid scores')
    return y.astype(bool)

def _encode_labels(values, name, n):
    if isinstance(values, (str, bytes)) or not hasattr(values, '__len__') or len(values) != n:
        raise ValueError('misaligned ' + name)
    labels = {}
    codes = []
    for v in values:
        if isinstance(v, str) and v and v == v.strip():
            key = ('s', v)
        elif isinstance(v, (int, np.integer)) and not isinstance(v, (bool, np.bool_)):
            key = ('i', int(v))
        else:
            raise ValueError('invalid ' + name)
        codes.append(labels.setdefault(key, len(labels)))
    return np.asarray(codes)

def _orders(scores, n, seed):
    tie = np.random.default_rng(seed).permutation(n)
    return {k:np.lexsort((tie, v)) for k,v in scores.items()}

def evaluate(bad, scores, fraction, seed=42):
    """Return exact counts and the indices sent to review per method."""
    y = _check(bad,scores,fraction)
    k = _slots(len(y),fraction)
    out = {}
    for name, order in _orders(scores,len(y),seed).items():
        idx = order[:k]
        caught = int(y[idx].sum())
        out[name] = dict(review=k, caught=caught, leaked=int(y.sum())-caught,
                         kept=int((~y).sum())-k+caught, indices=idx)
    return out

def paired_ci(bad, scores, groups, fraction, baseline, repeats=2000, seed=42):
    """Cluster bootstrap. Return percentile intervals in leakage percentage points."""
    y = _check(bad,scores,fraction)
    _resamples(repeats)
    if baseline not in scores or repeats < 2 or not y.any():
        raise ValueError('check baseline, repeats, groups and positives')
    group = _encode_labels(groups, 'group', len(y))
    ng = int(group.max()) + 1
    if ng<2:
        raise ValueError('need at least two clusters')
    orders = _orders(scores,len(y),seed)
    rng = np.random.default_rng(seed)
    samples = {name:[] for name in scores}
    for _ in range(repeats):
        w = np.bincount(rng.integers(ng,size=ng),minlength=ng)[group]
        denom = w[y].sum()
        if not denom:
            continue
        k = _slots(w.sum(),fraction)
        leaks = {}
        for name,order in orders.items():
            weights = w[order]
            remaining = np.clip(weights.cumsum()-k,0,weights)
            leaks[name] = remaining[y[order]].sum()
        for name in scores:
            samples[name].append(100*(leaks[name]-leaks[baseline])/denom)
    if len(samples[baseline])<2:
        raise ValueError('too few valid draws')
    return {name:(*np.percentile(v,[2.5,97.5]),len(v)) for name,v in samples.items()}

def audit(bad, scores, groups, strata, fraction, baseline, repeats=2000, seed=42):
    """Contrast pooled reranking with baseline review quotas frozen by stratum."""
    rows = evaluate(bad,scores,fraction,seed)
    y = np.asarray(bad,dtype=bool)
    codes = _encode_labels(strata, 'stratum', len(y))
    ci = paired_ci(y,scores,groups,fraction,baseline,repeats,seed)
    ref = np.zeros(len(y),bool)
    ref[rows[baseline]['indices']] = True
    quotas = np.bincount(codes[ref],minlength=codes.max()+1)
    output = {}
    for key,order in _orders(scores,len(y),seed).items():
        left = quotas.copy()
        fixed = np.zeros(len(y),bool)
        for idx in order:
            g = codes[idx]
            if left[g]:
                fixed[idx] = True
                left[g] -= 1
        row = rows[key].copy()
        reviewed = np.zeros(len(y),bool)
        reviewed[row.pop('indices')] = True
        lo,hi,valid = ci[key]
        row.update(fixed_leaked=int((~fixed & y).sum()),
                   gained=int((reviewed & ~ref & y).sum()),
                   lost=int((ref & ~reviewed & y).sum()),
                   delta_pp=float(100*(row['leaked']-rows[baseline]['leaked'])/y.sum()),
                   low_pp=float(lo),high_pp=float(hi),valid_draws=valid)
        output[key] = row
    return output

def main():
    import argparse,json
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv')
    p.add_argument('--baseline',required=True)
    p.add_argument('--budget',type=float,default=.25)
    p.add_argument('--seed',type=int,default=42)
    p.add_argument('--scores',action='append',default=[],help='additional id-keyed score file')
    p.add_argument('--repeats',type=int,default=2000)
    a=p.parse_args()
    from queueprism.inputs import load
    data=load(a.csv,a.scores)
    if a.baseline not in data[1]:
        p.error('unknown baseline')
    print(json.dumps(audit(*data,a.budget,a.baseline,seed=a.seed,repeats=a.repeats),indent=2,allow_nan=False))

if __name__=='__main__':
    main()
