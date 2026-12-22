"""Diagnose the test conditions whose original-code metrics are degenerate (pearson_de == 0,
frac_in_range_45_55 missing) and quantify the effect of excluding them.

Writes results/05_scFoundation/degenerate_de_check.tsv and degenerate_de_impact.tsv.
No existing file is overwritten. Read-only w.r.t. runs/ and processed/.
"""
import json, pickle, sys
import numpy as np, pandas as pd

REPO = '/home/ubuntu/rba-experiments'
RES = f'{REPO}/results/05_scFoundation'
GEARS_DIR = '/data/rba/raw/scfoundation/repo/GEARS'
DDIR = '/data/rba/processed/05_scFoundation/data/gse133344_k562gi_oe_pert227_84986_19264_withtotalcount'
sys.path.insert(0, f'{REPO}/scripts'); sys.path.insert(0, f'{REPO}/scripts/papers/05_scFoundation'); sys.path.insert(0, GEARS_DIR)
import audit_helpers as ah
from gears.utils import filter_pert_in_go

import anndata as ad
adata = ad.read_h5ad(f'{DDIR}/perturb_processed.h5ad')
g2g = pickle.load(open('/data/rba/processed/05_scFoundation/data/gene2go.pkl', 'rb'))
pert_names = np.unique(list(g2g.keys()))
adata = adata[adata.obs.condition.apply(lambda x: filter_pert_in_go(x, pert_names)).values].copy()
X = adata.X.tocsr(); conds_cell = adata.obs.condition.astype(str).values
spf = f'{DDIR}/splits/gse133344_k562gi_oe_pert227_84986_19264_withtotalcount_simulation_1_0.75'
set2c = pickle.load(open(spf + '.pkl', 'rb')); TEST_SG = pickle.load(open(spf + '_subgroup.pkl', 'rb'))['test_subgroup']
cond2sg = {c: k for k, v in TEST_SG.items() for c in v}
test_conds = list(set2c['test'])

rows = []
for c in test_conds:
    de = ah.de_idx_for(adata, c)
    T = np.asarray(X[conds_cell == c].toarray(), dtype=np.float32)[:, de]
    tmean = T.mean(0); mn, mx = T.min(0), T.max(0)
    zero_des = np.intersect1d(np.where(mn == 0)[0], np.where(mx == 0)[0])
    rows.append({'condition': c, 'subgroup': cond2sg[c], 'n_cells': T.shape[0], 'n_de_idx': len(de),
                 'n_de_all_zero_cells': len(zero_des), 'n_de_nonzero': 20 - len(zero_des),
                 'truth_de_mean_std': float(tmean.std()), 'truth_de_mean_n_unique': int(len(np.unique(np.round(tmean, 12)))),
                 'truth_de_mean_max': float(tmean.max()),
                 'degenerate_pearson_de': bool(tmean.std() == 0), 'degenerate_frac_in_range': bool(len(zero_des) == 20)})
D = pd.DataFrame(rows)
D.to_csv(f'{RES}/degenerate_de_check.tsv', sep='\t', index=False)
print('degenerate pearson_de (constant truth_de mean):', int(D.degenerate_pearson_de.sum()),
      '| all-20-DE-zero:', int(D.degenerate_frac_in_range.sum()))
print(D[D.degenerate_pearson_de][['condition', 'subgroup', 'n_de_idx', 'n_de_nonzero', 'truth_de_mean_max', 'truth_de_mean_n_unique']].to_string(index=False))

# ---- impact ----
P = pd.read_csv(f'{RES}/per_condition_metrics.tsv', sep='\t')
deg = set(D[D.degenerate_pearson_de].condition)
imp = []
for ms, g in P.groupby('method_scope'):
    g = g.set_index('condition')
    for sg in ['unseen_single', 'combo_seen2', 'combo_seen1', 'combo_seen0']:
        cs = [c for c in TEST_SG[sg] if c in g.index]
        if not cs: continue
        keep = [c for c in cs if c not in deg]
        for metric in ['mse_de', 'pearson_de']:
            imp.append({'method_scope': ms, 'subgroup': sg, 'metric': metric, 'n_all': len(cs), 'n_excl_degenerate': len(keep),
                        'mean_including_degenerate': g.loc[cs, metric].mean(), 'mean_excluding_degenerate': g.loc[keep, metric].mean()})
    cs = list(g.index); keep = [c for c in cs if c not in deg]
    for metric in ['mse_de', 'pearson_de']:
        imp.append({'method_scope': ms, 'subgroup': 'all_test', 'metric': metric, 'n_all': len(cs), 'n_excl_degenerate': len(keep),
                    'mean_including_degenerate': g.loc[cs, metric].mean(), 'mean_excluding_degenerate': g.loc[keep, metric].mean()})
I = pd.DataFrame(imp)
I['abs_diff'] = I.mean_excluding_degenerate - I.mean_including_degenerate
I.to_csv(f'{RES}/degenerate_de_impact.tsv', sep='\t', index=False)

# ---- claim audit recomputation on combo_seen2 excluding degenerate conditions ----
out = []
for scope in ['train', 'train+val']:
    for metric in ['mse_de']:
        for add in ['Additive-Single', 'Additive-Regression']:
            A = P[P.method_scope == f'{add}|{scope}'].set_index('condition')
            app = [c for c in TEST_SG['combo_seen2'] if c in A.index]
            for excl in [False, True]:
                cs = [c for c in app if not (excl and c in deg)]
                for m in ['scFoundation', 'GEARS (baseline)']:
                    M = P[P.method_scope == f'{m}|model'].set_index('condition')
                    a, b = A.loc[cs, metric], M.loc[cs, metric]        # MSE: lower better -> delta = M(D)-M(A) sign-flipped
                    est, lo, hi, n = ah.paired_bootstrap(a, b, n=10000)   # a-b = additive - original (<0 -> additive better)
                    # paired_bootstrap(a=additive, b=original) = MSE(D)-MSE(A) = M(A)-M(D) in higher-is-better units
                    out.append({'info_scope': scope, 'metric': metric, 'additive': add, 'original_method': m,
                                'exclude_degenerate': excl, 'n': n, 'additive_mean': a.mean(), 'original_mean': b.mean(),
                                'delta_orig_minus_add_higher_better': est, 'ci_low': lo, 'ci_high': hi,
                                'verdict': '逆転' if hi < 0 else ('原著手法が有意に優れる' if lo > 0 else '明確な差なし')})
C = pd.DataFrame(out); C.to_csv(f'{RES}/degenerate_de_claim_sensitivity.tsv', sep='\t', index=False)
print()
print(C.round(4).to_string(index=False))
