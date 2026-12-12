"""One calibration-only run. Checkpoints resume per model and metrics per world."""
import argparse
import itertools
import json
from pathlib import Path
from statistics import median

import yaml

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / "work/configs/confirm_mapping_v3.yaml"


def jobs(plan):
    for ds, directions in plan["tau"].items():
        cells = [(direction, tau, target) for direction, taus in directions.items()
                 for tau, target in zip(taus, plan["targets_pp"])]
        cells.extend(("none", eps, None) for eps in plan["f3"][ds])
        for (direction, magnitude, target), fold, seed in itertools.product(
                cells, plan["folds"], plan["seeds"]):
            yield ds, direction, magnitude, target, fold, seed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    plan = yaml.safe_load(PLAN.read_text())
    tasks = list(jobs(plan))
    if args.plan:
        print(f"{len(tasks)} worlds, {len(set(tasks))} unique")
        return
    from correct_phase0_frames import evaluate
    from analyze_phase0_v3 import DF
    import stage2p5 as p
    cfg = p.settings(False)
    cfg.update(reference_count=25, confirmation=plan,
               analysis_digest=p.digest(Path(__file__).read_bytes()))
    cfg["config_hash"] = p.digest(json.dumps(cfg, sort_keys=True).encode())
    base = p.OUT / "confirm_mapping_v3" / cfg["config_hash"]
    groups = {}
    for i, (ds, direction, magnitude, target, fold, seed) in enumerate(tasks, 1):
        family = "F3" if direction == "none" else "F1"
        folder = base / ds / direction / str(magnitude) / str(fold) / str(seed)
        folder.mkdir(parents=True, exist_ok=True)
        result = folder / "metrics_v3.json"
        if not result.exists():
            floor_path = DF / ds / f"fold_{fold}" / "seed_345/F0/none/magnitude_0/f0_same_floor_v3.json"
            floor = json.loads(floor_path.read_text())
            manifest = folder / "manifest.json"
            if not manifest.exists():
                p.d.atomic(manifest, lambda path: path.write_text(json.dumps({"config": cfg})))
            world = p.World(cfg, ds, fold, seed, family, direction, magnitude, folder)
            world.reference_models()
            meta = dict(world.meta, config_hash=cfg["config_hash"], prereg_sha256=cfg["prereg_sha256"])
            t1 = next(r for r in evaluate(folder, meta) if r["frame"] == "t1")
            t1["excess_pp"] = 100 * (t1["corrected_hard_disagreement"] - floor["hard_disagreement"])
            t1["excess_probability_mae"] = t1["corrected_probability_mae"] - floor["probability_mae"]
            p.d.atomic(result, lambda path: path.write_text(json.dumps(t1)))
        groups.setdefault((ds, direction, magnitude, target), []).append(json.loads(result.read_text()))
        print(f"{i}/{len(tasks)} {ds} {direction} {magnitude} fold={fold} seed={seed}", flush=True)
    summary = []
    for (ds, direction, magnitude, target), rows in groups.items():
        values = [r["excess_pp"] for r in rows if r["corrected_guard_pass"]]
        mid = median(values) if values else None
        qualifies = len(values) == 6 and (1 <= mid <= 10 if target is None else
                                          abs(mid - target) <= plan["tolerance_pp"])
        summary.append(dict(dataset=ds, direction=direction, magnitude=magnitude,
                            target_pp=target, n_worlds=len(rows), n_pass=len(values),
                            median_pp=mid, range_pp=[min(values), max(values)] if values else [],
                            qualifies=qualifies))
    output = base / "summary_v3.json"
    if not output.exists():
        p.d.atomic(output, lambda path: path.write_text(json.dumps(summary, indent=2)))
    print(output)


if __name__ == "__main__":
    main()
