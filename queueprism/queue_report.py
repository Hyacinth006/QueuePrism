"""Static offline HTML with interactive cost sensitivity. No row data embedded."""
import argparse
from html import escape
from pathlib import Path
import numpy as np
from queueprism.core import evaluate, audit, _orders, _encode_labels

def decompose(bad, scores, strata, fraction, baseline, seed=42):
    """Two-order average decomposition of extra errors caught at fixed total K."""
    rows=evaluate(bad,scores,fraction,seed)
    if baseline not in rows:
        raise ValueError('unknown baseline')
    ix = _encode_labels(strata, 'stratum', len(bad))
    y=np.asarray(bad,bool)
    orders=_orders(scores,len(y),seed)
    quotas={k:np.bincount(ix[r['indices']],minlength=ix.max()+1) for k,r in rows.items()}
    def count(order,quota):
        left=quotas[quota].copy()
        total=0
        for i in orders[order]:
            g=ix[i]
            if left[g]:
                left[g]-=1
                total+=int(y[i])
        return total
    result={}
    for k,r in rows.items():
        a=rows[baseline]['caught']
        b=count(k,baseline)
        c=count(baseline,k)
        d=r['caught']
        rank=((b-a)+(d-c))/2
        result[k]=dict(base=a,ranking_only=b,quota_only=c,both=d,
                       ranking=rank,allocation=d-a-rank,net=d-a)
    return result

def curve(bad,scores,seed=42):
    evaluate(bad,scores,0,seed)
    y=np.asarray(bad,bool)
    for name,order in _orders(scores,len(y),seed).items():
        caught=np.r_[0,y[order].cumsum()]
        review=np.arange(len(y)+1)
        leaked=int(y.sum())-caught
        retained=len(y)-review
        risk=np.divide(leaked,retained,out=np.full(len(retained),np.nan),where=retained>0)
        yield name,review,caught,leaked,risk

def report(bad,scores,groups,strata,baseline,fraction=.25,seed=42,repeats=2000):
    from queueprism.diagnostics import diagnostics
    stats=audit(bad,scores,groups,strata,fraction,baseline,repeats,seed)
    effects=decompose(bad,scores,strata,fraction,baseline,seed)
    n=len(bad)
    palette=['#087569','#b54d14','#5747ab','#ad3562','#246090','#657a1b']
    lines=[[],[]]
    legend=[]
    rows=[]
    for i,(key,k,caught,leaked,risk) in enumerate(curve(bad,scores,seed)):
        name=escape(str(key))
        color=palette[i%len(palette)]
        legend.append(f'<b style="color:{color}">● {name}</b>')
        for j,(x,y) in enumerate([(1-k[:-1]/n,risk[:-1]),(k/n,caught/int(np.sum(bad)))]):
            pts=' '.join(f'{40+420*x[t]:.2f},{212-188*y[t]:.2f}' for t in np.unique(np.linspace(0,len(x)-1,min(len(x),501),dtype=int)))
            lines[j].append(f'<polyline points="{pts}" stroke="{color}" stroke-width="2.4" fill="none"><title>{name}</title></polyline>')
        r=stats[key]
        e=effects[key]
        rows.append(f"""<tr><th>{name}</th><td>{r['caught']}</td><td>{r['leaked']}</td><td>{r['kept']}</td>
        <td>{r['gained']} / {r['lost']}</td><td>{r['delta_pp']:+.2f} [{r['low_pp']:.2f}, {r['high_pp']:.2f}]</td>
        <td>{e['ranking']:+.1f}</td><td>{e['allocation']:+.1f}</td><td>{e['net']:+}</td></tr>""")
    def chart(j,title,xlabel):
        grid=''.join(f'<path stroke="#dce3ec" d="M40 {212-47*t}h420"/><text x="0" y="{216-47*t}">{25*t}%</text><text x="{40+105*t}" y="232" text-anchor="middle">{25*t}%</text>' for t in range(5))
        return f'<section><h3>{title}</h3><svg viewBox="0 0 490 266" role="img" aria-label="{title}">{grid}{"".join(lines[j])}<text x="250" y="258" text-anchor="middle">{xlabel}</text></svg></section>'
    points=np.linspace(0,n,min(101,n+1),dtype=int)
    costs=[]
    for key,k,caught,leaked,risk in curve(bad,scores,seed):
        vals=','.join(str(int(v)) for v in leaked[points])
        costs.append(f'<p data-loss="{vals}">{escape(str(key))} <strong></strong></p>')
    return f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>QueuePrism · Review queue audit</title><style>
*{{box-sizing:border-box}}body{{color:#132942;background:#f5f7f8;font:16px/1.55 system-ui,sans-serif;max-width:1180px;margin:auto;padding:24px;font-variant-numeric:tabular-nums}}
header{{background:#102a43;color:#f7fcff;padding:32px 36px;border-radius:14px;margin-bottom:26px}}header small{{color:#80e3cf;font-weight:700;letter-spacing:2px}}header p{{color:#d4e1ed}}h1{{font-size:clamp(25px,4vw,46px);letter-spacing:-1.5px;margin:10px 0}}h2{{font-size:28px;letter-spacing:-.7px;margin:40px 0 10px}}h3{{margin:0 0 12px}}
a{{color:#08685d}}p{{max-width:92ch}}main{{display:flex;flex-wrap:wrap;gap:14px;margin:12px 0}}section,.comparison,article{{background:white;border:1px solid #dee5eb;border-radius:12px;overflow:auto}}section{{flex:1;min-width:min(330px,100%);padding:18px}}.comparison{{padding:24px;margin:22px 0}}b{{margin-right:12px}}svg{{width:100%;font-size:12px;display:block}}table{{border-collapse:collapse;width:100%;font-size:14px}}th,td{{padding:12px;text-align:right;border-bottom:1px solid #e2e9ec}}th:first-child{{text-align:left}}thead{{background:#173953;color:white}}tbody tr:hover{{background:#e7f6f1}}
summary{{cursor:pointer;padding:14px;background:#eef6f6;font-weight:600;color:#10524e}}details{{margin-top:14px}}.explore{{padding:18px;background:#f1f6f8;border-radius:12px}}input[type=range]{{width:100%;accent-color:#087466}}input[type=number]{{font-size:20px;width:120px;padding:8px}}output{{font-weight:700;color:#076a61}}.metrics{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}}.metrics strong{{display:block;font-size:24px}}.metrics small{{display:block;color:#475d72}} @media(max-width:600px){{body{{padding:10px}}.comparison,header{{padding:14px}}svg{{font-size:16px}}}}@media print{{.comparison,section{{break-inside:avoid}}}}
</style><header><small>QUEUEPRISM &nbsp; / &nbsp; REVIEW AUDIT</small>
<h1>What changed in the review queue?</h1><p>{n:,} requests · {int(np.sum(bad)):,} targets · {stats[baseline]['review']:,} reviews · baseline <b>{escape(baseline)}</b></p></header>
{' '.join(legend)}<main>{chart(0,'Unsuitable share among retained requests','Coverage')}{chart(1,'Share of unsuitable requests caught','Review budget')}</main>
<h2>What changed at {fraction:.1%} review?</h2>
<article><table><thead><tr><th>Method</th><th>Caught</th><th>Leaked</th><th>Good kept</th><th>Gained / lost</th><th>Leak Δ pp [95% CI]</th><th>Ranking</th><th>Allocation</th><th>Net</th></tr></thead><tbody>{''.join(rows)}</tbody></table></article>
<p>Leak Δ divides by all unsuitable requests. Negative favors the challenger. Paired cluster bootstrap with refilled queues, {stats[baseline]['valid_draws']} valid draws of {repeats}. Predictions held fixed. No multiplicity adjustment.</p>
<p>Positive ranking and allocation terms mean extra catches. Each averages both replacement orders across the same strata. These are descriptive counts, not causal effects. Curves show up to 501 points. Risk at zero coverage is undefined.</p>
{diagnostics(bad,scores,groups,strata,baseline,fraction,seed,repeats,effects)}
<h2>Cost sensitivity</h2><label>Cost of one miss in review units <input id="price" type="number" min="0" value="5" step="any"></label>
<p>Each review costs one unit. Each unreviewed unsuitable request costs the amount above. Assumes effective review and zero other costs. Minimum over {len(points)} sampled budgets, for illustration only.</p>
{''.join(costs)}
<script>for(const box of document.querySelectorAll('.explore')){{
 const data=box.dataset.grid.split(';').map(r=>r.split(',').map(Number)),slider=box.querySelector('input');
 function render(){{
 const i=Number(slider.value);
 box.querySelector('output').textContent=(5+i*2.5)+'% · extra catches per 1,000 [95% simultaneous band]';
 box.querySelector('.metrics').replaceChildren(...['Net','Fixed quotas','Ranking','Allocation'].map((name,j)=>{{
 const [v,l,h]=data[i+j*19],part=document.createElement('div');
 part.innerHTML=name+'<strong>'+v.toFixed(2)+'</strong><small>['+l.toFixed(2)+', '+h.toFixed(2)+']</small>';return part;}}));}}
 slider.oninput=render;render();
}}
const k=[{','.join(map(str,points))}],price=document.getElementById('price');
function update(){{for(const row of document.querySelectorAll('[data-loss]')){{const cost=price.valueAsNumber;
 const output=row.querySelector('strong');
 if (!Number.isFinite(cost) || cost<0) {{output.textContent='Enter a nonnegative cost';continue}}
 const a=row.dataset.loss.split(',').map((v,i)=>Number(v)*cost+k[i]);
 if (!a.every(Number.isFinite)) {{output.textContent='Cost too large';continue}}
 let best=Math.min(...a);row.querySelector('strong').textContent=' — '+k[a.indexOf(best)]+' reviews, cost '+best.toFixed(2)}}}}price.oninput=update;update()</script>"""

def main():
    p=argparse.ArgumentParser()
    p.add_argument('csv')
    p.add_argument('--baseline',required=True)
    p.add_argument('--budget',type=float,default=.25)
    p.add_argument('--out',default='report.html')
    p.add_argument('--scores',action='append',default=[],help='additional id-keyed score file')
    p.add_argument('--repeats',type=int,default=2000)
    p.add_argument('--seed',type=int,default=42)
    a=p.parse_args()
    from queueprism.inputs import load
    data=load(a.csv,a.scores)
    if a.baseline not in data[1]:
        p.error('unknown baseline')
    result=report(*data,a.baseline,a.budget,a.seed,a.repeats)
    with Path(a.out).open('x',encoding='utf8') as fp:
        fp.write(result)
if __name__=='__main__':
    main()
