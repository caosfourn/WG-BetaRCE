"""Read-only original-model diagnostics for base-search failures."""
import pandas as pd
import numpy as np
import joblib
import torch
import stage2 as run

cfg=run.settings(False)
root=run.OUT/'pilot'/cfg['config_hash']
rows=[]
torch.set_num_threads(1)
for _,family,ds,seed,fold in run.jobs(cfg):
    folder=root/f'{family}_{ds}_{seed}_{fold}'
    prep=run.d.DatasetPreprocessor(run.d.Dataset(ds),random_state=345,
        cross_validation_folds=3,fold_idx=fold,one_hot=True)
    _,test,_,_=prep.get_data()
    model=joblib.load(folder/'original/model.joblib')
    with torch.inference_mode():
        probability=model.predict_proba(test.to_numpy(dtype=float))
    queries=pd.read_csv(folder/'queries.csv')
    rows.append(dict(family=family,dataset=ds,seed=seed,fold=fold,
        min_probability=float(np.min(probability)),max_probability=float(np.max(probability)),
        predicted_positive_fraction=float(np.mean(probability>.5)),
        failed_queries=int(queries.cf.isna().sum()),attempted=len(queries),
        config_hash=cfg['config_hash'],commit=cfg['commit']))
pd.DataFrame(rows).to_csv(run.OUT/'original_model_diagnostics.csv',index=False)
print(pd.DataFrame(rows).query("family=='NN' and dataset=='diabetes'").to_string(index=False))
