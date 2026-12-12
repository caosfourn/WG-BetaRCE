"""Validate completed Stage 2 artifacts without touching earlier stages."""
import json
import numpy as np
import pandas as pd
import stage2 as run


def main():
    cfg=run.settings(False)
    root=run.OUT/'pilot'/cfg['config_hash']
    checks=[]
    for _,family,ds,seed,fold in run.jobs(cfg):
        folder=root/f'{family}_{ds}_{seed}_{fold}'
        complete=json.loads((folder/'complete.json').read_text())
        assert complete['config_hash']==cfg['config_hash']
        identities=json.loads((folder/'identities.json').read_text())
        ref=identities['reference']
        assert len(ref)==30
        refids={r['id'] for r in ref}
        reftuples={json.dumps(r['identity']) for r in ref}
        assert len(refids)==len(reftuples)==30
        for name,members in identities['ensembles'].items():
            assert len(members)==32
            ids={r['id'] for r in members}
            tuples={json.dumps(r['identity']) for r in members}
            assert len(ids)==len(tuples)==32
            assert not ids.intersection(refids)
            assert not tuples.intersection(reftuples)
            assert json.dumps(identities['original']) not in tuples
        assert json.dumps(identities['original']) not in reftuples
        q=pd.read_csv(folder/'queries.csv')
        assert len(q)==30 and q.row_id.nunique()==30
        recipe=json.loads((folder/'recipe.json').read_text())
        assert not set(recipe['training']).intersection(recipe['validation'])
        assert not set(recipe['D1']).intersection(recipe['D2'])
        if family=='LR':
            t=pd.read_csv(folder/'theorem.csv')
            assert len(t)==128
            assert np.isfinite(t.gradient_residual).all()
            assert t.gradient_residual.max()<1e-7
            assert 'Arch' not in identities['ensembles']
        checks.append(dict(setting=folder.name,passed=True))
    run.d.save_json(run.OUT/'validation.json',dict(config=cfg,checks=checks))
    print(f'{len(checks)} settings passed artifact validation')


if __name__=='__main__':
    main()
