from queueprism.inputs import load
from queueprism.queue_report import decompose
from queueprism.core import audit,evaluate
from queueprism.budget_scan import scan
import numpy as np,json,csv
import sys
bad,s,g,t=load(sys.argv[1])
base='Logistic'
a=audit(bad,s,g,t,.25,base)
d=decompose(bad,s,t,.25,base)
e=evaluate(bad,s,.25)
for k in s:
 print(k,a[k],d[k],int(sum(np.array(t)[e[k]['indices']]=='red')),flush=True)
 assert a[k]['caught']+a[k]['leaked']==sum(bad) and a[k]['review']==1624
assert d['WithinRank']['ranking']==0
with open(sys.argv[2],'x',newline='') as h:
 for name in list(s)[1:]:
  r=scan(bad,s[base],s[name],g,t,np.arange(2,21)/40)
  if name=='Forest':
   w=csv.DictWriter(h,fieldnames=['method',*r[0].keys()]);w.writeheader()
  for row in r:
   if row['budget']==.25 and row['component']=='net':
    assert abs(row['gain']*len(g)/1000-d[name]['net'])<1e-6
   w.writerow(dict(method=name,**row))
  print(name,[(int(round(x['budget']*1000)),round(float(x['gain']),1),round(float(x['band_low']),1)) for x in r[:19]],flush=True)
