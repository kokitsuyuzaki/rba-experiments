"""RBA Phase 6 C2 (14 GenePert): verification that cell (a) of the 2x2 design reproduces the Phase 2
published-procedure Table 3, and cell (b) the corrected-label values.

Usage: python -I phase6_c2_verify.py <ds_label> <run_dir> <phase3_results_dir>
"""
import sys
import numpy as np
import pandas as pd

ds, run, p3 = sys.argv[1:4]
cells = pd.read_csv(f"/home/ubuntu/rba-experiments/results/phase6/14_GenePert/factorial_cells_{ds}.tsv", sep='\t')
t3 = pd.read_csv(f"{p3}/table3_published_procedure.tsv", sep='\t')
corr_lbl = pd.read_csv(f"{p3}/doubles_all_models_correct_labels.tsv", sep='\t')
sel = pd.read_csv(f"/home/ubuntu/rba-experiments/results/phase6/14_GenePert/selection_by_cell_{ds}.tsv", sep='\t')

name = {'GPT-4': 'GenePert (GPT-4)', 'GPT-3.5': 'GenePert (GPT-3.5)', 'train_condition': 'Train mean'}
ok = True
print(f"--- {ds}: cell (a) shifted x test_corr  vs  Phase 2 table3_published_procedure.tsv ---")
for _, r in t3.iterrows():
    row = name[r['row']]
    c = cells[(cells.row == row) & (cells.variant == 'sum') & (cells.labels == 'shifted')
              & (cells.scheme == 'test_corr')].iloc[0]
    for got, exp, lab in [(c.rmse_x100, 100 * r['rmse'], 'rmse_x100'), (c['corr'], r['corr'], 'corr'),
                          (c.n, r['n'], 'n')]:
        # rtol 1e-6: the released Train-mean row averages float32 scalars (TrainConditionModel predicts
        # float32, so mean_squared_error returns float32 and utils' np.mean sums in float32), which makes
        # Phase 2's published value differ from a float64 average in the 8th significant digit.
        good = np.isclose(got, exp, rtol=1e-6, atol=1e-9)
        ok &= bool(good)
        print(f"  {row:22s} {lab:10s} phase6={got:.10g} phase2={exp:.10g} {'OK' if good else 'MISMATCH'}")

print(f"--- {ds}: cell (b) correct x test_corr vs Phase 2 doubles_all_models_correct_labels.tsv ---")
for _, r in t3.iterrows():
    row = name[r['row']]
    emb = 'GPT-4' if r['row'] == 'train_condition' else r['row']
    fam_par = sel[(sel.dataset == ds) & (sel.variant == 'sum') & (sel.scheme == 'test_corr')
                  & (sel.embedding == emb)
                  & (sel.pool == ('train_condition_only' if r['row'] == 'train_condition' else 'genepert_all_candidates'))].iloc[0]
    ref = corr_lbl[(corr_lbl.embedding == emb) & (corr_lbl.family == fam_par.selected_family)
                   & (corr_lbl.params.astype(str) == str(fam_par.selected_params))].iloc[0]
    c = cells[(cells.row == row) & (cells.variant == 'sum') & (cells.labels == 'correct')
              & (cells.scheme == 'test_corr')].iloc[0]
    for got, exp, lab in [(c.rmse_x100, ref.rmse_x100, 'rmse_x100'), (c['corr'], ref['corr'], 'corr'),
                          (c.n, ref.n, 'n')]:
        good = np.isclose(got, exp, rtol=1e-9, atol=1e-9)
        ok &= bool(good)
        print(f"  {row:22s} {lab:10s} phase6={got:.10g} phase2={exp:.10g} {'OK' if good else 'MISMATCH'}")

print('ALL VERIFICATIONS PASSED' if ok else 'VERIFICATION FAILED')
sys.exit(0 if ok else 1)
