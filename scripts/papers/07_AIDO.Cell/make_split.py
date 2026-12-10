"""CPU: create/verify the seed-1 simulation split through the fork's load() path (as every training run does)."""
import os, sys, pickle, hashlib, json, numpy as np
os.chdir('/data/rba/cache/07_AIDO.Cell/work/GEARS'); sys.path.insert(0, '.')
import anndata as ad
from gears import PertData
D = '/data/rba/processed/07_AIDO.Cell/data/'; N = 'gse133344_k562gi_oe_pert227_84986_19264_withtotalcount'
# DE genes: figshare file vs recomputed by new_data_process
a0 = ad.read_h5ad(D + N + '.h5ad', backed='r'); a1 = ad.read_h5ad(D + N + '/perturb_processed.h5ad', backed='r')
r0, r1 = a0.uns['rank_genes_groups_cov_all'], a1.uns['rank_genes_groups_cov_all']
same = sum(list(r0[k][:20]) == list(r1[k][:20]) for k in r1); sameset = sum(set(r0[k][:20]) == set(r1[k][:20]) for k in r1)
print(f'top20 DE identical (ordered) {same}/{len(r1)}, as sets {sameset}/{len(r1)}')
pd_ = PertData(D); pd_.load(data_path=D + N)
for seed in [1]:
    pd_.prepare_split(split='simulation', seed=seed, train_gene_set_size=0.75)
    s2 = pd_.set2conditions; sub = pd_.subgroup
    cond = pd_.adata.obs.condition.astype(str).values
    info = {'seed': seed, 'n_cells_after_go_filter': int(len(cond)), 'n_conditions': int(len(set(cond))),
            'sets': {k: {'n_conditions': len(v), 'n_cells': int(np.isin(cond, v).sum())} for k, v in s2.items()},
            'test_subgroup': {k: len(v) for k, v in sub['test_subgroup'].items()},
            'val_subgroup': {k: len(v) for k, v in sub['val_subgroup'].items()},
            'perturb_processed_md5': hashlib.md5(open(D + N + '/perturb_processed.h5ad', 'rb').read()).hexdigest(),
            'code': 'scFoundation GEARS fork 397631c (+RBA patch, data path unchanged), PertData.prepare_split(simulation, seed, 0.75)'}
    print(json.dumps(info, indent=1))
    json.dump(info, open(f'/home/ubuntu/rba-experiments/results/07_AIDO.Cell/split_seed{seed}.json', 'w'), indent=1)
    json.dump({'set2conditions': s2, 'subgroup': sub}, open(f'/home/ubuntu/rba-experiments/results/07_AIDO.Cell/split_seed{seed}_conditions.json', 'w'), indent=1)
