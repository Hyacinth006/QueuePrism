import unittest
import numpy as np
from queueprism.budget_scan import scan
from queueprism.queue_report import decompose

class TestScan(unittest.TestCase):
    def test_expanded(self):
        g=np.array([0,0,0,1,1,2,3,3])
        y=np.array([0,0,1,1,0,1,0,1])
        a=np.arange(8)
        b=np.array([1,5,2,4,3,0,7,6])
        s=np.array(list('abbaaccc'))
        grid=[0,.25,.5,.75,1.]
        got=scan(y,a,b,g,s,grid,100)
        rng=np.random.default_rng(42)
        draws=[]
        for _ in range(100):
            ids=rng.integers(4,size=4)
            ix=np.concatenate([np.where(g==i)[0] for i in ids])
            draws.append([1000*decompose(y[ix],dict(a=a[ix],b=b[ix]),s[ix],t,'a')['b']['net']/len(ix) for t in grid])
        np.testing.assert_allclose([r['low'] for r in got[:5]],np.percentile(draws,2.5,axis=0))
        for i,t in enumerate(grid):
            e=decompose(y,dict(a=a,b=b),s,t,'a')['b']
            self.assertEqual(got[5+i]['gain'],125*(e['ranking_only']-e['base']))
            self.assertEqual(got[i]['gain'],got[i+10]['gain']+got[i+15]['gain'])
    def test_ties(self):
        for r in scan([1,0,1],[1]*3,[2]*3,[0,1,2],list('aab'),[0,.3,1],20):
            self.assertEqual(r['gain'],0)
    def test_bad(self):
        for b in [[.6,.1],[np.nan],[1.1]]:
            with self.assertRaises(ValueError):scan([0,1],[1,0],[0,1],[0,1],['a','a'],b)
