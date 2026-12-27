"""RBA Phase 6 C2 (14 GenePert): claim-audit verdicts per arm (plan v0.3/v0.4 §8.3) and the E3-strict re-check.

Verdict rule (identical to Phase 3, results/14_GenePert/claims.tsv):
  sig = original_better       -> 優位性維持 if the additive model is ALSO worse than B* (best reproduced
                                 comparison method = GenePert GPT-3.5 of the same arm), else 優位性縮小
  sig = additive_better       -> 逆転
  sig = no_clear_difference   -> 明確な差なし   ("同等" is never written: no TOST margin was specified in advance)
Overall per additive model: the single label if both metrics agree, else 評価尺度によって異なる.
E3 strict: overall == 逆転 AND the applicable subset covers >= 95% of the claim's evaluation unit
  (Table 3 doubles, n_total), the rule Phase 5 applied (129/131 covers, 91/131 does not).

Usage: python -I phase6_c2_verdicts.py <ds_label> <out_dir>
"""
import sys
import pandas as pd

ds, out = sys.argv[1:3]
summ = pd.read_csv(f"{out}/additive_comparison_{ds}.tsv", sep='\t')
diff = pd.read_csv(f"{out}/paired_differences_{ds}.tsv", sep='\t')
n_total = int(summ[summ.subset == 'all_doubles'].n.iloc[0])

arms = [a for a in diff.A.unique() if a.startswith('GenePert (GPT-4)')]
rows = []
for A in arms:
    tail = A.split('[')[1]
    Bstar = f"GenePert (GPT-3.5) [{tail}"
    for D in ['Additive-Single', 'Additive-Regression']:
        sn = 'single_applicable' if D == 'Additive-Single' else 'regression_estimable'
        s = summ[summ.subset == sn]
        n_app = int(s.n.iloc[0])
        per_metric = {}
        for met, col in [('rmse', 'rmse_x100'), ('corr', 'corr')]:
            r = diff[(diff.A == A) & (diff.D == D) & (diff.metric == met)].iloc[0]
            mA = float(s[s.method == A][col].iloc[0])
            mD = float(s[s.method == D][col].iloc[0])
            mB = float(s[s.method == Bstar][col].iloc[0])
            better = (lambda x, y: x < y) if met == 'rmse' else (lambda x, y: x > y)
            if r.sig_cond_bootstrap == 'original_better':
                v = '優位性維持' if better(mB, mD) else '優位性縮小'
            elif r.sig_cond_bootstrap == 'additive_better':
                v = '逆転'
            else:
                v = '明確な差なし'
            per_metric[met] = v
            rows.append({'dataset': ds, 'arm': A, 'additive_model': D, 'metric': met,
                         'n_applicable': n_app, 'n_total': n_total,
                         'M_A': mA, 'M_D': mD, 'M_Bstar_GPT3.5': mB,
                         'delta_A_minus_D_oriented': r.delta_A_minus_D_oriented,
                         'ci_cond_lo': r.ci_cond_lo, 'ci_cond_hi': r.ci_cond_hi,
                         'sig_cond_bootstrap': r.sig_cond_bootstrap,
                         'sig_genecluster_bootstrap': r.sig_genecluster_bootstrap,
                         'verdict_metric': v, 'verdict_overall': None, 'E3_strict': None})
        overall = per_metric['rmse'] if per_metric['rmse'] == per_metric['corr'] else '評価尺度によって異なる'
        cov = n_app / n_total
        e3 = 'yes' if (overall == '逆転' and cov >= 0.95) else 'no'
        if ds == 'wessels':
            # Phase 2 could not reproduce the Wessels row (author-processed data unavailable; the scPerturb
            # THP-1 reconstruction is of unconfirmed identity), so no claim verdict is defined for it.
            overall_out, e3 = '判定不能（再現不能）', '判定不能（再現不能）'
        else:
            overall_out = overall
        for rr in rows[-2:]:
            rr['verdict_overall'] = overall_out
            rr['verdict_overall_mechanical'] = overall
            rr['E3_strict'] = e3
            rr['coverage_of_claim_unit'] = cov
pd.DataFrame(rows).to_csv(f"{out}/e3_recheck_{ds}.tsv", sep='\t', index=False)
print(pd.DataFrame(rows)[['arm', 'additive_model', 'metric', 'n_applicable', 'M_A', 'M_D',
                          'sig_cond_bootstrap', 'verdict_metric', 'verdict_overall',
                          'E3_strict']].to_string(index=False))
