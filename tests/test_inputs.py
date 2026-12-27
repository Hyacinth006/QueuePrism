import unittest,tempfile
from pathlib import Path
from queueprism.inputs import load
from queueprism.diagnostics import tie_range,windows
from queueprism.queue_report import report

class Checks(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.f=Path(tmp.name)/'main.csv'
        self.s=self.f.with_name('scores.csv')
        self.text='id,bad,group,stratum,a\nb,1,1,x,2\na,0,2,y,1\n'
        self.f.write_text(self.text)
    def test_join(self):
        self.s.write_text('id,z\nb,4\na,2\n')
        self.assertEqual(load(self.f,[self.s])[1],dict(a=[1,2],z=[2,4]))
    def test_id_errors(self):
        for s in ['b,3','a,2\nb,4\nc,3','b,2\nb,3','a,2\nc,3']:
            self.s.write_text('id,z\n'+s)
            with self.assertRaises(ValueError):load(self.f,[self.s])
    def test_invalid(self):
        for old,new in [('a,0','b,0'),('a,0',',0'),('x,2','x,nan'),('x,2','x,inf'),('x,2','x,'),('x,2','x,2,1'),('stratum,a','stratum,id'),('a,0','a,2'),('x,2','x, 2')]:
            self.f.write_text(self.text.replace(old,new))
            with self.assertRaises(ValueError):load(self.f)
    def test_overwrite(self):
        self.s.write_text('id,a\na,1\nb,2\n')
        with self.assertRaises(ValueError):load(self.f,[self.s])
    def test_tie(self):
        self.assertEqual(tie_range([1,1,0,1,0],[0,1,1,1,2],3),(3,2,2,3))
    def test_grid(self):
        self.assertEqual(windows([dict(budget=i,x=x) for i,x in enumerate([1,1,0,1,1,1,0])],'x'),[(3,5)])
    def test_report(self):
        r=report([1,0,1,0],dict(a=[1,2,3,4],b=[4,3,2,1]),[1,2,3,4],list('xxyy'),'a',repeats=30)
        for label in ['Boundary ties','Band above zero','Ranking','Challenger quotas']:
            self.assertIn(label,r)
