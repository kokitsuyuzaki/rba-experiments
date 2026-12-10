"""Verify that DE-gene lists computed in rba-gears (used for the processed h5ad) equal those from rba-genecompass."""
import sys, pickle, numpy as np, scanpy as sc, scipy.sparse as sp
sys.path.insert(0, '/data/rba/raw/genecompass_repo/GeneCompass/downstream_tasks/gears/gears_code')
from geares.data_utils import get_DE_genes, get_dropout_non_zero_genes
ref = sc.read_h5ad('/data/rba/processed/06_GeneCompass/data/norman_by_new_propress/perturb_processed.h5ad')
a = sc.read_h5ad('/data/rba/raw/gears/norman/perturb_processed.h5ad')
tok = pickle.load(open('/data/rba/raw/genecompass_repo/GeneCompass/prior_knowledge/human_mouse_tokens.pickle', 'rb'))
b = a[:, np.array([g in tok for g in a.var.index])].copy(); del a
b.uns = {}; b.layers = {}; b.obs = b.obs[['condition', 'cell_type']].copy(); b.obs['flag'] = range(b.n_obs)
b = get_DE_genes(b, False); b = get_dropout_non_zero_genes(b)
for k in ['rank_genes_groups_cov_all', 'top_non_dropout_de_20']:
    same = all(list(np.asarray(ref.uns[k][c])[:20]) == list(np.asarray(b.uns[k][c])[:20]) for c in ref.uns[k])
    print(k, 'top20 identical for all conditions:', same)
print('X identical:', (ref.X != b.X).nnz == 0)
