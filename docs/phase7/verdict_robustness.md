# Phase 7 — 主要判定のクラスター化区間による再推定（査読指摘 M-4 / M-5(b) 対応）

- 作成: 2026-12-27 / 担当: Claude Code サブエージェント
- 対象の指摘: `docs/phase7/referee_review.md` §1 **M-4**（117 行付近）、**M-5(b)**（160 行付近）、
  §6 B カテゴリ表（579–580 行）
- 生成物:
  - `results/phase7/verdict_robustness.tsv`（1 行 = 1 論文 × 1 加法モデル。34 行）
  - `results/phase7/verdict_robustness_estimators.tsv`（1 行 = 1 claim 行 = 論文 × 尺度 × 加法モデル。45 行）
  - `scripts/phase7/verdict_robustness.py`（引数なしで上記 2 ファイルを再生成する）
- 本作業で `manuscript/` 以下および `results/phase5` 以下は一切変更していない（読み取りのみ）。
  新規学習・GPU 推論・データ削除は行っていない（CPU のみ、所要 2 分 28 秒）。

---

## 0. 要旨

- クラスター区間を計算できたのは **17 本中 12 本**（01, 02, 03, 04, 05, 07, 08, 12, 13, 14, 15, 16）。
  残り 5 本（06, 09, 10, 11, 17）は計算不能で、うち 4 本は提案手法の予測値が存在せず、
  17 SAMS-VAE は主要尺度が条件単位に分解できない（§5）。
- 遺伝子クラスターブートストラップ (b) の区間は元の区間より**中央値 1.76 倍**広い（範囲 0.82–3.27 倍）。
  Results 5 の ε スキルで報告された「最大 2.2 倍」と同じ桁である。
- **主要比較の有意性の向きが変わった論文は 4 本**: 03 AttentionPert（(a) のみ、加法モデルに有利な向き）、
  **05 scFoundation**（(b) で 逆転 → 明確な差なし、両加法モデル）、
  **13 biolord**（(a)(b) で 逆転 → 明確な差なし、Additive-Regression）、
  **14 GenePert**（(b) で 0 をまたぐ、両加法モデル。原稿で既に開示済み）。
  加えて 01 CPA の 2 つ目の主要尺度 R2_mean_DE が (a)(b) の両方で有意でなくなる。
- すなわち **M-4 の指摘は GenePert に限られない**。05 scFoundation は既計算の遺伝子クラスター区間が
  すでに 0 をまたいでいるのに、原稿でその含意が述べられていない。13 biolord は未計算だった。
- 変化の向きは 1 件（03 の (a)）を除きすべて「加法モデルの優位を弱める」側である。
- 本作業は事前登録計画の外側の**事後的な感度解析**であり、判定基準の変更ではない（§4.6）。

---

## 1. 実施した作業

1. **タスク 1**: 全 17 本の主要比較について、判定に使った条件数・反復数・不確かさの推定量・既計算の
   クラスター区間の有無・保存済みデータからの再集計可能性を一覧化した。
2. **タスク 2**: 再集計可能な 12 本について、主要比較の差 Δ を
   (a) 組合せ（摂動条件）を単位とする対応付きブートストラップ、
   (b) 遺伝子を共有する条件をクラスターとする遺伝子クラスターブートストラップ
   で再推定し、元の区間・判定と並べた。再集計できない 5 本は行を残し、理由を記録した。
3. 実装の妥当性を 2 通りで検証した（§3.4）。

出力表の行の粒度は、**論文単位の表を「論文 × 加法モデル」**とした。CLAUDE.md §2 の
「Additive-Single と Additive-Regression は独立した比較手法として個別に報告する」に従ったためである。

---

## 2. どの行を「主要比較」としたか（判断根拠）

事前指定ファイルがある論文はそれに従い、ない論文は `docs/audits/<NN>_*.md` の「主解析」「主要比較」の
記述と `claims.tsv` の `analysis` / `primary` 列に従った。各行の根拠は
`verdict_robustness_estimators.tsv` の `source` 列に記録してある。

| 論文 | 主要比較 | 根拠 |
|---|---|---|
| 01 CPA | Fig.5D、R2_mean と R2_mean_DE、OOD 131 組合せ、split 中央値 | `results/01_CPA/primary_comparison_preregistered.json`（2026-12-10 事前記入）、`claims.tsv` の `analysis=primary` 4 行 |
| 02 GEARS | Fig.2f、top-20 DE 非ドロップアウト MSE、combo_seen2、train | `results/02_GEARS/primary_comparisons.json` の P1（2026-12-10T13:02Z 事前記入） |
| 03 AttentionPert | Table 1、mse_de（副: pearson_delta_all）、combo_seen2、train | `docs/audits/03_AttentionPert.md` §6「主解析: train」、`claims.tsv` C1/C3 |
| 04 scGPT | Supp Table 6、pearson_delta（C1）／pearson_de_delta（C2）、combo_seen2 ∩ 適用可能、train | `claims.tsv`（C1 が先頭行）、`docs/audits/04_scGPT.md` 100 行「主解析」 |
| 05 scFoundation | Fig.5b、mse_de、combo_seen2、train | `claims.tsv` C1（先頭行）、`docs/audits/05_scFoundation.md` §7 |
| 06 GeneCompass | Fig.5b、top-20 DE MSE | `claims.tsv`（全行 判定不能（再現不能）） |
| 07 AIDO.Cell | Table 4 の「0/2 Unseen」列、MSE(top-20 DE)、train | `docs/audits/07_AIDO.Cell.md` 165 行「主要比較（Notebook §2 に判定前に指定済み）」 |
| 08 Scouter | Fig.2e,f、NormMSE（副: 1-PCC）、seen2、scouter_split、train | `claims.tsv` の `analysis=main`、`docs/audits/08_Scouter.md` 66 行「主解析はコード側」 |
| 09 scLong | SI Table 1、MSE、Seen 2/2 | `claims.tsv`（全行 判定不能） |
| 10 PertAdapt | Table 1、MSE(top-20 DE) | `docs/audits/10_PertAdapt.md` 125 行（`claims.tsv` 自体が無い） |
| 11 TxPert | Fig.3B/11、Pearson Δ、combo_seen2 | `claims.tsv`（全行 判定不能（再現不能）） |
| 12 scLAMBDA | Fig.5b-f、pcc_hvg（副: w2_hvg 他）、combo_seen2 ∩ 適用可能、train | `docs/audits/12_scLAMBDA.md` §6.2・118 行「主解析は train」 |
| 13 biolord | ED Fig.2b、正規化 MSE(top-20 DE)、combo_seen2、train | `claims.tsv` C1、`docs/audits/13_biolord.md` §7 |
| 14 GenePert | Table 3 doubles、RMSE（副: corr）、Norman | `claims.tsv` C1/C2、`docs/audits/14_GenePert.md` |
| 15 scGenePT | Pearson ΔTop20、seen 2/2 ∩ 適用可能、train | `claims.tsv` の `primary=True` 列（12 行。本表は `source=published` × `scGenePT_GO-all` を代表行に取った） |
| 16 SC-MAMBA2 | Fig.4a、pearson_delta（副: pearson_delta_de）、Seen2、train | `claims.tsv` C1、`docs/audits/16_SC-MAMBA2.md` 175 行 |
| 17 SAMS-VAE | ATE-Pearson（test、5,000 HVG 平坦化）、f ∈ {0,0.25,0.5,0.75} | `docs/audits/17_SAMS-VAE.md` 155 行「主要比較（Notebook §2 で判定前に事前指定）」 |

尺度の優劣方向は `results/phase4/metric_audit/primary_metric_mapping.tsv` と各 `claims.tsv` から取り、
`sign` 列に記録した（+1 = 大きいほど良い、−1 = 小さいほど良い）。

---

## 3. 方法

### 3.1 符号の規約

本研究の既存の表（例 `results/14_GenePert/norman/paired_differences.tsv` の
`delta_A_minus_D_oriented`）と同じ向きに揃えた。尺度の優劣方向を s ∈ {+1, −1}（+1 = 大きいほど良い）
として

$$\hat{\Delta} \;=\; s\cdot T(\mathcal{C}),\qquad
\hat{\Delta}<0 \iff \text{加法モデルのほうが良い}$$

ここで 𝒞 は主要比較の適用可能な条件集合、T は**各論文の主要比較の集計関数そのもの**である。
T を論文ごとに取り替えたのは、集計の仕方（中央値か平均か、split 単位か条件単位か、平均の比か）を
変えずにクラスター化の効果だけを見るためである。実装は 4 種類:

| `agg` | T の定義 | 採用論文 |
|---|---|---|
| `mean_cond` | $\overline{a}-\overline{d}$（条件平均の差） | 04, 05, 07, 15, 16 |
| `splitmean` | $\frac{1}{S}\sum_s\left(\overline{a}_s-\overline{d}_s\right)$ | 02, 03, 12 |
| `splitmedian` | $\frac{1}{S}\sum_s\left(\mathrm{med}_s(a)-\mathrm{med}_s(d)\right)$ | 01, 08 |
| `splitratio` | $\frac{1}{S}\sum_s\dfrac{\overline{a}_s-\overline{d}_s}{\overline{n}_s}$（$n$ = No-Perturb の条件別 MSE） | 13 |

### 3.2 (a) 条件（組合せ）ブートストラップ

条件 $c_1,\dots,c_K$ を復元抽出して多重度ベクトル $\mathbf{m}$ を作り、選ばれた条件の**全行**（複数 split・
複数 seed に現れる行を含む）で T を再計算する。B = 10,000、パーセンタイル法 95%、seed = 20261227。

$$\mathbf{m}^{(b)}\sim \mathrm{Multinomial}(K,\,\tfrac{1}{K}\mathbf{1}),\qquad
\hat{\Delta}^{(b)} = s\cdot T(\mathbf{m}^{(b)})$$

### 3.3 (b) 遺伝子クラスターブートストラップ

摂動遺伝子 $g_1,\dots,g_G$ を復元抽出し、条件 $c$ の多重度を構成遺伝子の抽出回数の積

$$w_c=\prod_{g\in c} \mathrm{cnt}(g)$$

とする（構成遺伝子が 1 つでも抽出されなければ $w_c=0$）。`docs/experiment_plan.md` §7.2(3) /
Supplementary Methods S4.2(3) に事前登録された定義そのものである。既存実装
（`scripts/papers/04_scGPT/rba04.py::gene_cluster_bootstrap`、
`scripts/papers/07_AIDO.Cell/baseline_audit.py::gene_cluster_bootstrap`、
`scripts/papers/15_scGenePT/rba15.py::gene_cluster_bootstrap`）は重み付き平均として実装されているが、
本スクリプトは**多重度展開**（条件を $w_c$ 回並べた標本に T を適用）で実装した。平均集計の場合は
重み付き平均と数学的に同一で、中央値集計（01, 08）と平均の比（13）にも拡張できるためである。
B = 10,000、$w$ の総和が 0 になった反復は捨てる（残った反復数を `b_nboot` 列に記録）。

### 3.4 実装の検証

1. **点推定の一致**: 再計算した 36 行すべてで、保存済みの Δ と一致した
   （最大絶対差 6.0×10⁻⁹、浮動小数点の丸め相当。最大は 03 Additive-Regression mse_de の
   −0.080166226639229 対 −0.080166220664978）。T の定義を論文ごとに正しく取れていることの確認になる。
2. **既計算のクラスター区間の再現**: 既存実装と同じ seed = 0・B = 10,000 で (b) を回すと、
   04 scGPT・07 AIDO.Cell・15 scGenePT の `gene_cluster_ci` と**小数第 4 位まで完全一致**
   （例 04 C1 Additive-Single: 本実装 [−0.2365, −0.1298] 対 保存 [−0.236, −0.130]）。
   05 scFoundation は第 3–4 位で一致（[−0.1050, 0.0390] 対 [−0.1052, 0.0390]）、
   16 SC-MAMBA2 は第 2–3 位で一致（乱数の消費順が異なるため）。

---

## 4. 結果

### 4.1 タスク 1 — 不確かさの推定量インベントリ（M-5(b) への回答）

全列は `results/phase7/verdict_robustness_estimators.tsv`。要約:

| 論文 | 主要比較の条件数（適用 / 全体） | 一意な組合せ数 | 行数 | split 数 | 学習 seed | 元の推定量 | クラスター区間の既計算 | 再集計 |
|---|---|---|---|---|---|---|---|---|
| 01 CPA | 131 / 131 | 131 | 131 | 13 | 1 | 13 split の中央値差の t 区間 | なし | **実施** |
| 02 GEARS | 15,15,9,12,13 / 19,16,19,18,18 | 54 | 64 | 5 | 1 | 5 split の平均差の t 区間 | なし | **実施** |
| 03 AttentionPert | 72 / 96 | 61 | 72 | 5 | 5 | split 間 t 区間（seed 平均後） | なし | **実施** |
| 04 scGPT | 14 / 116 test（19 combo_seen2） | 14 | 14 | 1 | 3 | 条件単位の対応付き bootstrap 10k | **あり**（`claims.tsv` `gene_cluster_ci`） | 実施（検証） |
| 05 scFoundation | 9 / 14 | 9 | 9 | 1 | 1 | 条件単位の対応付き bootstrap 10k | **あり**（`paired_differences.tsv`） | 実施（検証） |
| 06 GeneCompass | — | — | — | — | — | — | GEARS 対加法のみ（`paired_bootstrap_gears_vs_additive.tsv`） | 不可 |
| 07 AIDO.Cell | 9 / 14 | 9 | 9 | 1 | 1 | 条件単位の対応付き bootstrap 10k | **あり**（`claims.tsv`） | 実施（検証） |
| 08 Scouter | 71 / 71 | 56 | 71 | 5 | 1 | split 中央値差の t 区間 | なし | **実施** |
| 09 scLong | 14 / 18（加法側のみ） | — | — | — | — | 「予定」のまま未実施 | なし | 不可 |
| 10 PertAdapt | 9 / 14（加法側のみ） | — | — | 5 | — | 未実施 | なし | 不可 |
| 11 TxPert | 64 / 90（加法側のみ） | — | — | 5 | — | 不可（予測値なし） | なし | 不可 |
| 12 scLAMBDA | 157 / 193（平均 15.7/split） | 91 | 157 | 10 | 1 | 10 split の平均差の t 区間 | なし | **実施** |
| 13 biolord | 64 / 90 | 54 | 64 | 5 | 3 | split 間 t 区間 | なし | **実施** |
| 14 GenePert | 91（Single）/ 129（Regression）of 131 | — | — | 5 fold | — | 条件単位の対応付き bootstrap 10k | **あり**（`paired_differences.tsv`、phase6 の再確認表も） | 既計算値を転記 |
| 15 scGenePT | 14 / 18 | 14 | 14 | 1 | 1（公開 ckpt） | 条件単位の対応付き bootstrap 10k | **あり**（`claims.tsv`） | 実施（検証） |
| 16 SC-MAMBA2 | 14 / 18 | 14 | 14 | 1 | 3 | 条件単位の対応付き bootstrap 10k | **あり**（`paired_comparison_3seeds.tsv` の `gc_ci_*`） | 実施（検証） |
| 17 SAMS-VAE | 33 / 33 | — | — | 5 | 5 | 5 split の対応のある差の t 区間（df=4） | なし | 不可 |

**M-5(b) への直接の回答**: 本研究の主要判定が立っている条件数は **9〜131**（適用可能な条件、
または条件×split の対）である。下端は 05 scFoundation と 07 AIDO.Cell の 9 条件、
上端は 01 CPA の 131 組合せ。一意な摂動組合せの数で見ると 9〜131（中央値 54）。

**クラスター区間が既に計算済みだった論文は、査読報告が挙げた 4 本（04, 07, 14, 15）ではなく 7 本**
だった。全 `claims.tsv` と `results/` 配下の TSV/JSON を `gene_cluster|genecluster` で grep した結果、
05 scFoundation（`paired_differences.tsv`）、06 GeneCompass（`paired_bootstrap_gears_vs_additive.tsv`、
ただし GEARS 対加法）、16 SC-MAMBA2（`paired_comparison_3seeds.tsv`）にも既計算値がある。
**このうち 05 scFoundation の遺伝子クラスター区間は 0 をまたいでいる**（train・mse_de・両加法モデル）。
値自体は `docs/audits/05_scFoundation.md` §6.4 の表に記録されているが、**判定への含意はそこにも
原稿にも書かれていない**（原稿が gene-cluster bootstrap に言及するのは GenePert の 470・476–477 行と
Methods 914 行のみ。`grep -n "gene-cluster" manuscript/*.md` で確認）。

### 4.2 タスク 2 — 元の区間 / (a) / (b) の比較（主要比較 = 代表尺度 1 本）

Δ は「負 = 加法モデルが良い」。網羅表は `results/phase7/verdict_robustness.tsv`。

**「元 / (a) 下 / (b) 下」の 3 列は、代表尺度 1 本における有意性の向き**（区間が 0 を除外するか、
どちら側か）であって、論文単位の判定ラベルではない。論文単位の判定（`original_verdict` 列）は
他の尺度や B* との比較も含むので、03・12・14・16 では両者が一致しない。
例: 12 scLAMBDA は pcc_hvg で「加法モデルが有意に良い」だが、w2_hvg では scLAMBDA が有意に良いため
論文単位の判定は「評価尺度によって異なる」である（§4.1 の `verdict_robustness_estimators.tsv` に
尺度ごとの行がある）。

| 論文 | 加法モデル | 尺度 | Δ | 元の区間 | (a) 条件 bootstrap | (b) 遺伝子クラスター | 元の有意性 | (a) 下 | (b) 下 | 向きが変わるか |
|---|---|---|---|---|---|---|---|---|---|---|
| 01 CPA | Single | R2_mean | −0.00576 | [−0.00740, −0.00412] | [−0.00799, −0.00395] | [−0.00969, −0.00239] | 逆転 | 逆転 | 逆転 | no |
| 01 CPA | Regression | R2_mean | −0.00780 | [−0.00948, −0.00612] | [−0.00988, −0.00635] | [−0.01223, −0.00574] | 逆転 | 逆転 | 逆転 | no |
| 02 GEARS | Single | mse_top20_de | −0.0920 | [−0.1236, −0.0604] | [−0.1252, −0.0626] | [−0.1552, −0.0485] | 逆転 | 逆転 | 逆転 | no |
| 02 GEARS | Regression | mse_top20_de | −0.1042 | [−0.1301, −0.0784] | [−0.1328, −0.0805] | [−0.1607, −0.0696] | 逆転 | 逆転 | 逆転 | no |
| 03 AttentionPert | Single | mse_de | −0.0536 | [−0.1128, +0.0057] | [−0.0928, −0.0133] | [−0.1270, +0.0298] | 明確な差なし | **逆転** | 明確な差なし | **yes: (a)** |
| 03 AttentionPert | Regression | mse_de | −0.0802 | [−0.1234, −0.0369] | [−0.1100, −0.0552] | [−0.1395, −0.0371] | 逆転 | 逆転 | 逆転 | no |
| 04 scGPT | Single | pearson_delta | −0.1853 | [−0.2186, −0.1528] | [−0.2178, −0.1542] | [−0.2362, −0.1281] | 逆転 | 逆転 | 逆転 | no |
| 04 scGPT | Regression | pearson_delta | −0.1791 | [−0.2098, −0.1470] | [−0.2094, −0.1476] | [−0.2276, −0.1200] | 逆転 | 逆転 | 逆転 | no |
| 05 scFoundation | Single | mse_de | −0.0463 | [−0.0802, −0.0082] | [−0.0802, −0.0073] | **[−0.1049, +0.0395]** | 逆転 | 逆転 | **明確な差なし** | **yes: (b)** |
| 05 scFoundation | Regression | mse_de | −0.0600 | [−0.0898, −0.0271] | [−0.0897, −0.0264] | **[−0.1040, +0.0101]** | 逆転 | 逆転 | **明確な差なし** | **yes: (b)** |
| 06 GeneCompass | 両方 | （主要尺度） | — | — | 計算不能 | 計算不能 | 判定不能（再現不能） | — | — | not_computable |
| 07 AIDO.Cell | Single | mse_de | −0.0458 | [−0.0632, −0.0270] | [−0.0634, −0.0275] | [−0.0727, −0.0115] | 逆転 | 逆転 | 逆転 | no |
| 07 AIDO.Cell | Regression | mse_de | −0.0596 | [−0.0801, −0.0376] | [−0.0802, −0.0374] | [−0.0941, −0.0181] | 逆転 | 逆転 | 逆転 | no |
| 08 Scouter | Single | NormMSE | +0.0151 | [−0.0289, +0.0590] | [−0.0033, +0.0456] | [−0.0125, +0.0929] | 明確な差なし | 明確な差なし | 明確な差なし | no |
| 08 Scouter | Regression | NormMSE | −0.0062 | [−0.0227, +0.0102] | [−0.0160, +0.0128] | [−0.0251, +0.0428] | 明確な差なし | 明確な差なし | 明確な差なし | no |
| 09 scLong | 両方 | （主要尺度） | — | — | 計算不能 | 計算不能 | 判定不能（再現不能） | — | — | not_computable |
| 10 PertAdapt | 両方 | （主要尺度） | — | — | 計算不能 | 計算不能 | 判定不能（再現不能） | — | — | not_computable |
| 11 TxPert | 両方 | （主要尺度） | — | — | 計算不能 | 計算不能 | 判定不能（再現不能） | — | — | not_computable |
| 12 scLAMBDA | Single | pcc_hvg | −0.0304 | [−0.0474, −0.0135] | [−0.0496, −0.0134] | [−0.0696, −0.0015] | 逆転 | 逆転 | 逆転 | no |
| 12 scLAMBDA | Regression | pcc_hvg | −0.0399 | [−0.0530, −0.0267] | [−0.0578, −0.0233] | [−0.0755, −0.0152] | 逆転 | 逆転 | 逆転 | no |
| 13 biolord | Single | 正規化 MSE | −0.00587 | [−0.0159, +0.0041] | [−0.0131, +0.0022] | [−0.0191, +0.0092] | 明確な差なし | 明確な差なし | 明確な差なし | no |
| 13 biolord | Regression | 正規化 MSE | −0.0290 | [−0.0560, −0.0021] | **[−0.0549, +0.0002]** | **[−0.0775, +0.0247]** | 逆転 | **明確な差なし** | **明確な差なし** | **yes: (a),(b)** |
| 14 GenePert | Single | rmse | +0.4350 | [+0.0491, +0.7937] | [+0.0491, +0.7937] | **[−0.3340, +1.1098]** | 原著手法が有意に良い | 原著手法が有意に良い | **明確な差なし** | **yes: (b)** |
| 14 GenePert | Regression | rmse | −0.3097 | [−0.5787, −0.0895] | [−0.5787, −0.0895] | **[−0.9887, +0.0414]** | 逆転 | 逆転 | **明確な差なし** | **yes: (b)** |
| 15 scGenePT | Single | Pearson ΔTop20 | −0.1134 | [−0.1625, −0.0714] | [−0.1636, −0.0718] | [−0.2066, −0.0468] | 逆転 | 逆転 | 逆転 | no |
| 15 scGenePT | Regression | Pearson ΔTop20 | −0.1164 | [−0.1656, −0.0734] | [−0.1671, −0.0731] | [−0.2100, −0.0436] | 逆転 | 逆転 | 逆転 | no |
| 16 SC-MAMBA2 | Single | pearson_delta | −0.3035 | [−0.3572, −0.2548] | [−0.3562, −0.2535] | [−0.3961, −0.2141] | 逆転 | 逆転 | 逆転 | no（論文単位の判定は 判定不能（再現不能）のまま） |
| 16 SC-MAMBA2 | Regression | pearson_delta | −0.2974 | [−0.3516, −0.2465] | [−0.3535, −0.2466] | [−0.3989, −0.2098] | 逆転 | 逆転 | 逆転 | no（論文単位の判定は 判定不能（再現不能）のまま） |
| 17 SAMS-VAE | 両方 | ATE-Pearson | — | — | **計算不能** | **計算不能** | 逆転 | — | — | **not_computable（論文単位の判定は 逆転）** |

**代表尺度以外の主要行**（`verdict_robustness_estimators.tsv` に全件）のうち、判定が変わるのは 1 件:

| 論文 | 加法モデル | 尺度 | 元の区間 | (a) | (b) | 元 → (a) → (b) |
|---|---|---|---|---|---|---|
| 01 CPA | Single | **R2_mean_DE** | [−0.0813, −0.0370] | [−0.1146, +0.0146] | [−0.823, +5.301] | 逆転 → **明確な差なし** → **明確な差なし** |
| 01 CPA | Regression | **R2_mean_DE** | [−0.0852, −0.0527] | [−0.1271, +0.0023] | [−0.979, +6.609] | 逆転 → **明確な差なし** → **明確な差なし** |

01 の DEG 側の (b) 区間が極端に広いのは、条件別 DEG R² に大きな負の外れ値があるため
（`docs/audits/01_CPA.md` 123 行が「最小 −56 〜 −1,135」と記録している）であり、クラスター化の効果だけでは
ない。**区間の広さの主因は外れ値であって依存構造ではない**ことを明記しておく。

### 4.3 区間はどれだけ広がるか

区間を持つ 40 行（再計算 36 行 + 14 GenePert の既計算転記 4 行）での、
$(b)$ の区間幅 ÷ 元の区間幅:

- 01 CPA の R2_mean_DE 2 行を除く 38 行で 中央値 **1.76 倍**、範囲 0.82–3.27 倍。
- 01 CPA の R2_mean_DE では 138 倍・233 倍（上記の外れ値による）。

$(a)$ の区間幅 ÷ 元の区間幅: 同じ 38 行で中央値 **1.00 倍**、範囲 0.52–1.69 倍
（01 の R2_mean_DE を含めると上限 3.98 倍）。
条件単位の対応付き bootstrap が元の推定量そのものである 6 本（04, 05, 07, 14, 15, 16）では
比はすべて 0.97–1.02 で、差は乱数 seed に由来する Monte-Carlo 誤差にすぎない。

これは Results 5 の ε スキルで報告されている「組合せでクラスタ化すると区間が最大 2.2 倍に広がる」
（manuscript.md 608–610 行）と同じ桁であり、**主要判定についても同程度の過小評価があった**ことを示す。

### 4.4 (a) が「クラスター化」ではなく「推定量の取り替え」になっている論文

`a_same_estimand_as_original` 列に記録した。

- **(a) = 元の推定量（定義上同一）**: 04, 05, 07, 14, 15, 16（いずれも元から条件単位の対応付き bootstrap）。
  この 6 本では (a) は新しい情報を与えない。**隠さずそう書く。**
- **(a) は split 単位の t 区間から条件単位の推定量への取り替えを含む**: 01, 02, 03, 08, 12, 13。
  したがって 03 と 13 で (a) 下の判定が変わったことは、クラスター化の効果と推定量の取り替えの効果を
  分離できていない。**(a) の変化をクラスター化の効果と読んではならない。**

### 4.5 クラスター化が定義上作用しないケース（査読指摘 M-9 と同じ論点）

`condition_clustering_inert` 列。**条件**クラスター化は、各条件が 1 行しか持たない
（= 1 split・1 条件 1 観測）論文では定義上作用せず、クラスター = 標本単位になる:
**04, 05, 07, 14, 15, 16 の 6 本**（n_rows = n_unique_conditions = 9〜14）。
一方 **遺伝子**クラスター化はこの 6 本でも作用する（22 遺伝子で 14 条件、12 遺伝子で 9 条件など、
条件は必ず遺伝子を共有するため）。実際この 6 本の 18 行すべてで (b) の区間は (a) より
**1.70–2.11 倍**広い。

### 4.6 判定への含意（感度解析であり、事前登録基準の変更ではない）

`docs/experiment_plan.md` §7.2(3) / Supplementary Methods S4.2(3) は、遺伝子クラスター bootstrap を
**「split が 1–2 の場合の感度解析」**と位置づけている。すなわち (i) split が 3 以上の論文については
クラスター bootstrap を回す規定がそもそも無く、(ii) 回した論文でも判定には用いないと定めている。
本作業は事前登録の外側の**事後的な感度解析**であり、以下の再集計を「判定の変更」として提示しない。

参考値として、(b) の区間を判定規則に使った場合の件数（§4.2・§4.1 の主要比較の有意性の向きだけから
機械的に導いたもの。原著比較手法 B* との比較は再導出していない）:

| 事象 | 原稿の値 | (b) を用いた場合 | 内訳 |
|---|---|---|---|
| E1（Additive-Single） | 7/17 | **≤ 5/17** | 05 scFoundation が脱落（逆転 → 明確な差なし）。01 CPA は 2 つの主要尺度のうち R2_mean_DE が有意でなくなるため「評価尺度によって異なる」に移る。17 SAMS-VAE は計算不能のため上限表記 |
| E1（Additive-Regression） | 10/17 | **≤ 6/17** | 05, 13 biolord, 14 GenePert が脱落。01 CPA は上と同じ理由で移る。17 は計算不能 |
| E3 厳格（Additive-Regression） | 1/16 | **0/16** | 14 GenePert（原稿 473–482 行で既に開示済み） |
| E3 広義（Single） | 6/16 | **≤ 5/16** | 05 が脱落（01 CPA は E3 の分母外） |
| E3 広義（Regression） | 9/16 | **≤ 6/16** | 05, 13, 14 が脱落 |

判定が変わらないことが確認できたのは **02 GEARS, 04 scGPT, 07 AIDO.Cell, 08 Scouter, 12 scLAMBDA,
15 scGenePT（および再現不能のままの 16 SC-MAMBA2）**である。03 AttentionPert と 12 scLAMBDA は
(b) の下でも論文単位の判定（それぞれ「評価尺度によって異なる」）が変わらない。

**この表の向きは一貫して「加法モデルの優位を弱める」側である。** 逆向きの変化は (a) の 03 AttentionPert
1 件だけで、しかもそれは推定量の取り替えを含む（§4.4）。加法モデルに有利な集計を選んでいないことの
確認として記録する。

---

## 5. 計算できなかった論文と理由

| 論文 | 理由 | 必要なもの |
|---|---|---|
| 06 GeneCompass | 提案手法の予測値が存在しない（原著実装が実行不能）。条件別データ（`results/06_GeneCompass/metrics_per_perturbation.tsv`）は比較手法 GEARS と加法モデルのみ。GEARS 対加法の条件／遺伝子クラスター区間は `paired_bootstrap_gears_vs_additive.tsv` に既計算 | GeneCompass の実行（実行不能） |
| 09 scLong | 提案手法の再現値が存在しない（本学習を実施しない判断）。保存されているのは原著の報告値（`seen22_reported_vs_additive.tsv` の集計値 ± sd）のみで、条件別の対応データがない | scLong の学習・推論（GPU） |
| 10 PertAdapt | 提案手法の予測値が存在しない（実行不能）。`per_condition_metrics_*.tsv` の `method` 列は Additive-Single / Additive-Regression / No-Change のみ | PertAdapt の実行（実行不能） |
| 11 TxPert | 提案手法の予測値が存在しない（実行不能）。`per_condition_all.tsv` の `General` / `fast_retrieval_General` 列は**原著の比較手法（General baseline）**であって TxPert 本体ではない（`docs/audits/11_TxPert.md` 16・21 行） | TxPert の実行（実行不能） |
| 17 SAMS-VAE | 主要尺度 ATE-Pearson は (33 条件 × 5,000 遺伝子) を平坦化した 1 本の相関であり（`primary_metric_mapping.tsv`）、条件単位に分解できない。`/data/rba/runs/17_SAMS-VAE/results/*/` に保存されているのは `test_metrics.csv`（スカラー）と checkpoint のみで、条件別 ATE 予測は保存されていない | 2,500 粒子サンプリングによる ATE の GPU 再推論（100 run） |
| 14 GenePert | （再計算はしていないが既計算値あり）fold × family × hyperparameter の入れ子選択を再実装しないため、`scripts/papers/14_GenePert/analyze.py::gene_cluster_idx` の既計算値を転記した | — |

**17 SAMS-VAE についての補足**: `results/phase4/metric_audit/real_reevaluation_per_condition.tsv.gz` には
pack 17 の SAMS-VAE の条件別値が 100 組合せ分ある。ただし (i) 尺度が Phase 4 の共通尺度
（pearson_delta 等）であって原著の ATE-Pearson ではなく、(ii) 同一条件が 4〜16 行重複しているが
その反復の意味（split か f 水準か seed か）を示す列が無い。したがって**この表からの再集計は主要判定の
再推定にはならない**と判断し、実施しなかった。実施するなら「追加解析」として主解析と分ける必要がある。

---

## 6. 未確認事項

1. **02 GEARS の正規化版**: 原著 Fig.2f の尺度は No-Perturb で正規化した MSE だが、保存済みの主要推定量
   （`claim_audit_provisional.tsv` の `ci_low/ci_high`）は**未正規化の top-20 DE MSE** に対して置かれている。
   本表も未正規化に揃えた。条件別 No-Perturb MSE は
   `/data/rba/runs/02_GEARS/no_perturb_seed*/test_metrics_per_condition.tsv` に保存されており正規化版の
   再集計は可能だが、**実施していない**（点推定は GEARS 0.220 対 Additive-Single 0.078 と桁が違うため
   結論の向きは変わらないと見込まれるが、区間は確認していない）。
2. **15 scGenePT の代表行の選択**: `claims.tsv` の `primary=True` は 12 行（3 source × 2 原著手法 ×
   2 加法モデル）あり、本表は `source=published` × `scGenePT_GO-all` を代表に取った。
   残り 10 行の既計算 `gene_cluster_ci` はすべて 0 を除外している（§4.1 の引用元ファイルを参照）ので
   代表行の選択は結論を変えないが、「どれが主要か」は原稿に明示されていない。
3. **論文単位の判定（§8.3）の完全な再導出はしていない**。本作業が再推定したのは主要比較の差 Δ の区間と
   有意性の向きだけで、判定ラベルに必要な B*（原著比較手法のうち最良）との比較や
   「優位性縮小」の条件は再評価していない。§4.6 の件数は参考値である。
4. **(b) の下での多重性**: 17 本 × 2 加法モデル × 複数尺度の区間を並べているが、多重性は補正していない
   （元の解析と同じ扱い）。
5. **03 と 13 の (a) 下の変化**がクラスター化によるのか集計単位の取り替えによるのかは、本作業では分離
   できていない（§4.4）。分離するには split 単位の t 区間と条件単位 bootstrap を同一の集計関数で
   突き合わせる追加の設計が要る。

---

## 7. 本文（manuscript.md）への反映の提案

統括エージェントが書き換える前提で、案のみを記す。**原稿は本作業では変更していない。**
（行番号は 2026-12-27 時点の `manuscript/manuscript.md` のもの。）

### 7.1 置き場所

- Results 3 の Table 1（manuscript.md 241 行）の直後、「In every row of Table 1 …」の段落（251 行〜）の後に 2–3 文。
- Supplementary Table として `results/phase7/verdict_robustness.tsv` を **Table S4c** 等で追加し、
  本文から参照する（査読指摘 §3-1「Supplementary への本文参照がゼロ」への対応も兼ねる）。
- M-5(b) の条件数は同じ段落に 1 句で入れる。

### 7.2 英文案（1–3 文）

> **(A) Results 3、Table 1 直後に置く案**
> "Each verdict in Table 1 rests on 9–131 evaluation conditions per study (Supplementary Table S4c), and
> we therefore re-estimated every primary comparison both with a bootstrap over perturbation combinations
> and with the pre-specified gene-cluster bootstrap. Cluster intervals could be computed for 12 of the 17
> studies — for the five that could not be reproduced, and for SAMS-VAE, whose primary metric is a single
> correlation over a flattened condition × gene matrix, no condition-level interval exists without new
> inference — and they are a median 1.8× wider than the intervals reported above (range 0.8–3.3×, with one
> outlier: CPA's DE-gene R², where extreme per-condition values widen the interval far more). Under
> the gene-cluster bootstrap the interval crosses zero for scFoundation (both baselines), biolord
> (Additive-Regression) and GenePert (both baselines) and for CPA's DE-gene metric, so E1 would fall to at
> most 5/17 and 6/17 and strict
> E3 to 0/16 were that sensitivity interval used as the decision rule rather than as the sensitivity
> analysis the plan specifies (Supplementary Methods S4.2)."

> **(B) より短い 1 文版（Abstract には入れない）**
> "Re-estimating every primary comparison with a gene-cluster bootstrap widens the intervals by a median
> of 1.8× and moves three of the twelve auditable studies (scFoundation, biolord, GenePert) from
> 'reversed' to 'no clear difference' (Supplementary Table S4c)."

> **(C) Supplementary Table S4c の凡例案**
> "For each study and each additive baseline: the metric, subgroup and information scope of the primary
> comparison, the number of applicable conditions and distinct perturbation combinations behind it, the
> originally reported interval and its estimator, and the interval re-estimated by (a) a paired bootstrap
> over perturbation combinations and (b) the pre-specified gene-cluster bootstrap (10,000 resamples,
> seed 20261227). For the six studies whose reported estimator is already a condition-level paired
> bootstrap, (a) is the same estimand and differs only by Monte-Carlo error; for the six whose reported
> estimator is a t interval over splits, (a) also changes the aggregation unit, and a change under (a)
> must not be read as an effect of clustering alone. Condition-level clustering is inert in the six
> studies with one observation per condition; gene-level clustering is not, because conditions always
> share perturbed genes."

### 7.3 既存記述との関係

- manuscript.md 473–482 行は GenePert（E3 厳格）について既に同じ趣旨を書いている。上の案はそれを
  **17 本全体に一般化**するもので、重複を避けるため 473–482 行は「the only strict E3 positive」の
  部分に絞り、一般化した記述は Table 1 直後に置くのがよい。
- Results 5 の「クラスタ化で区間が最大 2.2 倍」（608–610 行）と本作業の「中央値 1.8 倍、最大 3.3 倍」は
  別の量（ε スキル 対 主要比較）なので、取り違えないよう両方に対象を明記する。
- 05 scFoundation の既計算 `gene_cluster_ci` が 0 をまたぐことは、値としては
  `docs/audits/05_scFoundation.md` §6.4 の表にあるが、原稿では一度も触れられていない。
  **少なくとも Supplementary には、GenePert と同じ扱いで明記が必要。**

---

## 8. 参照ファイル

- 入力（読み取りのみ）: `results/0*_*/claims.tsv`, `results/02_GEARS/claim_audit_provisional.tsv`,
  `results/01_CPA/baselines.tsv`, `results/03_AttentionPert/per_condition_*.tsv`,
  `results/04_scGPT/per_condition_metrics.tsv`, `results/05_scFoundation/per_condition_metrics.tsv`,
  `results/05_scFoundation/paired_differences.tsv`, `results/07_AIDO.Cell/per_condition_all.tsv`,
  `results/08_Scouter/per_condition_metrics.tsv.gz`, `results/13_biolord/per_condition_mse_de.tsv`,
  `results/14_GenePert/norman/paired_differences.tsv`,
  `results/15_scGenePT/additive_*_percondition.tsv`,
  `results/16_SC-MAMBA2/reproduced_per_condition_full_ps_seed*.tsv`,
  `results/16_SC-MAMBA2/additive/additive_per_condition.tsv`,
  `results/phase4/metric_audit/primary_metric_mapping.tsv`, `results/phase5/paper_ledger.tsv`,
  `/data/rba/runs/01_CPA/eval/cpa_eval.tsv`,
  `/data/rba/runs/02_GEARS/{gears,no_perturb}_seed*/test_metrics_per_condition.tsv`,
  `/data/rba/runs/12_scLAMBDA/eval_main/metrics_seed*.tsv`,
  `/data/rba/runs/15_scGenePT/published_seed42/*/rba_published_percondition.tsv`
- 既存実装（流用・照合）: `scripts/papers/04_scGPT/rba04.py::gene_cluster_bootstrap`,
  `scripts/papers/07_AIDO.Cell/baseline_audit.py::gene_cluster_bootstrap`,
  `scripts/papers/15_scGenePT/rba15.py::gene_cluster_bootstrap`,
  `scripts/papers/14_GenePert/analyze.py::gene_cluster_idx`,
  `scripts/phase6/units_and_cluster.py::cluster_boot_ci`
- 出力: `results/phase7/verdict_robustness.tsv`, `results/phase7/verdict_robustness_estimators.tsv`,
  `scripts/phase7/verdict_robustness.py`
- 乱数: seed = 20261227（本解析）/ seed = 0（既存実装との照合）、B = 10,000、パーセンタイル法 95%
