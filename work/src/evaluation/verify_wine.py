"""Read-only reconciliation of the current Wine F1 cache and published summaries."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import stage3_wine_f1 as wine


def verify():
    jobs = wine.jobs()
    assert len(set(jobs)) == len(jobs) == 60
    frames = []
    for job in jobs:
        folder = wine.output(job)
        assert json.loads((folder / 'input.json').read_text()) == wine.verify(job)
        done = json.loads((folder / 'done.json').read_text())
        assert done['config_hash'] == wine.KEY and done['job'] == list(job)
        summary = pd.read_csv(folder / 'summary.csv')
        queries = pd.read_csv(folder / 'queries.csv')
        assert len(summary) == 8 and len(queries) == 240
        for row in summary.itertuples():
            group = queries[(queries.arm == row.arm) & (queries.delta == row.delta)]
            assert len(group) == group.idx.nunique() == 30
            valid = group.validity.dropna()
            assert len(valid) == row.cert
            np.testing.assert_allclose(
                [valid.mean(), (valid >= row.delta).mean(), group.distance.mean()],
                [row.er, row.coverage, row.distance], atol=1e-12, rtol=0)
        frames.append(summary.assign(fold=job[1], seed=job[2], direction=job[3]))
    worlds = pd.concat(frames, ignore_index=True)
    pd.testing.assert_frame_equal(worlds, pd.read_csv(wine.ROOT / 'worlds.csv'))
    paired = pd.read_csv(wine.ROOT / 'paired_summary.csv')
    keys = ['direction', 'delta', 'arm']
    assert len(paired) == 160 and not paired.duplicated(keys + ['metric']).any()
    groups = worlds.groupby(keys)
    for row in paired.itertuples():
        values = groups.get_group((row.direction, row.delta, row.arm))[row.metric]
        assert values.count() == row.worlds
        np.testing.assert_allclose(values.mean(), row.mean, atol=1e-12, rtol=0)
    print('PASS', wine.KEY, '60 worlds, 14400 query rows, 480 settings, 160 means')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    verify()
