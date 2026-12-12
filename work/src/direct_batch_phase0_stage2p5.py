"""Short sequential Phase-0 batch for the terminal's 30-second limit."""
import argparse
import json
import torch

import stage2p5 as p
import phase0_stage2p5 as phase


if __name__ == "__main__":
    parser=argparse.ArgumentParser(); parser.add_argument("--limit",type=int,default=3); parser.add_argument("--shard",type=int,default=0); parser.add_argument("--shards",type=int,default=1)
    args=parser.parse_args(); torch.set_num_threads(1)
    cfg=p.settings(False); root=p.OUT/"phase0"/cfg["config_hash"]
    missing=[job for job in p.phase0_jobs(cfg) if not (phase.folder_for(root,job)/"complete.json").exists()]
    selected=missing[args.shard::args.shards][:args.limit]
    for job in selected: phase.task((cfg,str(root),job))
    print(json.dumps(dict(completed=len(selected),remaining=max(0,len(missing)-len(selected)),shard=args.shard)))
