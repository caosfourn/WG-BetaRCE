import json
import os
import subprocess
import sys
import time
import stage2 as run
import stage1p5 as d


def invoke(*args):
    subprocess.run([sys.executable,*args],cwd=d.ROOT,check=True)


if __name__=="__main__":
    run.OUT.mkdir(parents=True,exist_ok=True)
    version=subprocess.check_output([sys.executable,"-VV"],text=True)
    freeze=subprocess.run([sys.executable,"-m","pip","freeze"],text=True,capture_output=True,check=True)
    (run.OUT/"env.txt").write_text(version+freeze.stdout+"\nFreeze diagnostics:\n"+freeze.stderr+
                                 "\nWorkspace POT "+run.ot.__version__+"\n",encoding="utf8")
    invoke("work/src/test_stage2.py")
    started=time.perf_counter()
    invoke("work/src/stage2.py","--smoke")
    smoke=run.settings(True)
    records=list((run.OUT/"smoke"/smoke["config_hash"]).glob("*/complete.json"))
    assert len(records)==1
    seconds=json.loads(records[0].read_text())["elapsed_s"]
    cfg=run.settings(False)
    projection=seconds*48*10*len(run.jobs(cfg))/6/3600
    d.save_json(run.OUT/"runtime_projection.json",dict(config=cfg,smoke_seconds=seconds,
         smoke_command_wall_seconds=time.perf_counter()-started,
         grid_factor=48,dataset_cost_factor=10,workers=6,projected_hours=projection))
    if projection>12:
        raise SystemExit("Projection exceeds 12 hours. Full run requires a reduced plan.")
    invoke("work/src/stage2.py")
    invoke("work/src/validate_stage2.py")
    invoke("work/src/diagnose_stage2.py")
    invoke("work/src/analyze_stage2.py")
