"""RBA wrapper around the official Scouter Norman script (scouter_misc code/Scouter/run_scouter_norman.py, commit 6f2c83e).

Changes vs. the official script (see run_scouter_norman.diff): paths and embedding are CLI arguments; one split per call;
optional external split file (for the *additional* same-test-set analysis on GEARS splits); additionally saves the
split table, predicted means for all genes, loss history, timing and peak VRAM. Training/evaluation code is unchanged:
`subgroup`, `split_list_by_ratio`, `condition_sort`, gene alias renaming, ScouterData/Scouter calls and hyperparameters
(loss_lambda=0.05, lr=0.001, defaults otherwise) are copied verbatim.
"""
import argparse, json, os, pickle, random, time
import anndata as ad
import numpy as np
import pandas as pd
import torch
from scouter import Scouter, ScouterData


def set_seeds(seed=24):
    np.random.seed(seed)
    random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


# Normalize the condition name. Make "A+B" and "B+A" the same
def condition_sort(x):
    return '+'.join(sorted(x.split('+')))


def split_list_by_ratio(lst, ratios, seed):
    random.seed(seed)
    random.shuffle(lst)
    total_ratio = sum(ratios)
    total_length = len(lst)
    num_splits = len(ratios)
    if total_length < num_splits:
        raise ValueError("The length of the list must be greater than or equal to the number of ratios.")
    sizes = [max(1, int(total_length * ratio / total_ratio)) for ratio in ratios]
    while sum(sizes) > total_length:
        sizes[sizes.index(max(sizes))] -= 1
    sizes[-1] += total_length - sum(sizes)
    splits = []
    current_index = 0
    for size in sizes:
        splits.append(lst[current_index:current_index + size])
        current_index += size
    return splits


def subgroup(pert_list, seed):
    uniq_perts = pert_list.copy()
    uniq_perts.remove('ctrl')
    uniq_combos = [p for p in uniq_perts if 'ctrl' not in p.split('+')]
    uniq_singles = [p for p in uniq_perts if 'ctrl' in p.split('+')]
    test_single, val_single, train_single = split_list_by_ratio(uniq_singles, [0.2, 0.05, 0.75], seed=seed)
    combo_seen0 = [p for p in uniq_combos if sum([i + '+ctrl' in train_single for i in p.split('+')]) == 0]
    combo_seen1 = [p for p in uniq_combos if sum([i + '+ctrl' in train_single for i in p.split('+')]) == 1]
    combo_seen2 = [p for p in uniq_combos if sum([i + '+ctrl' in train_single for i in p.split('+')]) == 2]
    test_seen0, val_seen0, train_seen0 = split_list_by_ratio(combo_seen0, [0.2, 0.1, 0.7], seed=seed)
    test_seen1, val_seen1, train_seen1 = split_list_by_ratio(combo_seen1, [0.2, 0.1, 0.7], seed=seed)
    test_seen2, val_seen2, train_seen2 = split_list_by_ratio(combo_seen2, [0.2, 0.1, 0.7], seed=seed)
    test_all = test_single + test_seen0 + test_seen1 + test_seen2
    val_all = val_single + val_seen0 + val_seen1 + val_seen2
    train_all = train_single + train_seen0 + train_seen1 + train_seen2
    group = ['train' if p in train_all else 'val' if p in val_all else 'test' for p in uniq_perts]
    subgroup = []
    for p in uniq_perts:
        if p in uniq_singles:
            subgroup.append('single')
        elif p in combo_seen0:
            subgroup.append('seen0')
        elif p in combo_seen1:
            subgroup.append('seen1')
        elif p in combo_seen2:
            subgroup.append('seen2')
    return pd.DataFrame({'group': group, 'subgroup': subgroup}, index=uniq_perts)


ALIASES = {'MAP3K21': 'KIAA1804', 'FOXL2NB': 'C3orf72', 'RHOXF2B': 'RHOXF2BB', 'MIDEAS': 'ELMSAN1', 'CBARP': 'C19orf26'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--split', type=int, required=True)
    ap.add_argument('--data', default='/data/rba/processed/08_Scouter/gears_data/norman/perturb_processed.h5ad')
    ap.add_argument('--embd', required=True, help='pickle {gene: vector}')
    ap.add_argument('--out', required=True)
    ap.add_argument('--split_table', default=None, help='optional TSV (condition, group, subgroup) replacing subgroup(); additional analysis only')
    ap.add_argument('--max_epochs', type=int, default=40)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    t0 = time.time()
    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()
    split = a.split
    set_seeds(24)
    adata = ad.read_h5ad(a.data)
    adata.obs['condition'] = adata.obs['condition'].astype(str).apply(lambda x: condition_sort(x)).astype('category')
    adata.uns = {}; adata.obs.drop('condition_name', axis=1, inplace=True)
    with open(a.embd, 'rb') as f:
        embd = pd.DataFrame(pickle.load(f)).T
    ctrl_row = pd.DataFrame([np.zeros(embd.shape[1])], columns=embd.columns, index=['ctrl'])
    embd = pd.concat([ctrl_row, embd])
    embd.rename(index=ALIASES, inplace=True)

    if a.split_table is None:
        splt_df = subgroup(list(adata.obs.condition.unique()), seed=split)
    else:
        splt_df = pd.read_csv(a.split_table, sep='\t', index_col=0)
    splt_df.to_csv(f'{a.out}/split_table_{split}.tsv', sep='\t')
    if a.split_table is not None:  # additional analysis: drop conditions outside the external split (e.g. GEARS GO filter)
        keep = set(splt_df[splt_df.group.isin(['train', 'val', 'test'])].index) | {'ctrl'}
        adata = adata[adata.obs.condition.isin(keep)].copy()
        adata.obs['condition'] = adata.obs['condition'].cat.remove_unused_categories()
    test_conds = list(splt_df[splt_df.group == 'test'].index)
    val_conds = list(splt_df[splt_df.group == 'val'].index)

    pertdata = ScouterData(adata, embd, 'condition', 'gene_name')
    pertdata.setup_ad('embd_index')
    pertdata.gene_ranks()
    pertdata.get_dropout_non_zero_genes()
    pertdata.split_Train_Val_Test(val_conds=val_conds, test_conds=test_conds, seed=split)
    t_prep = time.time() - t0

    scouter_model = Scouter(pertdata)
    scouter_model.model_init()
    t1 = time.time()
    scouter_model.train(loss_lambda=0.05, lr=0.001, n_epochs=a.max_epochs)
    t_train = time.time() - t1
    metric_df = scouter_model.evaluate().assign(split=split)
    test_df = splt_df[splt_df.group == 'test'].copy()
    metric_df.loc[test_df.index.intersection(metric_df.index), 'subgroup'] = test_df.loc[test_df.index.intersection(metric_df.index), 'subgroup'].values
    metric_df.to_csv(f'{a.out}/Scouter_norman_result_{split}.csv')

    test_conds = list(scouter_model.test_adata.obs[scouter_model.key_label].unique())
    test_conds.remove('ctrl')
    test_result, pred_means = {}, {}
    for condition in test_conds:
        degs = scouter_model.all_adata.uns['top20_degs_non_dropout'][condition]
        degs = np.setdiff1d(degs, np.where(np.isin(scouter_model.all_adata.var[scouter_model.key_var_genename].values, condition.split('+'))))
        full = scouter_model.pred([condition])[condition]
        pred_means[condition] = full.mean(axis=0)
        pred = full[:, degs]
        ctrl = scouter_model.ctrl_adata.X.toarray()[:, degs]
        true = scouter_model.all_adata[scouter_model.all_adata.obs[scouter_model.key_label] == condition].X.toarray()[:, degs]
        degs_name = np.array(scouter_model.all_adata.var.iloc[degs].gene_name.values)
        test_result[condition] = {'Pred': pred, 'Ctrl': ctrl, 'Truth': true, 'DE_idx': degs, 'DE_name': degs_name}
    with open(f'{a.out}/Scouter_norman_{split}.pkl', 'wb') as f:
        pickle.dump(test_result, f)
    pd.DataFrame(pred_means).T.to_pickle(f'{a.out}/pred_means_{split}.pkl')
    # train/val/test condition lists actually used + DEG dict + matched/unmatched genes
    info = {'split': split, 'embd': a.embd, 'data': a.data, 'n_cells_after_setup': int(pertdata.adata.n_obs),
            'unmatched_genes': [str(g) for g in pertdata.unmatched_genes],
            'train_conds': [str(c) for c in pertdata.train_conds], 'val_conds': [str(c) for c in pertdata.val_conds],
            'test_conds': [str(c) for c in pertdata.test_conds],
            'n_train_cells': int(pertdata.train_adata.n_obs), 'n_val_cells': int(pertdata.val_adata.n_obs), 'n_test_cells': int(pertdata.test_adata.n_obs),
            'loss_history': scouter_model.loss_history, 'n_epochs_run': len(scouter_model.loss_history['train_loss']),
            'seconds_prep': t_prep, 'seconds_train': t_train, 'seconds_total': time.time() - t0,
            'peak_vram_gb': (torch.cuda.max_memory_allocated() / 1e9) if torch.cuda.is_available() else None,
            'device': str(scouter_model.device), 'torch': torch.__version__}
    with open(f'{a.out}/run_info_{split}.json', 'w') as f:
        json.dump(info, f, indent=1)
    with open(f'{a.out}/degs_top20_non_dropout_{split}.pkl', 'wb') as f:
        pickle.dump({k: np.asarray(v) for k, v in scouter_model.all_adata.uns['top20_degs_non_dropout'].items()}, f)
    torch.save(scouter_model.network.state_dict(), f'{a.out}/model_{split}.pt')
    print(json.dumps({k: v for k, v in info.items() if k not in ('train_conds', 'val_conds', 'test_conds', 'loss_history')}))


if __name__ == '__main__':
    main()
