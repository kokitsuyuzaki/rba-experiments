"""Fill the Phase 2/3 result sections of docs/audits/05_scFoundation.md from results/05_scFoundation/*.tsv
(written by notebooks/05_scFoundation.ipynb) and update status.json. Idempotent: rewrites the marked sections."""
import json, datetime
import numpy as np, pandas as pd

REPO = '/home/ubuntu/rba-experiments'
RES = f'{REPO}/results/05_scFoundation'
RT = pd.read_csv(f'{RES}/repro.tsv', sep='\t')   # save_outputs() rewrites it without the diff columns
RT['abs_diff'] = RT.reproduced - RT.reported
RT['rel_diff'] = np.where(RT.reported.abs() > 1e-12, RT.abs_diff / RT.reported.abs(), np.nan)
for _t in (0.05, 0.10, 0.20):
    RT[f'within_{int(_t*100)}pct'] = RT.rel_diff.abs() <= _t
RT.to_csv(f'{RES}/repro.tsv', sep='\t', index=False)
SUB = pd.read_csv(f'{RES}/subgroup_metrics.tsv', sep='\t')
CI = pd.read_csv(f'{RES}/paired_differences.tsv', sep='\t')
CL = pd.read_csv(f'{RES}/claims.tsv', sep='\t')
GIT = pd.read_csv(f'{RES}/gi_magnitude.tsv', sep='\t')
M = {'scFoundation': 'scFoundation', 'GEARS (baseline)': 'GEARS (baseline)'}
f3 = lambda v: '—' if pd.isna(v) else f'{v:.4f}'


def repro_section():
    L = ['| 図 | 尺度 | サブグループ | 手法 | 報告値 | 再現値 | 差 | 相対差 | 5%内 | 10%内 | 20%内 |',
         '|---|---|---|---|---|---|---|---|---|---|---|']
    for _, r in RT.iterrows():
        L.append(f"| {r.figure_table} | {r.metric} | {r.subgroup} | {r.method} | {r.reported:.4f} | {r.reproduced:.4f} | "
                 f"{r.abs_diff:+.4f} | {'' if pd.isna(r.rel_diff) else f'{r.rel_diff:+.1%}'} | "
                 f"{'○' if r.within_5pct else '×'} | {'○' if r.within_10pct else '×'} | {'○' if r.within_20pct else '×'} |")
    # ranking agreement
    rank = []
    for (fig, metric, sg), g in RT.groupby(['figure_table', 'metric', 'subgroup']):
        if len(g) != 2:
            continue
        hi = metric not in ('mse_de', 'mse_all_genes')
        rep_w = g.sort_values('reported', ascending=not hi).method.iloc[0]
        rba_w = g.sort_values('reproduced', ascending=not hi).method.iloc[0]
        rank.append((fig, metric, sg, rep_w, rba_w, rep_w == rba_w))
    ok = sum(r[5] for r in rank)
    L += ['', f'**順位の一致**: {len(rank)} 比較のうち {ok} 件で報告値と再現値の優劣が一致。'
              + ('' if ok == len(rank) else ' 不一致: ' + ', '.join(f'{r[0]} {r[1]} {r[2]}（報告 {r[3]} / 再現 {r[4]}）' for r in rank if not r[5]))]
    w20 = RT.within_20pct.mean()
    L += ['', f'相対差 |Δ|≤20% は {RT.within_20pct.sum()}/{len(RT)} 件（{w20:.0%}）、≤10% は {RT.within_10pct.sum()}/{len(RT)}、≤5% は {RT.within_5pct.sum()}/{len(RT)}。',
          '全行: `results/05_scFoundation/repro.tsv`。']
    return '\n'.join(L)


def subset_table():
    L = ['| 情報範囲 | 尺度 | 部分集合 | n | Additive-Single | Additive-Regression | scFoundation | GEARS baseline |',
         '|---|---|---|---|---|---|---|---|']
    for scope in ['train', 'train+val']:
        for metric, arrow in [('mse_de', '↓'), ('frac_in_range_45_55', '↑')]:
            for add in ['Additive-Single', 'Additive-Regression']:
                r = SUB[(SUB.info_scope == scope) & (SUB.metric == metric) & (SUB.subgroup == 'combo_seen2') & (SUB.subset == f'{add} applicable')]
                if not len(r):
                    continue
                r = r.iloc[0]
                a_s = r['Additive-Single'] if add == 'Additive-Single' else np.nan
                a_r = r['Additive-Regression'] if add == 'Additive-Regression' else np.nan
                L.append(f"| {scope} | {metric} {arrow} | {add} 適用可 | {int(r.n_subset)}/{int(r.n_total)} | {f3(a_s)} | {f3(a_r)} | "
                         f"{f3(r.get('scFoundation'))} | {f3(r.get('GEARS (baseline)'))} |")
        r = SUB[(SUB.info_scope == scope) & (SUB.metric == 'mse_de') & (SUB.subgroup == 'combo_seen2') & (SUB.subset == 'all test conditions')]
        if len(r) and scope == 'train':
            r = r.iloc[0]
            L.append(f"| — | mse_de ↓ | combo_seen2 全条件（原著手法のみ） | {int(r.n_subset)} | — | — | {f3(r.get('scFoundation'))} | {f3(r.get('GEARS (baseline)'))} |")
    return '\n'.join(L)


def ci_table():
    c = CI[(CI.subgroup == 'combo_seen2') & (CI.original_method == 'scFoundation')]
    L = ['| 情報範囲 | 尺度 | 加法モデル | n | Δ=M(A)−M(D)（大きいほど原著有利） | 95% CI（条件 bootstrap） | 95% CI（遺伝子クラスタ） |',
         '|---|---|---|---|---|---|---|']
    for _, r in c.iterrows():
        L.append(f"| {r.info_scope} | {r.metric} | {r.additive} | {int(r.n)} | {r.delta_orig_minus_add_higher_better:+.4f} | "
                 f"[{r.ci_low:+.4f}, {r.ci_high:+.4f}] | [{r.gene_cluster_ci_low:+.4f}, {r.gene_cluster_ci_high:+.4f}] |")
    return '\n'.join(L)


def claims_table():
    L = ['| Claim | 尺度 | サブグループ | 情報範囲 | 加法モデル | n | 判定 | 点推定での順位逆転 |', '|---|---|---|---|---|---|---|---|']
    for _, r in CL.iterrows():
        if r.get('n_applicable', 0) == 0 and r.claim_id in ('C1', 'C2'):
            continue
        rev = r.get('rank_reversal_point_estimate')
        L.append(f"| {r.claim_id} | {r.metric} | {r.subgroup} | {r.info_scope} | {r.additive_model} | {int(r.n_applicable)} | {r.verdict} | "
                 f"{'あり' if rev is True or str(rev) == 'True' else ('なし' if str(rev) in ('False',) else '—')} |")
    L.append('| C1/C2 | 同 | combo_seen1 / combo_seen0 / unseen_single | train・train+val | 両方 | 0 | 判定不能（加法比較不能） | — |')
    return '\n'.join(L)


def main():
    p = f'{REPO}/docs/audits/05_scFoundation.md'
    s = open(p).read()

    # 5.2
    a = s.index('### 5.2 再現値'); b = s.index('### 5.3 計算量')
    s = s[:a] + '### 5.2 再現値（公式実装による再現。GEARS baseline 2026-12-12 rc=0 / scFoundation 2026-12-17 rc=0、いずれも seed 1 の 1 run）\n' + repro_section() + '\n\n' + s[b:]

    # 6.2 result table
    a = s.index('### 6.2 結果（原著尺度、combo_seen2 の適用可能条件）'); b = s.index('### 6.3 GI magnitude')
    body = ('### 6.2 結果（原著尺度、combo_seen2 の適用可能条件。全手法を同一条件集合で再集計）\n' + subset_table() + '\n\n'
            + '（frac_in_range_45_55 は top-20 DE がすべて 0 の条件（FOXA3+FOXL2）で原著コードが値を返さないため、その条件を除いた平均。）\n\n'
            + '**報告値参照比較（§6.4、副次）**: `results/05_scFoundation/reported_reference_comparison.tsv`。報告値は図からの読み取りであり、'
            + '主判定は上表（再現値どうしの同一部分集合比較）で行う。\n\n'
            + '- combo_seen1 / combo_seen0 / unseen_single: 適用可能 0 件 → 「判定不能（加法比較不能）」。\n'
            + '- 図: `results/05_scFoundation/figures/fig5b_with_additive.png`, `fig5c_with_additive.png`（左: 報告値、右: combo_seen2 の適用可能部分集合で全手法を再集計）。原著 PNG: `figures/original_plot_ipynb/`。\n\n')
    s = s[:a] + body + s[b:]

    # 6.4 uncertainty
    a = s.index('### 6.4 不確かさ'); b = s.index('## 7. 暫定 Claim Audit')
    s = s[:a] + ('### 6.4 不確かさ（§7）\n'
                 'split 1・学習 1 run（原著と同じ）。test 条件単位の対応付き bootstrap（10,000 回）を主、遺伝子クラスター bootstrap を感度解析とする（事前指定、Notebook §11.1）。'
                 '学習乱数の変動は推定できない。combo_seen2 の適用可能条件は train で 9、train+val で 14 と少なく、CI は広い。\n\n'
                 + ci_table() + '\n\n全行（他サブグループ・GEARS baseline との差を含む）: `results/05_scFoundation/paired_differences.tsv`。\n\n') + s[b:]

    # 7 claims
    a = s.index('## 7. 暫定 Claim Audit'); b = s.index('## 8. 問題と対応')
    s = s[:a] + ('## 7. 暫定 Claim Audit（experiment_plan v0.3 §8.3 を機械的に適用）\n'
                 'A = scFoundation（再現値）、B* = GEARS baseline（再現値）、D = 各加法モデル。比較は D の適用可能条件集合上で、全手法を同一条件で再集計した値による。\n\n'
                 + claims_table() + '\n\n'
                 '- C3（Fig. 5e, mag PCC）: Additive-Single は mag ≡ √2 で PCC 定義不能。Additive-Regression は部分集合でのみ計算可能（`gi_magnitude.tsv`、副解析）。\n'
                 '- C4（Fig. 5f）: 適用可能条件が 20 未満で top/bottom-20 の定義が成立しない。\n'
                 '- C5（Supp. Fig. 6c, CPA）: **今回は再現しない**（2026-12-17 統括判断。GPU 時間の優先順位による）。判定は「判定不能（再現不能: 未実行）」として分母に残す。\n'
                 '- 判定は Phase 3 時点の暫定（Phase 4 の副解析・レビュー後に確定）。同等性は主張しない。\n\n') + s[b:]

    s = s.replace('| GEARS baseline 本学習 | **実行中**（統括承認済み。tmux `05_gears_base`、2026-12-12T04:55Z 開始、約 2 GPU h） |',
                  '| GEARS baseline 本学習 | **完了**（2026-12-12T06:55Z rc=0、2.0 GPU h） |')
    s = s.replace('| scFoundation 本学習 | **投入済み・実行待ち/実行中**（2026-12-12 ユーザー判断で原著設定のまま実施。`gpu_run_heavy.sh` 経由、tmux `05_scf_main`、約 94 GPU h） |',
                  '| scFoundation 本学習 | **完了**（原著設定のまま。2026-12-17T03:03Z rc=0、91.8 GPU h。実測見積もり 90.3 h とほぼ一致） |')
    s = s.replace('| 原著手法との同一条件比較・Claim 判定 | **未実行**（原著手法の学習完了待ち。判定は「判定保留」） |',
                  '| 原著手法との同一条件比較・Claim 判定 | **実行済み**（§6.2・§7） |')
    s = s.replace('| CPA（Supp. Fig. 6c） | **未実行**（範囲外。§8） |',
                  '| CPA（Supp. Fig. 6c） | **未実行**（2026-12-17 統括判断で実施しない。§7・§8） |')
    s = s.replace('(3) CPA（Supp. Fig. 6c）の再現を行うか。', '(3) CPA（Supp. Fig. 6c）の再現: 2026-12-17 に「実施しない」と統括が判断（GPU 時間の優先順位）。')
    s = s.replace('- CPA（Supp. Fig. 6c）は未実行（GEARS_misc CPA_reproduce を要する。必要なら別途指示を）。',
                  '- CPA（Supp. Fig. 6c）は未実行（2026-12-17 統括判断で今回は実施しない）。Claim C5 は「判定不能（再現不能: 未実行）」として分母に残す。')
    s = s.replace('1. GPU ジョブ完了後、本 Notebook を上から再実行（`build_notebook.py` → nbconvert）し、§5.2・§6.2 の同一部分集合比較、§6.4 の CI、§7 の判定を埋める。',
                  '1. （完了）GPU ジョブ完了後の Notebook 再実行、§5.2・§6.2・§6.4・§7 の記入。')
    s = s.replace('2. 07 AIDO.Cell へ GEARS baseline の予測を提供',
                  '2. （提供可能）07 AIDO.Cell へ GEARS baseline の予測を提供')
    open(p, 'w').write(s)

    # status.json
    sp = f'{RES}/status.json'; st = json.load(open(sp))
    st['state'] = 'Baseline Audit完了'
    st['reproduction'] = ('公式実装による再現（§6.2 区分）。GEARS baseline 2026-12-12 rc=0 (2.0 GPU h)、scFoundation 2026-12-17 rc=0 (91.8 GPU h)。'
                          f'相対差 |Δ|≤20%: {RT.within_20pct.sum()}/{len(RT)}、≤10%: {RT.within_10pct.sum()}/{len(RT)}。'
                          '全体 mse_de 再現 scFoundation 0.1930 / GEARS 0.2322（報告 0.1827 / 0.2335）')
    st['running_jobs'] = []
    st['blocker'] = ''
    st['updated'] = datetime.datetime.now().isoformat(timespec='seconds')
    json.dump(st, open(sp, 'w'), ensure_ascii=False, indent=1)
    print('report + status updated')


if __name__ == '__main__':
    main()
