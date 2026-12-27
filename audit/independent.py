"""Independent two-stratum wine oracle. No QueuePrism imports."""
import csv, sys
import numpy as np

def check(scores,grid):
    with open(scores) as f:
        rows=sorted(csv.DictReader(f),key=lambda r:r['id'])
    assert len({r['id'] for r in rows})==len(rows)==6497
    y=np.array([int(r['bad']) for r in rows])
    red=np.array([r['stratum']=='red' for r in rows])
    ids=list(dict.fromkeys(r['group'] for r in rows))
    gi={k:i for i,k in enumerate(ids)}
    groups=np.array([gi[r['group']] for r in rows])
    assert len(ids)==5318 and sum(y)==2384
    tie=np.random.default_rng(42).permutation(len(y))
    names=['Logistic','Forest','WithinRank','RoundedForest']
    orders=[np.array(sorted(range(len(y)),key=lambda i:(float(rows[i][name]),tie[i]))) for name in names]
    rates=np.arange(2,21)
    rng=np.random.default_rng(42)
    samples=[]; errors=[]; old_diff=0
    for run in range(2001):
        mult=np.ones(len(y),int) if not run else np.bincount(rng.choice(len(ids),len(ids)),minlength=len(ids))[groups]
        n=int(mult.sum())
        k=(rates*n+20)//40
        old_diff+=int(np.count_nonzero(k!=np.floor(rates/40*n+.5)))
        records=[]
        for order in orders:
            # Explicitly copy rows; split ranked lists by color, then index prefix sums.
            expanded=np.repeat(order,mult[order])
            mask=red[expanded]
            q=np.r_[0,np.cumsum(mask)][k]
            red_hit=np.r_[0,np.cumsum(y[expanded[mask]])]
            white_hit=np.r_[0,np.cumsum(y[expanded[~mask]])]
            def counts(r):return red_hit[r]+white_hit[k-r]
            d=counts(q)
            if not records:
                orig=(q,red_hit,white_hit,d)
                records.append(None)
            else:
                qa,ra,wa,a=orig
                b=counts(qa)
                c=ra[q]+wa[k-q]
                if not run:print(names[len(records)],'A B C D',*[int(v[8]) for v in [a,b,c,d]])
                # Split interaction equally between the two main effects.
                interaction=d-b-c+a
                records.append(np.stack([d-a,b-a,b-a+interaction/2,c-a+interaction/2]))
        arr=np.array(records[1:])
        samples.append(arr*1000/n)
        if run and mult@y:errors.append(-100*arr[:,0,8]/(mult@y))
    print('rounding mismatches in legacy draw grid',old_diff)
    print('leakage percentile limits',np.percentile(errors,[2.5,97.5],axis=0))
    point=samples[0]
    low,high=np.percentile(samples[1:],[2.5,97.5],axis=0)
    radius=np.percentile(abs(np.array(samples[1:])-point).max(axis=3),95,axis=0)[:,:,None]
    expected=np.stack([point,low,high,point-radius,point+radius],axis=-1)
    with open(grid) as f:actual=list(csv.DictReader(f))
    assert len(actual)==228
    for i,r in enumerate(actual):
        j,t=divmod(i,76);c,k=divmod(t,19)
        assert (r['method'],r['component'],float(r['budget']))==(names[j+1],['net','fixed','ranking','allocation'][c],rates[k]/40)
        np.testing.assert_allclose([float(r[key]) for key in ['gain','low','high','band_low','band_high']],expected[j,c,k],rtol=0,atol=1e-10)
    print('PASS 228 rows, 1140 numeric fields')
if __name__=='__main__':check(*sys.argv[1:])
