import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from stage3_metrics import assert_model_roles,summarize


class Stage3Tests(unittest.TestCase):
    def test_failure_denominators(self):
        q=[dict(idx=i,z=z,ref=r) for i,(z,r) in enumerate([(None,None),([0],50),([0],90)])]
        rows=[dict(idx=i,k=32,delta=.9,z=None) for i in range(3)]
        rows[2].update(z=[1],votes=32,ref=90)
        s=summarize(q,rows,32,.9,100,.95)
        self.assertEqual((s['no_recourse'],s['posthoc_fail'],s['coverage'],s['e2e']),(1,1,1.,.7))

    def test_roles(self):
        models=[SimpleNamespace(identity=(i,),checkpoint_id=str(i)) for i in range(102)]
        roles=dict(guide=models[:1],cert=models[1:2],eval=models[2:])
        streams=dict(guide=1,cert=2,eval=3)
        assert_model_roles(roles,streams)
        for replacement in [models[0],SimpleNamespace(identity=(-1,),checkpoint_id='0'),
                            SimpleNamespace(identity=(0,),checkpoint_id='other')]:
            with self.assertRaises(ValueError):
                assert_model_roles(dict(roles,cert=[replacement]),streams)
        with self.assertRaises(ValueError):
            assert_model_roles(roles,dict(streams,cert=1))
        with self.assertRaises(ValueError):
            assert_model_roles(dict(roles,eval=models[3:]),streams)


if __name__=='__main__':
    unittest.main()
