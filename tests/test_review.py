import re
import unittest
from pathlib import Path
import numpy as np
from queueprism import audit, decompose, scan, report, load, paired_ci
from queueprism.diagnostics import svg, tie_range

class ReviewTests(unittest.TestCase):
    y = [1,0,1,0]
    s = {'a':[0,1,2,3], 'b':[1,0,3,2]}
    g = [1,'1',2,'2']

    def test_labels(self):
        y,s,g = self.y,self.s,self.g
        self.assertEqual(decompose(y,s,g,.25,'a')['b']['ranking'],0)
        self.assertEqual(audit(y,s,g,g,.25,'a',20)['b']['fixed_leaked'],1)
        for v in [None, True, np.bool_(False), 1., ' x', 'x ', '']:
            bad = [v,1,2,3]
            for f,args in [(audit,(y,s,g,bad,.25,'a',5)),
                           (paired_ci,(y,s,bad,.25,'a',5)),
                           (decompose,(y,s,bad,.25,'a')),
                           (scan,(y,s['a'],s['b'],g,bad,[.25],5))]:
                with self.assertRaises(ValueError):
                    f(*args)
        with self.assertRaisesRegex(ValueError,'unknown baseline'):
            decompose(y,s,g,.25,'missing')

    def test_grid_tie_even_if_primary_has_none(self):
        for baseline in ['a','b']:
            html = report(self.y,dict(self.s,b=[0,0,1,2]),self.g,self.g,baseline,.5,17,20)
            self.assertIn('Cutoff ties',html)
            self.assertIn('seed 17',html)
            self.assertIn('value="18"',html)
        self.assertNotIn('Cutoff ties',report(self.y,self.s,self.g,self.g,'a',.5,17,20))

    def test_bounds(self):
        for k in [-1,5,True,2.0]:
            with self.assertRaises(ValueError):
                tie_range(self.y,self.s['a'],k)
        data=[dict(budget=b,gain=0,band_high=0,band_low=0) for b in [.15,.85]]
        self.assertIn('56.00,100.00 886.00,100.00',svg(data))
        self.assertIn('471.00,100.00',svg(data[:1]))
        with self.assertRaises(ValueError):
            svg([])

    def test_snapshot_assets(self):
        root = Path(__file__).resolve().parents[1]
        for path in re.findall(r'\]\(([^)]+)\)', (root/'README.md').read_text(encoding='utf8')):
            if '://' not in path:
                self.assertTrue((root/path).is_file(),path)
        self.assertEqual((root/'examples/budget.gif').read_bytes()[:3],b'GIF')
        self.assertIn('Hyacinth006',(root/'LICENSE').read_text(encoding='utf8'))
        self.assertTrue(callable(load))
