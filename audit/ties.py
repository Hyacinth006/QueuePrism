"""Vary only cutoff tie order while replaying the same cluster bootstrap."""
import sys
import numpy as np
from queueprism.inputs import load
from queueprism.budget_scan import scan
from queueprism.diagnostics import windows, tie_range
from queueprism.core import _slots

if __name__ == '__main__':
    y, scores, groups, strata = load(sys.argv[1])
    assert len(y) == 6497 and len(set(groups)) == 5318
    assert len(set(zip(groups, strata))) == 5320
    for method in ['Forest', 'RoundedForest']:
        print(method, 'cutoff size, slots, catch limits at 25%',
              tie_range(y, scores[method], _slots(len(y), .25)))
        for seed in range(42, 47):
            rows = scan(y, scores['Logistic'], scores[method], groups, strata,
                        np.arange(2, 21)/40, repeats=2000, seed=seed, bootstrap_seed=42)
            net = [r for r in rows if r['component'] == 'net']
            runs = windows(net, 'band_low', len(y))
            print(seed, [(float(a), float(b)) for a,b in runs], flush=True)
