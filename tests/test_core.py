import unittest
import numpy as np
from queueprism.core import evaluate, paired_ci, audit

class Review(unittest.TestCase):
    def setUp(self):
        self.y=[1,0,1,0]
        self.s={'a':[1,2,3,4],'b':[4,3,2,1]}
    def test_budget(self):
        for f,k in [(0,0),(.125,1),(1,4)]:
            for r in evaluate(self.y,self.s,f).values():
                self.assertEqual(r['review'],k)
                self.assertEqual(r['kept']+r['leaked'],4-k)
    def test_ties(self):
        a=evaluate(self.y,dict(a=[1]*4,b=[0]*4),.5)
        np.testing.assert_equal(a['a']['indices'],a['b']['indices'])
    def test_reallocation(self):
        r=audit(self.y,dict(a=[3,1,4,2],b=[1,3,2,4]),[0,1,2,3],
                ['x','y','x','y'],.5,'a',100)
        self.assertEqual((r['b']['leaked'],r['b']['fixed_leaked']),(0,2))
    def test_bad_input(self):
        for g in [[1,True,2,3],[1,2,3,None],[1]*4]:
            with self.assertRaises(ValueError):paired_ci(self.y,self.s,g,.25,'a')
        for x in [[1,2,3,np.nan],[1,2],['1']*4]:
            with self.assertRaises(ValueError):evaluate(self.y,{'x':x},.5)
    def test_explicit_cluster_draws(self):
        rng=np.random.default_rng(42)
        g=np.array([0,0,1,2])
        d=[]
        for _ in range(100):
            ix=np.concatenate([np.where(g==i)[0] for i in rng.integers(3,size=3)])
            y=np.array(self.y)[ix]
            if not y.sum():continue
            r=evaluate(y,{k:np.array(v)[ix] for k,v in self.s.items()},.4)
            d.append(100*(r['b']['leaked']-r['a']['leaked'])/y.sum())
        ci=paired_ci(self.y,self.s,g,.4,'a',100)['b']
        np.testing.assert_allclose(ci, [*np.percentile(d,[2.5,97.5]),len(d)])
