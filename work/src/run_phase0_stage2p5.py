"""Run only A1 Phase 0 after a smoke-derived component projection."""
import json
import subprocess
import sys

import stage1p5 as d
import stage2p5 as p


def invoke(*args):
    subprocess.run([sys.executable,*args],cwd=d.ROOT,check=True)


if __name__=="__main__":
    invoke("work/src/test_stage2p5.py")
    smoke=p.settings(True)
    root=p.OUT/"phase0_smoke"/smoke["config_hash"]
    complete=next(root.rglob("complete.json"))
    elapsed=json.loads(complete.read_text())["elapsed_s"]
    full=p.settings(False)
    jobs=p.phase0_jobs(full)
    # The smoke trains M plus four references. Boundary-normal F1/F2 worlds
    # require one additional generation-only, inaccessible model.
    boundary=sum(job[3] in ("F1","F2") and job[4]=="boundary_normal" for job in jobs)
    model_factor=(26+boundary/len(jobs))/5
    projection=dict(phase="0",smoke_elapsed_s=elapsed,smoke_models=5,
        worlds=len(jobs),average_models_per_world=26+boundary/len(jobs),workers=full["workers"],
        projected_hours_at_6_workers=elapsed*model_factor*len(jobs)/full["workers"]/3600,
        gate_hours=18,config_hash=full["config_hash"],prereg_sha256=full["prereg_sha256"])
    d.save_json(p.OUT/"phase0_projection.json",projection)
    print(json.dumps(projection,indent=2))
    if projection["projected_hours_at_6_workers"]>18:
        raise SystemExit("Phase 0 exceeds its 18-hour gate; no Phase 0 results generated.")
    invoke("work/src/phase0_stage2p5.py")
