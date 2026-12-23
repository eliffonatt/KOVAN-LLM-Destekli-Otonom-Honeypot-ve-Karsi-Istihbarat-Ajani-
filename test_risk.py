import unittest
import engine

class RiskTest(unittest.TestCase):
    def test_tcp(self):
        s=engine.Session('TCP',store=False)
        cmds=['whoami','ls','cd arsiv','pwd','ls','cat maas.csv']
        rows=[s.run(c) for c in cmds]
        self.assertEqual([e['points'] for e in rows],[10,10,15,5,10,50])
        self.assertEqual([e['risk'] for e in rows],[10,20,35,40,50,100])
        self.assertEqual(engine.level(89),'Yüksek')
        self.assertEqual(engine.level(90),'Kritik')
        self.assertEqual(s.run('ls')['risk'],100)
    def test_web(self):
        s=engine.Session('Web',store=False)
        rows=[s.run(c) for c in engine.scenarios['Yem dosya']]
        self.assertEqual([e['risk'] for e in rows],[10,20,20,35,40,50,100])
    def test_invalid_actions(self):
        s=engine.Session('Web',store=False)
        self.assertEqual(s.run('cat maas.csv')['points'],0)
        self.assertEqual(s.run('cd arsiv')['points'],15)
        self.assertEqual(s.run('cd arsiv')['points'],0)
        self.assertEqual(s.run('cd ..')['points'],0)
        self.assertEqual(s.run('cd arsiv')['points'],15)
if __name__=='__main__':
    unittest.main()
