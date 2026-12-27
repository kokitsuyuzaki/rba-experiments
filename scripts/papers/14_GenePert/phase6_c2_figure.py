"""RBA Phase 6 C2 (14 GenePert): figure of the 2x2 cells and of the arm-vs-additive comparison (Norman)."""
import sys
import pandas as pd, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

out = sys.argv[1]
cells = pd.read_csv(f"{out}/factorial_cells_norman.tsv", sep='\t')
summ = pd.read_csv(f"{out}/additive_comparison_norman.tsv", sep='\t')
fig, ax = plt.subplots(2, 2, figsize=(12.5, 7))

# left: 2x2 factorial (GenePert GPT-4, sum features)
c = cells[(cells.row == 'GenePert (GPT-4)') & (cells.variant == 'sum')
          & (cells.scheme.isin(['test_corr', 'nested_corr']))]
lbl = {('shifted', 'test_corr'): '(a) shifted labels\n+ test selection\n= published procedure',
       ('correct', 'test_corr'): '(b) labels fixed',
       ('shifted', 'nested_corr'): '(c) leakage fixed\n(nested CV)',
       ('correct', 'nested_corr'): '(d) both fixed'}
order = [('shifted', 'test_corr'), ('correct', 'test_corr'), ('shifted', 'nested_corr'), ('correct', 'nested_corr')]
for i, (met, ylab) in enumerate([('rmse_x100', 'RMSE x1e-2 (low=good)'), ('corr', 'Pearson delta (high=good)')]):
    v = [float(c[(c.labels == a) & (c.scheme == b)][met].iloc[0]) for a, b in order]
    n = [int(c[(c.labels == a) & (c.scheme == b)]['n'].iloc[0]) for a, b in order]
    ax[i, 0].bar(range(4), v, color=['#999', '#4c78a8', '#999', '#4c78a8'])
    ax[i, 0].set_xticks(range(4))
    ax[i, 0].set_xticklabels([lbl[k] for k in order], fontsize=7)
    ax[i, 0].set_ylabel(ylab, fontsize=8)
    ax[i, 0].set_title('2x2: GenePert (GPT-4), Norman Table 3 doubles', fontsize=9)
    for x, (vv, nn) in enumerate(zip(v, n)):
        ax[i, 0].text(x, vv, f"{vv:.3f}\nn={nn}", ha='center', va='bottom', fontsize=7)
    ax[i, 0].set_ylim(0, max(v) * 1.35)

# right: arms vs additive models on the correct-label sets
keep = ['GenePert (GPT-4) [sum, nested_corr]', 'GenePert (GPT-3.5) [sum, nested_corr]',
        'GenePert (GPT-4) [interaction, nested_corr]', 'GenePert (GPT-4) [interaction_l2, nested_corr]',
        'Train mean [sum, nested_corr]', 'Additive-Single', 'Additive-Regression']
short = ['GP GPT-4\n(sum)', 'GP GPT-3.5\n(sum)', 'GP GPT-4\n(interaction)', 'GP GPT-4\n(inter. L2)',
         'Train mean', 'Add-Single', 'Add-Regression']
for i, (met, ylab) in enumerate([('rmse_x100', 'RMSE x1e-2 (low=good)'), ('corr', 'Pearson delta (high=good)')]):
    s = summ[summ.subset == 'regression_estimable'].set_index('method').reindex(keep)
    v = s[met].to_numpy()
    col = ['#999'] * 5 + ['#d95f02', '#1b9e77']
    ax[i, 1].bar(range(len(keep)), np.where(s.n_with_value == s.n, v, np.nan), color=col)
    ax[i, 1].set_xticks(range(len(keep)))
    ax[i, 1].set_xticklabels(short, fontsize=7)
    ax[i, 1].set_ylabel(ylab, fontsize=8)
    ax[i, 1].set_title('leakage-free selection (nested CV), Norman, n=129 (regression-estimable)', fontsize=9)
    for x, vv in enumerate(v):
        if np.isfinite(vv) and s.n_with_value.iloc[x] == s.n.iloc[x]:
            ax[i, 1].text(x, vv, f"{vv:.3f}", ha='center', va='bottom', fontsize=7)
fig.suptitle('Phase 6 C2: 14 GenePert — label-shift vs model-selection leakage, interaction features, additive baselines [RBA]', fontsize=10)
fig.tight_layout()
for ext in ['png', 'svg']:
    fig.savefig(f"{out}/phase6_c2_norman.{ext}", dpi=110)
print('figure written')
