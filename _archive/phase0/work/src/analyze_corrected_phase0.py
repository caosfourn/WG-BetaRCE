"""Cache-only aggregation for Stage 2.5 corrected-frame Phase 0.

This program deliberately reads only completed world metadata and the two
corrected metric sidecars.  It never imports a trainer, creates checkpoints,
or invokes Growing Spheres.  All outputs have a `_corrected` suffix so the
original Phase 0 artifacts remain immutable.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import median


DEFAULT_ROOTS = (
    "c8f1382f21202181a0bbaf069323626179b7eafd08bb58badfa9b702185386b3",
    "dfdae31512c9ddbdef872e21d36b5d9bb7b173e9ac1407d332aa2def4d1dcaf1",
)
KEY = ("dataset", "fold", "seed", "family", "direction", "magnitude")


def read_json(path: Path):
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def number(value):
    return "" if value is None else value


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--config-hash", action="append", default=[])
    parser.add_argument("--config-dataset", action="append", default=[],
                        help="restrict one cache as HASH:dataset (repeatable)")
    parser.add_argument("--tag", default="corrected", help="output tag, e.g. full_corrected")
    args = parser.parse_args()
    project = args.root.resolve()
    phase0 = project / "results" / "stage2p5" / "phase0"
    output = project / "results" / "stage2p5"

    rows_by_key: dict[tuple, dict] = {}
    sources: dict[tuple, str] = {}
    missing: list[str] = []
    allowed = defaultdict(set)
    for spec in args.config_dataset:
        config_hash, dataset = spec.split(":", 1)
        allowed[config_hash].add(dataset)
    for config_hash in (args.config_hash or DEFAULT_ROOTS):
        cache = phase0 / config_hash
        if not cache.exists():
            missing.append(config_hash)
            continue
        for complete_path in cache.rglob("complete.json"):
            complete = read_json(complete_path)
            if allowed.get(config_hash) and complete.get("dataset") not in allowed[config_hash]:
                continue
            sidecar = complete_path.with_name("frame_metrics_corrected.json")
            if not sidecar.exists():
                sidecar = complete_path.with_name("guard_metrics_corrected.json")
            if not sidecar.exists():
                missing.append(str(complete_path.parent))
                continue
            frames = read_json(sidecar)
            t1 = [item for item in frames if item.get("frame") == "t1"]
            if len(t1) != 1:
                raise RuntimeError(f"Expected exactly one T1 row: {sidecar}")
            item = dict(complete)
            item.update(t1[0])
            key = tuple(item.get(name) for name in KEY)
            if key in rows_by_key:
                raise RuntimeError(f"Duplicate world key {key}")
            item["source_sidecar"] = sidecar.name
            rows_by_key[key] = item
            sources[key] = config_hash

    rows = list(rows_by_key.values())
    rows.sort(key=lambda r: tuple(r.get(k) for k in KEY))
    if not rows:
        raise RuntimeError("No corrected Phase 0 rows found")

    # F0 is a same-(dataset, fold) noise floor.  It is deliberately not pooled
    # across folds before computing world-level excess values.
    f0: dict[tuple, list[dict]] = defaultdict(list)
    for row in rows:
        if row["family"] == "F0":
            f0[(row["dataset"], row["fold"])].append(row)
    floor: dict[tuple, tuple[float, float]] = {}
    floor_rows = []
    for key, values in sorted(f0.items()):
        eligible = [v for v in values if v.get("references_trained")]
        if not eligible:
            continue
        hard = [float(v["corrected_hard_disagreement"]) for v in eligible]
        prob = [float(v["corrected_probability_mae"]) for v in eligible]
        floor[key] = (sum(hard) / len(hard), sum(prob) / len(prob))
        floor_rows.append({"dataset": key[0], "fold": key[1], "n_reference_worlds": len(eligible),
                           "f0_hard_disagreement": floor[key][0],
                           "f0_probability_mae": floor[key][1]})

    world_rows = []
    for row in rows:
        result = {name: number(row.get(name)) for name in KEY}
        result.update({
            "config_hash": row.get("config_hash"), "source_sidecar": row["source_sidecar"],
            "references_trained": row.get("references_trained"),
            "old_balanced_accuracy": number(row.get("balanced_accuracy")),
            "old_positive_fraction": number(row.get("positive_fraction")),
            "old_guard_pass": number(row.get("guard_pass")),
            "corrected_balanced_accuracy": number(row.get("corrected_balanced_accuracy")),
            "corrected_positive_fraction": number(row.get("corrected_positive_fraction")),
            "corrected_guard_pass": number(row.get("corrected_guard_pass")),
            "reference_hard_disagreement_t1": number(row.get("corrected_hard_disagreement")),
            "reference_probability_mae_t1": number(row.get("corrected_probability_mae")),
            "realized_w2_t1_t2": number(row.get("realized_w2_t1_t2")),
            "oracle_t1_t2": number(row.get("oracle_t1_t2")),
        })
        base = floor.get((row["dataset"], row["fold"]))
        if base and row.get("references_trained"):
            result["f0_hard_disagreement"] = base[0]
            result["f0_probability_mae"] = base[1]
            result["excess_hard_disagreement"] = float(row["corrected_hard_disagreement"]) - base[0]
            result["excess_probability_mae"] = float(row["corrected_probability_mae"]) - base[1]
        else:
            result.update({"f0_hard_disagreement": "", "f0_probability_mae": "",
                           "excess_hard_disagreement": "", "excess_probability_mae": ""})
        result["guard_status_changed"] = (row.get("guard_pass") != row.get("corrected_guard_pass"))
        world_rows.append(result)

    metric_groups: dict[tuple, list[dict]] = defaultdict(list)
    for row in world_rows:
        if row["references_trained"] and row["excess_hard_disagreement"] != "":
            metric_groups[tuple(row[x] for x in ("dataset", "family", "direction", "magnitude"))].append(row)
    mapping_rows = []
    for key, values in sorted(metric_groups.items()):
        excess = [float(v["excess_hard_disagreement"]) for v in values]
        mapping_rows.append({"dataset": key[0], "family": key[1], "direction": key[2], "magnitude": key[3],
                             "n_reference_worlds": len(values),
                             "median_hard_disagreement": median(float(v["reference_hard_disagreement_t1"]) for v in values),
                             "median_probability_mae": median(float(v["reference_probability_mae_t1"]) for v in values),
                             "median_excess_hard_disagreement": median(excess),
                             "median_excess_hard_disagreement_pp": 100 * median(excess),
                             "median_excess_probability_mae": median(float(v["excess_probability_mae"]) for v in values),
                             "eligible_1_to_10pp": 0.01 <= median(excess) <= 0.10})

    # Deterministic cap for the phrase "at most 3": lower magnitudes first.
    # The report makes this rule explicit so it can be accepted/replaced in A2.
    for group in defaultdict(list, {k: [r for r in mapping_rows if (r["dataset"], r["family"], r["direction"]) == k]
                                    for k in {(r["dataset"], r["family"], r["direction"]) for r in mapping_rows}}).values():
        eligible = sorted((r for r in group if r["eligible_1_to_10pp"]), key=lambda r: float(r["magnitude"]))
        for rank, row in enumerate(eligible, 1):
            row["retention_rank"] = rank
            row["retained_magnitude"] = rank <= 3
        for row in group:
            row.setdefault("retention_rank", "")
            row.setdefault("retained_magnitude", False)

    guard_groups: dict[tuple, list[dict]] = defaultdict(list)
    for row in world_rows:
        guard_groups[tuple(row[k] for k in ("dataset", "family", "direction", "magnitude", "fold"))].append(row)
    guard_rows = []
    for key, values in sorted(guard_groups.items()):
        corrected_fails = sum(not bool(v["corrected_guard_pass"]) for v in values)
        old_fails = sum(not bool(v["old_guard_pass"]) for v in values)
        changed = sum(bool(v["guard_status_changed"]) for v in values)
        guard_rows.append({"dataset": key[0], "family": key[1], "direction": key[2], "magnitude": key[3], "fold": key[4],
                           "n_worlds": len(values), "old_failures": old_fails, "corrected_failures": corrected_fails,
                           "status_changes": changed,
                           "median_corrected_balanced_accuracy": median(float(v["corrected_balanced_accuracy"]) for v in values),
                           "median_corrected_positive_fraction": median(float(v["corrected_positive_fraction"]) for v in values)})

    fields = list(world_rows[0].keys())
    tag = args.tag
    write_csv(output / f"phase0_worlds_{tag}.csv", world_rows, fields)
    write_csv(output / f"phase0_f0_floor_{tag}.csv", floor_rows, list(floor_rows[0].keys()))
    write_csv(output / f"phase0_mapping_{tag}.csv", mapping_rows, list(mapping_rows[0].keys()))
    write_csv(output / f"phase0_guard_failures_{tag}.csv", guard_rows, list(guard_rows[0].keys()))

    diabetes = [r for r in world_rows if r["dataset"] == "diabetes"]
    diabetes_fail_rate = (sum(not bool(r["corrected_guard_pass"]) for r in diabetes) / len(diabetes)) if diabetes else math.nan
    branch = "Diabetes + HELOC" if diabetes and diabetes_fail_rate <= 0.20 else "Wine + HELOC"
    report = output / f"phase0_analysis_{tag}.md"
    report.write_text(
        "# Phase 0 corrected-frame cache-only aggregation\n\n"
        "This report is derived solely from cached models and corrected sidecars; no training or Phase A work ran.\n\n"
        f"- Corrected worlds aggregated: {len(world_rows)}.\n"
        f"- Worlds with reference-model metrics: {sum(bool(r['references_trained']) for r in world_rows)}.\n"
        f"- Diabetes corrected guard failure rate: {diabetes_fail_rate:.3%}" + (".\n" if diabetes else " (no Diabetes worlds available).\n") +
        f"- Mechanical dataset branch: **{branch}**.\n\n"
        "## Retention implementation\n\n"
        "A magnitude is eligible when its median fold-level excess hard disagreement is in [1, 10] percentage points above the same-dataset/fold F0 floor. When more than three eligible magnitudes occur for a dataset/family/direction, this cache-only script retains the three smallest magnitudes and records `retention_rank`. This tie-break was not in the original preregistration and must remain a draft A2 decision, not a preregistered result.\n\n"
        "## Output files\n\n"
        f"- `phase0_worlds_{tag}.csv`: one T1-frame row per world, including old and corrected guards and excess metrics.\n"
        f"- `phase0_f0_floor_{tag}.csv`: F0 floor by dataset/fold.\n"
        f"- `phase0_mapping_{tag}.csv`: mapping and retention flags for reference-eligible worlds.\n"
        f"- `phase0_guard_failures_{tag}.csv`: guard failures by dataset/family/direction/magnitude/fold.\n",
        encoding="utf-8",
    )
    print(f"Wrote corrected aggregate outputs for {len(world_rows)} worlds ({len(mapping_rows)} mapping groups).")
    if missing:
        print(f"WARNING: {len(missing)} caches/world sidecars missing; see stderr only if unexpected.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
