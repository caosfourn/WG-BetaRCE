import os
import subprocess
import sys
from pathlib import Path
import json
import stage1p5 as d

def run(*args):
 subprocess.run([sys.executable,*args],check=True,cwd=d.ROOT)

if __name__=='__main__':
 run('work/src/gap_stage1p5.py')
 run('work/src/test_stage1p5.py')
 run('work/src/stage1p5.py','--smoke','--workers','6')
 cfg=d.settings(True)
 times=[json.loads(p.read_text())['elapsed_s'] for p in (d.OUT/'smoke'/'D'/cfg['config_hash']).glob('*/complete.json')]
 assert len(times)==6
 projection=max(times)*15*90/6/3600
 d.save_json(d.OUT/'runtime_projection.json',dict(config=cfg,smoke_seconds=times,projected_hours=projection,workers=6))
 if projection>12:raise SystemExit('Runtime projection exceeds 12 hours. Full run requires a reduced plan.')
 run('work/src/stage1p5.py','--workers','6')
 run('work/src/analyze_stage1p5.py')
