"""Paired cluster bootstrap of review yield and two-order quota decomposition."""
import numpy as np
from queueprism.core import _encode_labels, _check, _orders, _slots, _resamples

def scan(bad, before, after, groups, strata, budgets, repeats=2000, seed=42, bootstrap_seed=None):
    """Return gains per 1000 requests, pointwise and across-budget intervals.

    Lower scores enter review first. Slots follow each draw's row count. Simultaneous
    bands apply separately to each component and one planned method comparison.
    """
    scores={'a':before,'b':after}
    y=_check(bad,scores,.25)
    n=len(y)
    g = _encode_labels(groups, 'group', n)
    s = _encode_labels(strata, 'stratum', n)
    b=np.asarray(budgets)
    if b.ndim!=1 or not len(b) or b.dtype.kind not in 'fiu' or not np.isfinite(b).all() or b.min()<0 or b.max()>1 or not (b[1:]>b[:-1]).all():
        raise ValueError('supply increasing fractions in [0,1]')
    _resamples(repeats)
    ng=g.max()+1
    if ng<2 or repeats<2:raise ValueError('too few groups or repeats')
    orders=list(_orders(scores,n,seed).values())
    pieces=[[(o[s[o]==i],np.flatnonzero(s[o]==i)) for i in range(s.max()+1)] for o in orders]
    def replay(w):
        # Each resampled row has integer multiplicity. Only split copies of
        # the boundary row, preserving the shared tie permutation.
        total=w.sum()
        k=np.array([_slots(total,r) for r in b],dtype=int)
        q=[]; curves=[]
        for order,parts in zip(orders,pieces):
            stop=np.searchsorted(w[order].cumsum(),k,side='left')
            remaining=k-np.r_[0,w[order].cumsum()][stop]
            loc=[]; c=[]
            for ix,positions in parts:
                sw=np.r_[0,w[ix].cumsum()]
                sy=np.r_[0,(w[ix]*y[ix]).cumsum()]
                local=sw[np.searchsorted(positions,stop)]+remaining*(s[order[stop]]==s[ix[0]])
                loc.append(local)
                c.append((sw,sy,y[ix]))
            q.append(loc);curves.append(c)
        def count(i,j):
            hit=np.zeros(len(k))
            for (sw,sy,t),slots in zip(curves[i],q[j]):
                h=np.searchsorted(sw[1:],slots)
                hit+=sy[h]+(slots-sw[h])*t[h]
            return hit
        a,c,d,e=count(0,0),count(1,0),count(0,1),count(1,1)
        rank=(c-a+e-d)/2
        return np.stack([e-a,c-a,rank,e-a-rank])*1000/total
    observed=replay(np.ones(n,int))
    rng=np.random.default_rng(seed if bootstrap_seed is None else bootstrap_seed)
    sample=np.array([replay(np.bincount(rng.integers(ng,size=ng),minlength=ng)[g]) for _ in range(repeats)])
    limits=np.percentile(sample,[2.5,97.5],axis=0)
    radius=np.quantile(np.max(abs(sample-observed),axis=2),.95,axis=0)
    rows=[]
    for i,key in enumerate(['net','fixed','ranking','allocation']):
        for j,rate in enumerate(b):
            v=observed[i,j]
            rows.append(dict(component=key,budget=float(rate),gain=v,low=limits[0,i,j],high=limits[1,i,j],band_low=v-radius[i],band_high=v+radius[i]))
    return rows
