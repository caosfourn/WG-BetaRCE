"""Verify archived file hashes and paired Wine coverage means."""
from pathlib import Path
import hashlib
import json
import pandas as pd

root = Path(__file__).resolve().parents[1]
pub = root / "results/published"
metadata = json.loads((pub / "metadata/provenance.json").read_text())
for path, expected in metadata["sha256"].items():
    if hashlib.sha256((root / path).read_bytes()).hexdigest() != expected:
        raise ValueError(path)

worlds = pd.read_csv(pub / "tables/wine_ablation_worlds.csv")
summary = pd.read_csv(pub / "tables/wine_ablation_paired_summary.csv")
pairs = worlds.pivot(index=["direction", "delta", "fold", "seed"], columns="arm", values="coverage")
if pairs.shape != (240, 2) or pairs.isna().any().any():
    raise ValueError("Incomplete pairs")
for (direction, delta), rows in pairs.groupby(level=[0, 1]):
    row = summary.query("direction == @direction and delta == @delta and metric == 'coverage'")
    for col in ["full", "trans"]:
        mean = rows[col + "_16_joint"].mean()
        if len(rows) != 30 or abs(mean - row[col + "16"].item()) > 1e-10:
            raise ValueError((direction, delta))
    print(direction, delta, rows.mean().round(5).to_dict())
