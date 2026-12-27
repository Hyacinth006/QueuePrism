"""Hold the tie permutation fixed, varying only bootstrap Monte Carlo draws."""
from queueprism.inputs import load
from queueprism.budget_scan import scan
from queueprism.diagnostics import windows
import numpy as np,sys
y,s,g,t=load(sys.argv[1])
for seed in range(42,47):
    rows=scan(y,s['Logistic'],s['Forest'],g,t,np.arange(2,21)/40,bootstrap_seed=seed)[:19]
    print(seed,'lower bound at 20%',round(rows[6]['band_low'],5),'positive runs',windows(rows,'band_low',len(y)),flush=True)
