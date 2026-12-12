"""One bounded, resumable Phase-0 batch for environments with short PTY limits."""
import argparse
import concurrent.futures
import json

import stage2p5 as p
import phase0_stage2p5 as phase


if __name__ == "__main__":
    parser=argparse.ArgumentParser(); parser.add_argument("--limit",type=int,default=18)
    args=parser.parse_args(); cfg=p.settings(False)
    root=p.OUT/"phase0"/cfg["config_hash"]
    missing=[job for job in p.phase0_jobs(cfg) if not (phase.folder_for(root,job)/"complete.json").exists()]
    batch=missing[:args.limit]
    with concurrent.futures.ProcessPoolExecutor(max_workers=min(cfg["workers"],len(batch))) as executor:
        list(executor.map(phase.task,[(cfg,str(root),job) for job in batch]))
    print(json.dumps(dict(completed=len(batch),remaining=len(missing)-len(batch)),indent=2))
