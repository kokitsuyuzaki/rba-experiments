"""Regenerate the GEARS simulation splits (seed 1-5) used by Scouter's GEARS/biolord comparison (scouter_misc
code/GEARS/run_gears_norman.py L14-16: PertData.load('norman'); prepare_split('simulation', seed)).
Env rba-gears-split (cell-gears 0.1.2, CPU). Loading/GO filtering as in gears/pertdata.py load() (cell_graphs.pkl not
built; not used by prepare_split) - same approach as scripts/gears_split_check.py. Split pkls are written under the
paper-specific data dir (/data/rba/processed/08_Scouter/gears_data/norman/splits), never into shared raw.
Usage: python -I make_gears_splits.py --data /data/rba/processed/08_Scouter/gears_data --out <dir>
"""
import argparse, json, os, sys
from pathlib import Path
import pandas as pd
import scanpy as sc
from gears import PertData
from gears.utils import filter_pert_in_go
import gears

ap = argparse.ArgumentParser(); ap.add_argument('--data', required=True); ap.add_argument('--out', required=True)
a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
pd_ = PertData(a.data)
data_path = os.path.join(pd_.data_path, 'norman')
pd_.dataset_name = 'norman'; pd_.dataset_path = data_path
pd_.adata = sc.read_h5ad(os.path.join(data_path, 'perturb_processed.h5ad'))
pd_.set_pert_genes()
keep = pd_.adata.obs[pd_.adata.obs.condition.apply(lambda x: filter_pert_in_go(x, pd_.pert_names))]
pd_.adata = pd_.adata[keep.index.values, :]
rows = []
for seed in range(1, 6):
    pd_.prepare_split(split='simulation', seed=seed)
    sub = {c: k for k, v in pd_.subgroup['test_subgroup'].items() for c in v}
    for s, cs in pd_.set2conditions.items():
        for c in cs:
            rows.append({'seed': seed, 'condition': c, 'group': s, 'gears_subgroup': sub.get(c, '')})
df = pd.DataFrame(rows)
df.to_csv(out / 'gears_split_conditions.tsv', sep='\t', index=False)
(out / 'gears_split_meta.json').write_text(json.dumps({'cell_gears': gears.__version__ if hasattr(gears, '__version__') else 'see env',
    'n_cells_after_go_filter': int(pd_.adata.n_obs), 'n_conditions': int(pd_.adata.obs.condition.nunique())}, indent=1))
print(df.groupby(['seed', 'group']).size().unstack(), df[df.group == 'test'].groupby(['seed', 'gears_subgroup']).size().unstack())
