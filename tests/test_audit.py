import unittest
import numpy as np
from queueprism.budget_scan import scan
from queueprism.core import evaluate,paired_ci
from queueprism.diagnostics import windows
class Audit(unittest.TestCase):
    def test_rounding(self):
        y=[1]*15+[0]*35
        scores=dict(a=np.arange(50),b=-np.arange(50))
        self.assertEqual(evaluate(y,scores,.29)['a']['review'],15)
        r=scan(y,*scores.values(),range(50),['s']*50,[.29],10)
        self.assertEqual(r[0]['gain'],-300)
        self.assertEqual(evaluate([1]*90,dict(a=[0]*90),.35)['a']['review'],32)
    def test_distinct(self):
        pts=[dict(budget=b,gain=1) for b in [.2,.225,.25]]
        self.assertFalse(windows(pts,'gain',8))
        self.assertEqual(windows(pts,'gain',100),[(.2,.25)])
    def test_bad_repeat(self):
        with self.assertRaises(ValueError):paired_ci([1,0],dict(a=[1,2]),[1,2],.2,'a',2.1)
