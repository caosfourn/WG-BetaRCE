"""Stage 2.5 entry point. It deliberately gates full execution on the smoke projection."""
import json
import subprocess
import sys
import time

import stage1p5 as d
import stage2p5 as p


def invoke(*args):
    subprocess.run([sys.executable, *args], cwd=d.ROOT, check=True)


def full_model_count(cfg):
    # Maximum certified pool supports both requested deltas by prefix selection.
    kmax=max(cfg["k_by_delta"].values())
    baseline=3*kmax
    wasserstein=len(cfg["kappas"])*kmax
    # Bootstrap needs the extra 36 members for the k=100 inflate comparator.
    inflate=100-kmax
    return 1 + cfg["reference_count"] + baseline + wasserstein + inflate


if __name__ == "__main__":
    invoke("work/src/test_stage2p5.py")
    started=time.perf_counter()
    invoke("work/src/stage2p5.py", "--smoke")
    cfg=p.settings(True)
    smoke_folder=next((p.OUT/"smoke"/cfg["config_hash"]).iterdir())
    smoke=json.loads((smoke_folder/"manifest.json").read_text())
    full=p.settings(False)
    smoke_models=1+full["reference_count"] # overwritten below from smoke config
    smoke_models=1+cfg["reference_count"]+4
    model_seconds=smoke["smoke_model_elapsed_s"]*(full_model_count(full)/smoke_models)
    # For each query, full execution creates one base CFE and 20 robust CFE
    # searches. Smoke measured one base plus one robust CFE search.
    search_seconds=smoke["smoke_search_elapsed_s"]*(full["queries"]/cfg["queries"])*(21/2)
    projected_seconds=(model_seconds+search_seconds)*len(p.world_jobs(full))
    projection=dict(smoke_elapsed_s=smoke["elapsed_s"], smoke_command_elapsed_s=time.perf_counter()-started,
        smoke_model_elapsed_s=smoke["smoke_model_elapsed_s"], smoke_search_elapsed_s=smoke["smoke_search_elapsed_s"],
        projected_model_hours_at_6_workers=model_seconds*len(p.world_jobs(full))/6/3600,
        projected_search_hours_at_6_workers=search_seconds*len(p.world_jobs(full))/6/3600,
        full_worlds=len(p.world_jobs(full)), models_per_world=full_model_count(full),
        projected_hours_at_6_workers=projected_seconds/6/3600,
        config_hash=full["config_hash"], prereg_sha256=full["prereg_sha256"], gate_hours=12)
    d.save_json(p.OUT/"runtime_projection.json",projection)
    print(json.dumps(projection,indent=2))
    if projection["projected_hours_at_6_workers"]>12:
        raise SystemExit("Projection exceeds 12 hours. Full Stage 2.5 is gated; do not generate results.")
