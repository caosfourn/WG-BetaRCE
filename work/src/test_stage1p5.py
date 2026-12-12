import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import stage1p5 as d

class ScenarioTests(unittest.TestCase):
 def test_scenarios(self):
  cfg=d.settings(True)
  cfg['pool_corrected']=100
  data=(np.zeros((1000,3)),np.zeros((100,3)),np.zeros(1000),np.zeros(100))
  for scenario in cfg['scenarios']:
   with tempfile.TemporaryDirectory() as directory, patch.object(d.CorrectedMLP,'fit'), patch.object(d.torch,'save',side_effect=lambda obj,p:Path(p).write_bytes(b'test')):
    _, identities=d.train_pool(Path(directory),data,cfg,'D',345,scenario)
    ledger=json.loads((Path(directory)/'pool.json').read_text())
    models=ledger['models']; rows=[m['bootstrap_indices'] for m in models]
    source=set(range(1000))-set(ledger['validation'])
    seeds=[m['seed'] for m in models]; arch=[(m['layers'],m['width']) for m in models]
    if scenario=='Seed':
     self.assertTrue(all(r==rows[0] for r in rows));self.assertEqual(set(rows[0]),source)
     self.assertEqual(len(set(arch)),1);self.assertEqual(len(set(seeds)),100)
    elif scenario=='Architecture':
     self.assertTrue(all(r==rows[0] for r in rows));self.assertEqual(set(rows[0]),source)
     self.assertEqual(set(seeds),{42});self.assertEqual(len(set(arch)),100)
    else:
     self.assertEqual(set(seeds),{42});self.assertEqual(len(set(arch)),1)
     self.assertTrue(all(set(r)<=source for r in rows))
     fractions=np.array([len(set(r))/len(r) for r in rows])
     self.assertTrue(.60<fractions.mean()<.66)
     self.assertLess(abs(np.polyfit(range(100),fractions,1)[0]),.001)
     self.assertEqual(len({tuple(r) for r in rows}),100)
     print('Bootstrap unique fractions',fractions.mean(),fractions.min(),fractions.max())
    roles=d.draws('D',100,345,32,30)
    check=np.random.RandomState(345).permutation(100)[63:95]
    d.assert_roles((*roles,check),identities)
if __name__=='__main__':unittest.main()
