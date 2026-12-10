"""06 GeneCompass: reconstruct the GEARS input dataset used by the GeneCompass GEARS code, and the split.

Run with env rba-genecompass (CPU only). Uses the authors' vendored GEARS copy (geares/, GEARS 0.0.3 based)
from the cloned repo WITHOUT modification:
  * genes: GEARS Norman (Dataverse 6154020) genes whose Ensembl ID is in the GeneCompass token dictionary
    (prior_knowledge/human_mouse_tokens.pickle). This reproduces EXACTLY the 3,040-gene list (same order)
    stored in the authors' released GEARS config (model_folder/config_0617id_only_.pkl, key gene_list).
  * expression: GEARS X subset to those genes (assumption: no re-normalisation; not stated anywhere).
  * cells: all cells (assumption: the GeneCompass cell filter `cell.pkl` is not public; in hexincode.ipynb
    the per-cell layer is assigned to the whole h5ad, so its length equals n_obs of the input h5ad).
  * obs['flag'] = range(n_obs) (as in preprocess_data.ipynb / hexincode.ipynb cell 3).
  * DE genes recomputed by geares PertData.new_data_process (as in hexincode.ipynb cell 5 comment).
  * split: PertData.load(data_path) + prepare_split('simulation', seed=1) (gears_work.py).
Outputs: /data/rba/processed/06_GeneCompass/data/norman_by_new_propress/ and small TSV/JSON in results/.
"""
import os, sys, json, pickle, hashlib, datetime
import numpy as np, pandas as pd, scanpy as sc, scipy.sparse as sp

REPO = '/data/rba/raw/genecompass_repo/GeneCompass'
sys.path.insert(0, os.path.join(REPO, 'downstream_tasks/gears/gears_code'))
from geares import PertData  # noqa: E402

RAW = '/data/rba/raw/gears/norman/perturb_processed.h5ad'
DATA = '/data/rba/processed/06_GeneCompass/data'
RES = '/home/ubuntu/rba-experiments/results/06_GeneCompass'
os.makedirs(DATA, exist_ok=True)
os.makedirs(RES, exist_ok=True)

def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 24), b''):
            h.update(b)
    return h.hexdigest()

meta = {'raw_h5ad': RAW, 'raw_md5': md5(RAW), 'date': datetime.datetime.now().isoformat(timespec='seconds')}
cfg_genes = json.load(open(sys.argv[1]))['gene_list'] if len(sys.argv) > 1 else None

ds_dir = os.path.join(DATA, 'norman_by_new_propress')
if not os.path.exists(os.path.join(ds_dir, 'perturb_processed.h5ad')):
    a = sc.read_h5ad(RAW)
    tok = pickle.load(open(os.path.join(REPO, 'prior_knowledge/human_mouse_tokens.pickle'), 'rb'))
    keep = np.array([g in tok for g in a.var.index])
    b = a[:, keep].copy()
    del a
    if cfg_genes is not None:
        assert list(b.var.gene_name) == cfg_genes, 'gene list differs from authors config'
        meta['gene_list_equals_author_config'] = True
    if not sp.issparse(b.X):
        b.X = sp.csr_matrix(b.X)
    b.uns = {}
    b.layers = {}
    b.obs = b.obs[['condition', 'cell_type']].copy()
    b.obs['flag'] = range(b.n_obs)
    meta.update({'n_obs_input': int(b.n_obs), 'n_vars_input': int(b.n_vars), 'x_max': float(b.X.max())})
    pd_ = PertData(DATA)
    pd_.new_data_process(dataset_name='norman_by_new_propress', adata=b)

pert_data = PertData(DATA)
pert_data.load(data_path=ds_dir)
meta['gene2go_md5'] = md5(os.path.join(DATA, 'gene2go_all.pkl'))
meta['processed_h5ad_md5'] = md5(os.path.join(ds_dir, 'perturb_processed.h5ad'))
ad_ = pert_data.adata
meta.update({'n_obs_after_go_filter': int(ad_.n_obs), 'n_vars': int(ad_.n_vars),
             'n_conditions': int(ad_.obs.condition.nunique()), 'num_perts_go_graph': int(len(pert_data.pert_names))})
pert_data.prepare_split(split='simulation', seed=1)
s2c = pert_data.set2conditions
sub = pert_data.subgroup
rows = []
for s, conds in s2c.items():
    for c in conds:
        rows.append({'set': s, 'condition': c})
sets = pd.DataFrame(rows)
grp = {c: g for g, cs in sub['test_subgroup'].items() for c in cs}
sets['test_subgroup'] = sets.condition.map(grp).fillna('')
sets['n_genes'] = sets.condition.apply(lambda x: len([g for g in x.split('+') if g != 'ctrl']))
ncell = ad_.obs.condition.value_counts()
sets['n_cells'] = sets.condition.map(ncell).astype(int)
sets.to_csv(os.path.join(RES, 'split_sets_seed1.tsv'), sep='\t', index=False)
meta['split'] = {s: {'n_single_labels': int(((sets.set == s) & (sets.n_genes == 1)).sum()),
                     'n_combos': int(((sets.set == s) & (sets.n_genes == 2)).sum()),
                     'n_cells': int(sets.loc[sets.set == s, 'n_cells'].sum())} for s in s2c}
meta['test_subgroup'] = {g: len(v) for g, v in sub['test_subgroup'].items()}
meta['split_file'] = os.path.join(ds_dir, 'splits', 'norman_by_new_propress_simulation_1_0.75.pkl')
meta['split_md5'] = md5(meta['split_file'])
json.dump(meta, open(os.path.join(RES, 'dataset_split_meta.json'), 'w'), indent=1)
print(json.dumps(meta, indent=1))
