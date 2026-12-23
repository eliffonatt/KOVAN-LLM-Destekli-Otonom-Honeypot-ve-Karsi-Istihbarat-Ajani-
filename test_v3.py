import os,tempfile,pathlib,unittest
from unittest.mock import patch
import vault,report,verify,engine,local_ai
class Tests(unittest.TestCase):
 def test_all(self):
    old=vault.root,vault.file
    with tempfile.TemporaryDirectory() as d:
        vault.root=pathlib.Path(d)
        vault.file=vault.root/'vault.bin'
        vault.create('test-password')
        vault.unlock('test-password')
        assert not vault.auth('wrong')
        for name,score in zip(engine.scenarios,[10,30,55,100,100,35]):
            s=engine.Session('test')
            for c in engine.scenarios[name]:s.run(c,exercise=True)
            assert s.hist[-1]['risk']==score
            if name=='Yem dosya':
                f=vault.root/'result.pdf'
                f.write_bytes(report.pdf(s.hist,''))
                assert verify.verify(f,vault.root/'kovan.cer')
                f.write_bytes(f.read_bytes()+b'change')
                assert not verify.verify(f,vault.root/'kovan.cer')
        with patch.object(local_ai,'generate',return_value={'note':'Arşiv bakımı tamamlandı.'}):
            b=engine.bench('test')
            assert b[1]['consistent']==3 and not b[1]['fail']
        with patch.object(local_ai,'generate',side_effect=TimeoutError):
            assert engine.bench('test')[1]['fail']==3
        if hasattr(local_ai,'evidence'):
            with patch.object(local_ai,'call',return_value={'done':True,'response':'200 puan'}):
                _,meta=local_ai.profile('test',s.hist)
                assert meta['warnings']
        else:
            with patch.object(local_ai,'generate',return_value={'davranış':'200 puan','olası amaç':'veri','öneri':'incele'}):
                with self.assertRaises(ValueError):local_ai.profile('test',s.hist)
        s.run('private-test')
        assert 'private-test' not in str(vault.load())
        assert b'maas.csv' not in (vault.root/'log.db').read_bytes()
        vault.db.execute("update log set tag=zeroblob(32) where id=1")
        with self.assertRaises(vault.InvalidTag):vault.load()
        vault.db.close()
    vault.root,vault.file=old
if __name__=='__main__':unittest.main()
