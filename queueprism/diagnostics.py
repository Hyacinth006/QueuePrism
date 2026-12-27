"""QueuePrism offline diagnostics for pooled review queues."""
from html import escape
import numpy as np
from queueprism.budget_scan import scan
from queueprism.core import evaluate, _check, _slots

def windows(rows,field,n=None):
    runs=[]
    current=[]
    for r in [*rows,None]:
        if r and r[field]>0:
            current.append(r)
        else:
            if len(current)>=3 and (n is None or len({_slots(n,x['budget']) for x in current})>=3):
                runs.append((current[0]['budget'],current[-1]['budget']))
            current=[]
    return runs

def tie_range(bad,score,k):
    """Exact support of caught counts under arbitrary boundary tie orders."""
    y = _check(bad, {'score':score}, 0)
    if isinstance(k, (bool,np.bool_)) or not isinstance(k,(int,np.integer)) or not 0 <= k <= len(y):
        raise ValueError('invalid k')
    k = int(k)
    z=np.asarray(score)
    if k==0 or k==len(z):
        return 0,0,int(y[:k].sum()),int(y[:k].sum())
    t=np.partition(z,k-1)[k-1]
    tied=z==t
    count=int(tied.sum())
    take=int(k-(z<t).sum())
    fixed=int(y[z<t].sum())
    hits=int(y[tied].sum())
    return count,take,fixed+max(0,take-count+hits),fixed+min(take,hits)

def svg(rows):
    if not rows:
        raise ValueError('empty curve')
    budgets = np.array([r['budget'] for r in rows], dtype=float)
    if not np.all((0 <= budgets) & (budgets <= 1)) or np.any(np.diff(budgets) <= 0):
        raise ValueError('expected increasing budgets in [0,1]')
    first, last = budgets[0], budgets[-1]
    lo=min(0,min(r['band_low'] for r in rows))
    hi=max(0,max(r['band_high'] for r in rows))
    if hi == lo:
        lo, hi = -1, 1
    def xy(r,k):
        return (471 if first == last else 56+830*(r['budget']-first)/(last-first),174-148*(r[k]-lo)/(hi-lo or 1))
    def pts(data,k):
        return ' '.join('%.2f,%.2f'%xy(r,k) for r in data)
    zero=xy(rows[0],'gain')[1]+148*rows[0]['gain']/(hi-lo or 1)
    return f"""<svg viewBox="0 0 920 210" role="img" aria-label="Extra catches per thousand and simultaneous band">
    <polygon fill="#d9ebf7" points="{pts(rows,'band_low')} {pts(rows[::-1],'band_high')}"/>
    <path d="M56 {zero}h830" stroke="#52647a" stroke-dasharray="5 3"/>
    <text x="4" y="25">{hi:.1f}</text><text x="4" y="178">{lo:.1f}</text>
    <polyline points="{pts(rows,'gain')}" stroke="#126071" stroke-width="3" fill="none"/>""" + ''.join(
        f'<circle cx="{xy(r,"gain")[0]}" cy="{xy(r,"gain")[1]}" r="4" fill="{("#067659" if r["band_low"]>0 else "#34465b")}"><title>{r["budget"]:.1%} reviewed · {r["gain"]:+.2f} extra per 1,000</title></circle>'
        for r in rows)+''.join(f'<text x="{xy(r,"gain")[0]}" y="200" text-anchor="middle">{r["budget"]:.0%}</text>' for r in rows[::2])+'</svg>'

def diagnostics(bad,scores,groups,strata,baseline,fraction,seed,repeats,effects):
    order=evaluate(bad,scores,fraction,seed)
    k=order[baseline]['review']
    def fmt(runs):
        return ', '.join(f'{a:.1%}–{b:.1%}' for a,b in runs) or 'None'
    html=['''<h2>Where does the gain hold?</h2>
    <p>Extra targets caught per 1,000 incoming requests. Blue shading is an approximate 95% simultaneous band across 19 budgets, separately for each method and component. Green dots have a positive lower bound. Windows require a run of positive grid points spanning at least three distinct review counts. No interpolation, training uncertainty or cross-method correction.</p>''']
    if len(bad)<100:
        html.append('<p>Small demonstration only. Treat windows and intervals as illustrative.</p>')
    grid = np.arange(2,21)/40
    start = int(np.argmin(abs(grid-fraction)))
    slots = {k, *(_slots(len(bad), b) for b in grid)}
    def sensitive(z):
        for count in slots:
            _, _, low, high = tie_range(bad, z, count)
            if high > low:
                return True
        return False
    base_ties = sensitive(scores[baseline])
    html.append(f'<p>Tie and bootstrap seed {seed}. Slider starts at the nearest tested budget.</p>')
    for name,score in scores.items():
        if name==baseline:
            continue
        results=scan(bad,scores[baseline],score,groups,strata,grid,repeats,seed)
        net=results[:19]
        warning = ''
        if base_ties or sensitive(score):
            warning = (f'<p><strong>Cutoff ties can change catches.</strong> Windows and bands '
                       f'condition on one tie order (seed {seed}). Other orders may shift or split '
                       'the window. Check tie sensitivity before choosing capacity.</p>')
        e=effects[name]
        series=';'.join(','.join(f"{r[k]:.2f}" for k in ('gain','band_low','band_high')) for r in results)
        html.append(f"""<div class="comparison"><h3>{escape(name)} vs. {escape(baseline)}</h3>
        <p>Observed <b>{fmt(windows(net,'gain',len(bad)))}</b> Band above zero <b>{fmt(windows(net,'band_low',len(bad)))}</b></p>
        {warning}
        {svg(net)}
        <div class="explore" data-grid="{series}"><label>Explore budget <output></output>
        <input type="range" min="0" max="18" step="1" value="{start}" aria-label="Review budget"></label>
        <div class="metrics" aria-live="polite"></div></div>
        <p>Targets caught at {fraction:.1%} review</p><table><thead><tr><th>Priority order</th><th>Baseline quotas</th><th>Challenger quotas</th></tr></thead>
        <tr><th>Baseline</th><td>{e['base']}</td><td>{e['quota_only']}</td></tr>
        <tr><th>Challenger</th><td>{e['ranking_only']}</td><td>{e['both']}</td></tr></table>
        <details><summary>All budgets · extra catches per 1,000 [simultaneous band]</summary><article><table>
        <thead><tr><th>Budget</th><th>Net</th><th>Fixed quotas</th><th>Ranking</th><th>Allocation</th></tr></thead>""")
        for i,r in enumerate(net):
            cells=''.join(f"<td>{d['gain']:+.2f} [{d['band_low']:.2f}, {d['band_high']:.2f}]</td>" for d in results[i::19])
            html.append(f"<tr><th>{r['budget']:.1%}</th>{cells}</tr>")
        html.append('</table></article></details></div>')
    html.append('''<h2>Boundary ties</h2><p>The range shows every possible catch count at the cutoff. Seeds vary only the tie order. These are not confidence intervals.</p>
    <article><table><thead><tr><th>Method</th><th>Slots used / cutoff rows</th><th>Possible catches</th><th>100 seeds · min–max</th></tr></thead>''')
    samples=[evaluate(bad,scores,fraction,seed+i) for i in range(100)]
    for name,z in scores.items():
        total,take,lo,hi=tie_range(bad,z,k)
        v=[r[name]['caught'] for r in samples]
        html.append(f'<tr><th>{escape(name)}</th><td>{take} / {total}</td><td>{lo}–{hi}</td><td>{min(v)}–{max(v)}</td></tr>')
    return ''.join(html)+'</table></article>'
