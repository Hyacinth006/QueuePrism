import unittest
import numpy as np
from queueprism.queue_report import report,decompose,curve
class Checks(unittest.TestCase):
    def setUp(self):
        self.y=[0,0,1,1]
        self.s={'a':[1,2,3,4],'b':[3,4,1,2]}
    def test_allocation(self):
        e=decompose(self.y,self.s,list('aabb'),.5,'a')['b']
        self.assertEqual((e['ranking'],e['allocation']),(0,2))
    def test_rank(self):
        e=decompose(self.y,self.s,list('aaaa'),.5,'a')['b']
        self.assertEqual((e['ranking'],e['allocation']),(2,0))
    def test_symmetry(self):
        for k in range(5):
            for s in ['abaa','abab','abba','abcc']:
                a=decompose(self.y,self.s,list(s),k/4,'a')['b']
                b=decompose(self.y,self.s,list(s),k/4,'b')['a']
                for key in ('ranking','allocation','net'):
                    self.assertEqual(a[key],-b[key])
                self.assertEqual(a['net'],a['allocation']+a['ranking'])
    def test_curve(self):
        for name,k,caught,leak,risk in curve(self.y,self.s):
            self.assertTrue(np.isnan(risk[-1]))
            self.assertEqual(risk[0],.5)
            self.assertTrue((caught+leak==2).all())
    def test_html(self):
        text=report(self.y,{'<img>':self.s['a']},[1,2,3,4],list('aabb'),'<img>',repeats=50)
        self.assertNotIn('<img>',text)
        self.assertIn('&lt;img&gt;',text)
