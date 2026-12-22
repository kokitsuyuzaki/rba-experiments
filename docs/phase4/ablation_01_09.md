# Phase 4B Ablation Audit — 論文 01–09

作成: 2026-12-22 / 担当: Phase 4B サブエージェント（前半 01–09）
事前登録: `docs/experiment_plan.md` v0.4 §9.1, §9.3 / 共通規則: `docs/subagent_brief.md` §10–§11
成果物: `results/phase4/ablation_audit/ablation_inventory_01_09.tsv`（マトリクス）、
`results/phase4/ablation_audit/ablation_evidence_01_09.tsv`（セルごとの根拠 100 行）、本ファイル。

> 統括エージェントへ: 本ファイルは `docs/phase4b_ablation_audit.md` への統合を前提としている。
> 10–17 は別エージェントの担当であり、本ファイルは一切触れていない。
>
> **列名の不整合（要調整）**: 並行作業の 10–17 側が出力した
> `ablation_inventory_10_17.tsv` / `ablation_evidence_10_17.tsv` は、本ファイル側と列名・列構成が異なる
> （inventory: `paper_id` + 日本語項目名 + 集計列 vs 本側 `id` + `i01_remove_dl` 形式 + `access_limitation`、
> evidence: `evidence_paper`/`evidence_code`/`note` の 3 列 vs 本側 `scope`/`evidence`/`source_type` の 3 列）。
> **そのまま concat できない。** 統合時にどちらかへ揃える必要がある。本側は
> 各セルに「評価対象データセット・サブグループの範囲」を示す `scope` 列を持っており、
> 「実施ありだが単独摂動データのみ」（08 Scouter）のような限定を区別できるようにしてある。

---

## 0. 本監査の方法と情報源

- **一次情報**は Phase 0 の文献監査 `docs/literature/01_CPA.md`–`09_scLong.md`（§2, §3, §8, §9, §11, §12, §13, §14, §18）と
  Phase 2/3 の `docs/audits/01_CPA.md`–`09_scLong.md`。これらは原著本文・Supplementary・公開コードを直接参照して
  作成されたもので、出典（節番号・Figure/Table 番号・コードのファイル名と行）が付されている。
- **コードの再確認**: RBA が導入した環境の site-packages で、GEARS と Scouter の合成演算を直接確認した
  （`/data/conda/envs/rba-gears/lib/python3.10/site-packages/gears/model.py`、
  `/data/conda/envs/rba-scouter/lib/python3.11/site-packages/scouter/_model.py`）。該当行は §2 と evidence TSV に記載。
- **追加の文献照会**（2026-12-22、ログイン不要の経路のみ）:
  - 05 scFoundation: bioRxiv v2 全文（`https://www.biorxiv.org/content/10.1101/2023.05.29.542705v2.full`）を再読し、
    摂動タスクにおける (1) 事前学習除去、(2) 計算量比較、(3) ランダム埋め込み置換、(4) 加法/no-change/mean ベースライン、
    (5) アブレーションごとの HP 再最適化がいずれも**存在しない**ことを再確認した。
  - 04 scGPT: 掲載版（Nat Methods）本文はペイウォール。PMC に全文が存在しないことを eutils で確認した
    （DOI 10.1038/s41592-024-02201-0 で PMC にヒットする 2 件はいずれも本論文を引用した別論文）。
    bioRxiv v3 は HTTP 429 で取得できなかった。したがって 04 の一部項目は「未確認（掲載版本文がペイウォール）」とする。
  - 06 GeneCompass: Cell Research 掲載ページは ID プロバイダへのリダイレクトで取得できなかった。
    Phase 0 が [CR] 本文・Supplementary Tables S3/S4 PDF・Supplementary Fig. S9 を直接参照しているので、そちらを根拠とした。
- **記録区分**は計画 §9.3.1 の 4 区分（実施あり（結果付き）/ 実施あり（結果が本文にない）/ 実施なし / 該当しない）。
  原著の入手経路が塞がっていて 4 区分のどれにも確定できないセルのみ、CLAUDE.md §2 に従って **「未確認」**と記録し、
  理由を evidence TSV の `unconfirmed` 列に書いた（04 の項目 5・9 の 2 セルのみ）。
- 「実施なし」は「当該実験が原著に報告されていない」という意味であり、「著者が実施していない」と断定するものではない。
  コードに実行の痕跡がある場合は「実施あり（結果が本文にない）」に分類した（01 CPA の linear decoder 版のみ該当）。

---

## 1. 集計（9 論文 × 11 項目 = 99 セル）

| 区分 | セル数 | 割合 |
|---|---|---|
| 実施あり（結果付き） | 26 | 26.3% |
| 実施あり（結果が本文にない） | 1 | 1.0% |
| 実施なし | 52 | 52.5% |
| 該当しない | 18 | 18.2% |
| 未確認 | 2 | 2.0% |

「該当しない」「未確認」を除いた**適用対象 79 セルに対する実施率は 27/79 = 34.2%** である。

### 1.1 項目別（各列の 9 論文内訳）

| # | 項目 | 実施あり（結果付き） | 実施あり（本文に結果なし） | 実施なし | 該当しない | 未確認 |
|---|---|---|---|---|---|---|
| 1 | 深層学習部分の除去 | 4 (01,02,04,09) | 0 | 5 | 0 | 0 |
| 2 | 事前学習の除去 | 1 (04) | 0 | 4 | 4 | 0 |
| 3 | 遺伝子埋め込みの除去 | 6 (03,05,06,07,08,09) | 0 | 2 | 1 | 0 |
| 4 | 遺伝子制御ネットワークの除去 | 4 (02,03,08,09) | 0 | 3 | 2 | 0 |
| 5 | Attention 機構の除去 | 1 (03) | 0 | 4 | 3 | 1 |
| 6 | 遺伝子間相互作用の除去 | 2 (02,03) | 0 | 2 | 5 | 0 |
| 7 | 非線形性の除去 | **0** | 1 (01) | 8 | 0 | 0 |
| 8 | ランダム埋め込みへの置換 | 3 (03,08,09) | 0 | 6 | 0 | 0 |
| 9 | パラメータ数・計算量を考慮した比較 | 1 (08) | 0 | 7 | 0 | 1 |
| 10 | 加法モデルとの比較 | 4 (01,02,08,09) | 0 | 5 | 0 | 0 |
| 11 | アブレーションごとの HP 再最適化 | **0** | 0 | 6 | 3 | 0 |

### 1.2 論文別

| id | 手法 | 実施あり | 適用対象 | 該当しない | 未確認 | 所見 |
|---|---|---|---|---|---|---|
| 01 | CPA | 3 | 5 | 6 | 0 | 構造が単純なため「該当しない」が多い。加法比較と非 DL 比較を主図で行い、自手法が優位でないと本文に書いている |
| 02 | GEARS | 4 | 9 | 2 | 0 | 構造アブレーションは本コホートで最も体系的（ED Fig. 3 / SI Note 12）。ただし主図に加法モデルが無い |
| 03 | AttentionPert | 5 | 10 | 1 | 0 | 相互作用項（NA-bias）を除くアブレーションを持つ唯一の論文。自ら不利な結果も Supp に明記 |
| 04 | scGPT | 2 | 7 | 2 | 2 | 事前学習データ量のアブレーションがあるが Replogle 単独摂動のみ。掲載版本文が未読 |
| 05 | scFoundation | 1 | 10 | 1 | 0 | 摂動タスクのアブレーションは実質 GEARS baseline との比較のみ、しかも HP が揃っていない |
| 06 | GeneCompass | 1 | 9 | 2 | 0 | 同上。加えて提案手法側で co-expression 経路が意図せず無効化されている |
| 07 | AIDO.Cell | 1 | 9 | 2 | 0 | 同上。計算資源の記載が一切ない |
| 08 | Scouter | 5 | 9 | 2 | 0 | 計算量を並記する唯一の論文。ただしアブレーションはすべて単独摂動データのみで Norman は対象外 |
| 09 | scLong | 5 | 11 | 0 | 0 | 加法モデル（ALM）を全区分で報告するが定義が不明。アブレーションが full を上回る例を自ら報告 |

---

## 2. 論文ごとの所見

### 01 CPA（Lotfollahi et al., Mol Syst Biol 2023）

- **評価できる点**: Norman の主図 Fig 5D で非 DL の linear / random baseline を並べ、本文で
  "The baseline approach achieved accurate predictions on par with both CPA and linear models ... a linear model or
  simple baseline can provide accurate predictions on mean" と、**自手法が優位でないことを明記している**
  （[Paper] Results "CPA allows modeling combinatorial genetic perturbations"）。本コホート 01–09 の中で、
  多重遺伝子摂動について自手法の優位性を主張していない唯一の論文である。
- **構造的に「該当しない」項目が多い**: 事前学習なし、外部遺伝子埋め込みなし、グラフなし、attention なし、
  摂動間相互作用項なし。潜在空間の合成 z = z_basal + Σ V_pert[m]·f_m(dose_m) は厳密に加法で、
  非加法性を生む箇所は**非線形デコーダのみ**である（[Paper] Methods; [App] Fig S1）。
- **項目 7（非線形性の除去）= 実施あり（結果が本文にない）**: HP grid に `decoder_activation ∈ {linear, ReLU}` があり
  （[repro] `seml/norman_config.yaml`）、さらに split ごとの linear decoder 専用スクリプト
  （[repro] `seml/norman_splits_linear.py` + `norman_splits_linear_config.yaml`）が存在するのに、
  結果が論文・Appendix のどこにも見当たらない。**CPA の非加法性を担う唯一の構成要素を外した実験が、
  実行可能な形で用意されながら報告されていない**という状態である。
- **項目 10（加法モデル比較）の定義の取り違え（Phase 3 で確定済み）**: 原著の "linear" は 2 つの単独摂動の
  pseudobulk の**平均** `(mean_A + mean_B)/2` であって、効果の和ではない（[Paper] Methods "Linear baseline";
  [repro] `notebooks/figure4/Fig4d.ipynb` cell 3/10）。さらに `str.contains` による部分一致のため、
  gene A を含む train 中の二重摂動の細胞と PTPN1⊂PTPN12・ZBTB1⊂ZBTB10 の部分文字列衝突の細胞も混入する
  （`results/01_CPA/baselines_meta.json`）。RBA の再現では DEG R² 中央値が
  linear 0.938 < Additive-Single 0.974 < Additive-Regression 0.983 で、**原著の "on par" という評価は、
  効果の和を置くと「CPA はそれらより劣る」に変わる**（`docs/audits/01_CPA.md` §6.3, §7）。

### 02 GEARS（Roohani et al., Nat Biotechnol 2024）

- **本コホート 01–09 で構造アブレーションが最も体系的**: ED Fig. 3 / SI Fig. 8 / SI Note 12 に
  No Graph, No GO Graph, No Co-Express Graph, No Cross-gene, No Gene-specific Decoder, MSE Loss の 6 変種があり、
  1/1・2/2・1/2・0/2 Unseen のカテゴリ別に top-20 DE MSE で評価している。SI Fig. 19 では
  GO 情報量・共発現グラフの細胞種・GO 近傍数も変えている。項目 4（GRN 除去）と項目 6（相互作用の除去）を満たす。
- **項目 6 の限界**: No Cross-gene は cross-gene layer（`gears/model.py` L102 `self.cross_gene_state`, L197–205）を
  外すが、**摂動埋め込みの合成演算子を純加法に置換するアブレーションは無い**。合成は
  「単独摂動埋め込みの和 → MLP」である（同 L170–173 で `pert_track` に加算、L71 `self.pert_fuse`、L178/180 で適用）。
  したがって「0/2 unseen では非加法相互作用の予測が本質であり cross-gene layer と多次元 gene embedding が
  それを可能にする」という SI Note 12 の主張のうち、**合成演算子の非線形性の寄与は検証されていない**。
- **項目 10 の所在**: 加法モデル（"Naive additive" = δḡa + δḡb、**実測単独効果の和**、SI Note 18）は
  **主ベンチマーク Fig. 2f には置かれておらず**（[misc] `Fig2f.ipynb` の run 一覧は `CPA_`, `gears2_seed`,
  `No_Perturb_`, `Linear_grnboost_top50_linear_` のみ）、ED Fig. 6a（LOO、GI subtype ラベル付き 72 combos）
  にのみ現れる。しかも ED6a の評価遺伝子は「真値が加法予測から最も乖離した top-20」で選ばれており、
  **構成上、加法モデルに不利な遺伝子選択**である（SI Note 18 の定義からの帰結）。
  Fig. 3c の GI precision@10 からは「全 combo で同じ GI score になり自明」として意図的に除外（SI Note 17 末尾）。
- **未公表の加法系比較**: [misc] `Fig2f_mean.ipynb` / `Fig2f-gearsonly_Norman.ipynb` に Mean / Median baseline による
  Fig. 2f 型の比較が存在するが、論文本文図には不掲載（evidence TSV の行 `02 / 10b`）。
- 項目 9（計算量）: SI Table 3 は GEARS 自身のデータセット別学習時間のみで、比較手法との対比は無い。

### 03 AttentionPert（Bai et al., Bioinformatics 2024）

- **摂動間の相互作用項そのものを除くアブレーションを持つ、本コホート 01–09 で唯一の論文**。
  NA-bias（E′z = Ez[1+β(m−1)tanh(K_NA zc)]、本文 §2.4 式(5)–(7)）を β=0 として外した比較が
  本文 Table 3（非加法遺伝子 NAG 上の MSE）と本文 Table 5（PL+PW w/o NA: seen0/2 0.168, 1/2 0.196, 2/2 0.104 vs
  full 0.159/0.193/0.097）にある。コードにも該当箇所がある（`NA_analysis.py` L72–73 のコメント
  "beta = 0 means no NA at all"）。
- 項目 3/5/8 も満たす: G2V（Gene2Vec 初期化）の有無（本文 Table 4, Table 5）、PertWeight（注意機構）の除去
  = "PL only"、PertLocal の除去 = "PW only"（本文 Table 5、PW only 0.172/0.202/0.120）、
  GO graph の random edges / random weights 置換（Supp Table 5）。
- **自分に不利な結果を明記している点は評価できる**: 本文 Table 4 で seen2/2 は GEARS(no CG, Rd) 0.087±0.003 が
  Ours 0.097±0.008 より低く、Supp §5.2.1 でも "AttentionPert does not beat all other revised GEARS models in
  seen 1/2 and seen 2/2 metrics" と書いている。
- **項目 7 の落とし穴（本監査の所見）**: "PW only" や "w/o NA" の変種でも、encoder 出力の和の後に
  BatchNorm→ReLU→MLP→gene-specific linear の非線形 decoder が残る（[repo] `model.py` L304–316）。
  したがって**これらの変種の最終出力は単独効果の厳密な加法にはならない**。論文 Supp §1.4 の加法性の主張は
  encoding H_PW についてのものであり、予測値の加法性ではない。
- **項目 10 = 実施なし**: 単独効果の和を予測モデルとして定量比較した結果は無い。本文 Fig. 6 は
  FOXA1+HOXB9 の 9 遺伝子について真の単独変化の和を棒グラフで並べた定性的図示のみ（本文 §3.4）。
  Table 3 の NAG の**定義**には真の単独効果の和を使っているのに、加法予測自身の MSE は報告していない
  （`NA_analysis.py` は `ours_NA` / `ours_no_NA` のみ評価）。
- 項目 9 = 実施なし: 本文・Supp を grep しても GPU 機種・VRAM・学習時間・パラメータ数の記載が一切ない。
- 項目 11: HP は Norman Split 1 の val で 1 度調整して全データセットに固定（Supp §3）。
  アブレーション用コードは repo に無く、著者は issue #2 で "We have used another code for a proper ablation study.
  I will upload ... if I can still find it." と回答している。

### 04 scGPT（Cui et al., Nat Methods 2024）

- **項目 2 = 実施あり（結果付き）だが対象が限定的**: 事前学習データ量 30K / 300K / 3M / 33M 細胞のアブレーション
  （Supp Note 4, Supp Fig. 13C）があり、結果は "the performance gain on perturbation is marginal ...
  Pearson_delta improvement from 0.229 to 0.242"（30k→33M）。**事前学習データを約 1/1000 にしても
  摂動予測性能がほぼ変わらない**ことを著者自身が示している。ただし評価は Replogle（単独摂動）のみで、
  Norman の二重摂動は含まれない。完全な from-scratch アブレーションの有無は未確認。
- **項目 1 = 実施あり（結果付き）だが定義不明**: 掲載版 Supp Table 6 に非 DL の LR baseline があり、
  Norman で scGPT 0.583/0.742 vs GEARS 0.547/0.715 vs LR 0.532/0.697。しかし **LR の入力特徴と目的変数が
  Supplementary に書かれておらず**（"the Linear Regression (LR) model" とだけ記載）、
  これが加法的な線形モデルに当たるかを判断できない。10 PertAdapt が "Linear (PCA, Ahlmann-Eltze)" を
  明示しているのとは対照的である（10 は別エージェント担当なので参考情報）。
- **項目 10 = 実施なし**: 加法ベースラインは無い。Control（対照平均）は**生発現 Pearson でのみ**報告され
  （0.981–0.994, Supp Table 9）、著者はこれを「生発現 Pearson は尺度として不適切」という根拠に使っているが、
  delta 指標では Control を報告していない。
- **未確認 2 セル**: 項目 5（attention の除去）と項目 9（計算量）は、掲載版本文（Results / Online Methods）が
  ペイウォールで、PMC にも全文が無いため断定できない（§0 参照）。Supplementary の範囲には該当記述が無い。

### 05 scFoundation（Hao et al., Nat Methods 2024）

- **摂動タスクのアブレーションは実質「GEARS baseline との比較」1 つだけ**。SI Note 1 の事前学習側アブレーション
  （埋め込み方式・損失など）は PBMC3k のクラスタリングで評価されており、摂動タスクは含まれない。
- **項目 3 = 実施あり（結果付き）だが単一因子の実験になっていない（本監査の重要所見）**:
  提案手法は GEARS のランダム初期化 `gene_emb` を scFoundation の細胞ごと gene context embedding に
  置き換えるものなので、GEARS baseline がそのまま「埋め込みを除いた条件」になる
  （[code] `GEARS/gears/model.py` L112–152、著者回答 issue #35）。しかし **baseline は hidden 128 / lr 1e-3、
  提案手法は hidden 512 / lr 1e-2** で、埋め込み以外も同時に変わっている
  （[code] `gears.py` L93–147、`run_sh/run_singlecell_norman.sh` vs `run_sh/run_singlecell_maeautobin-0.1B-res0-norman.sh`）。
  bioRxiv v2 Methods は "All baseline models were trained with default parameters" と述べており、
  ablated 側の HP 再最適化は行われていない（項目 11 = 実施なし）。
- **本文が触れていない不利な結果**: [NB] cell 17/21 の test 全体で、top20 DE の `mse_de` は
  baseline 0.2335 vs scFoundation 0.1827 だが、**全遺伝子の `mse` は 0.0032 vs 0.0087、
  全遺伝子 `pearson` は 0.9906 vs 0.9765 で scFoundation の方が悪い**。本文はこの点に触れていない。
- 項目 9 = 実施なし: Discussion は "surpass[es] other models in terms of parameter size"、
  "reduced computational and time costs for downstream users" と定性的に述べるのみ（bioRxiv v2 で 2026-12-22 に確認）。
  参考として RBA 実測では scFoundation 1 epoch 353 分 vs GEARS baseline 1 epoch 6.7 分で**約 53 倍**
  （`docs/audits/05_scFoundation.md` §5）。原著はこの差に見合う利得かを論じていない。
- 項目 10 = 実施なし。参考: magnitude score の定義上、純加法の予測（δ_{a+b}=δ_a+δ_b）は
  c_a=c_b=1、すなわち mag=√2 の**定数**になる（[code] `utils.py` `get_coeffs` からの帰結。原著に記載なし）。
  GI magnitude 解析は加法モデルを識別できない尺度である（Phase 4A の Metric Audit 側に申し送り）。

### 06 GeneCompass（Yang et al., Cell Res 2024）

- 05 と同型で、摂動タスクのアブレーションは「GEARS baseline との比較」1 つだけ。
  事前学習・prior knowledge のアブレーション（Supplementary Tables S3, S4）は cell type annotation /
  dosage-sensitive TF / GRN inference / drug dose response / gene expression profiling のみで、
  **摂動予測（GEARS）タスクは含まれない**（[CR] Tables S3/S4 PDF を Phase 0 が確認）。
- **項目 3/4 に関する重大な所見（コードからの確認）**: 提案手法側では、原 GEARS の
  `base_emb + 0.2*pos_emb`（co-expression GNN）経路が計算されるものの、`base_emb` が事前計算 embedding で
  上書きされ `pos_emb` が加算されていない（`geares/model.py` L225–249）。すなわち
  **「GeneCompass 埋め込みの追加」と「co-expression graph の削除」が同時に起きている**。
  論文はこれを graph ablation として報告していないし、GEARS baseline の学習条件
  （split・遺伝子集合・epoch）が GeneCompass 版と同一かも明記されていない（[CR] Fig. 5 legend）。
  したがって −15.4% の MSE 改善をどの要因に帰属できるかは論文からは決められない。
- コードには Geneformer embedding（`damoxing_type='geneformer'`、`geares/gears.py` L145）や
  prior 別 embedding（id_only / id+value / +coexp / +genefam / +peca / +promoter / fourPrior_Att / fourPrior_All、
  `geares/gears.py` L138–146; `geares/model.py` L53–95）の選択肢があるが、**摂動予測での結果は論文に無い**。
  選択肢の存在だけでは実行の証拠にならないので「実施なし」とし、コードの存在を根拠欄に記録した。
- 項目 10 = 実施なし（加法 / no-change / mean ベースラインは一切無い）。項目 9 = 実施なし。
- 項目 11 = 該当しない（摂動タスクのアブレーション自体が無いため対象が無い）。

### 07 AIDO.Cell（Ho et al., bioRxiv 2024 / NeurIPS 2024 workshop）

- 05・06 と同型。項目 3（Baseline (GEARS) = AIDO.Cell 表現なし、Table 4）のみ実施あり。
  ここでも HP が揃っていない（GEARS 側 epochs 20 / batch 10 / hidden 128 / lr 1e-3、
  AIDO.Cell 側 batch 30 / lr 1e-2。[SF-GEARS] `run_sh/*.sh`、[P] §3.4）。
- **項目 2 = 実施なし**: モデルサイズ別（3M–650M）の比較は**事前学習 loss のスケーリングのみ**（[P] Fig. 2, Table 1–2）で、
  摂動タスクは 100M だけ（"We plan to evaluate our large model AIDO.Cell (650M) in our next steps", [P] §3.1）。
- **項目 9 = 実施なし**: 比較対象の scFoundation も 100M で名目上はパラメータ数が近いが、
  それを揃えたという記述・解析は無く、GPU 機種・実行時間の記載もない（[P] 全文 grep で "seed", "±", "std" に該当なし）。
  参考（RBA 実測）: AIDO.Cell+GEARS 1 step 0.918 s / VRAM 13.8 GB に対し GEARS baseline は 1 epoch 4.7 分 / VRAM 2.5 GB
  （`docs/audits/07_AIDO.Cell.md` §5.3）。
- **項目 10 = 実施なし**: Ahlmann-Eltze et al.（"Deep learning-based predictions of gene perturbation effects
  do not yet outperform simple linear methods"）を参考文献 [22] として Intro（[P] p.2, "[19, 20, 21, 22]"）で
  引用しながら、**加法ベースラインの実験は行っていない**。本コホート 01–09 で、加法モデルの先行研究を
  引用しつつ実験しなかった唯一の例である。
- 項目 11 = 該当しない（アブレーションが無い。HP スイープ batch {30,60} × lr {1e-2,1e-3} は提案手法のみ）。

### 08 Scouter（Zhu & Li, Nat Comput Sci 2025）

- **項目 9（計算量の比較）を満たす、本コホート 01–09 で唯一の論文**: Norman で Scouter GPU 7 分 / 910 MB、
  GEARS 38 分 / 1,490 MB、biolord 3 分 / 356 MB を並記（[SD] Fig. 1d; [Main] "Computing resources":
  A40 48 GB, Xeon Gold 6326, RAM 256 GB）。パラメータ数そのものは報告されていない。
- **アブレーションは充実しているが、すべて単独摂動データセットのみで Norman の二重摂動は対象外**:
  LLM 埋め込みの劣化（NCBI 要約の先頭 K% / ランダム K% / 単語シャッフル）は Dixit, Adamson, K562, RPE1 の 4 つ
  （[SI] Sec. 4, Main Fig. 2i）、GEARS/biolord の GO 埋め込みを LLM 埋め込みに置換する統制実験も
  単独摂動のみ（[SI] Sec. 5, Main Fig. 2j）、細胞種記述付き埋め込みは Adamson のみ（[SI] Sec. 7）、
  K と予測 seed の感度解析も Adamson のみ（[SI] Sec. 9）、DEG 数の感度解析も Adamson のみ（[SI] Sec. 11）。
  **論文の中心的主張は二重摂動での大幅改善（"less than a half ... less than a quarter"）なのに、
  アブレーションはその条件で行われていない。**
- **項目 10 = 実施あり（結果付き）だが「加法」と呼んでいない**: 比較手法 biolord の 2 遺伝子予測は
  単独効果の加算である（[SI] Sec. 3 式 4 "biolord manually adds the effect of each single-gene perturbation";
  [misc] `code/biolord/run_biolord_norman.py` L35–64, L203–217）。特に seen2 では両単独が train にあるため
  「観測単独平均の和 − ctrl」＝ RBA の Additive-Single と同等の予測になっている。
  GI 解析では biolord を「常に完全加法で非加法相互作用を捉えられない」として除外（[SI] Sec. 3 末尾）。
  にもかかわらず**本文は biolord を加法ベースラインとして位置づけておらず**、
  Ahlmann-Eltze et al. 2025 は参考文献 24 件に含まれない（[Main] References）。
  実質的な加法比較の結果（[misc] `results/norman.csv` = SD Fig2m_n の中央値、本監査の再集計）:
  seen2 Scouter 0.054 (n=71) vs biolord 0.098 (n=90)、seen1 0.069 (48) vs 0.254 (254)、seen0 0.083 (6) vs 0.376 (32)。
  **ただし Scouter と biolord/GEARS は test 組合せが異なり、同一集合上の比較ではない**
  （`docs/audits/08_Scouter.md` §7）。seen0 の Scouter は 5 split 合計 6 組合せのみである。
- **項目 6 = 実施なし**: 2 遺伝子は 2 つの埋め込みの**単純な和**を入力とする
  （`scouter/_model.py` L64 `input_gene = self.embd[pert_idx].sum(axis=1)`、RBA 導入環境で直接確認）。
  和を MLP に入れる構造自体は非加法的出力を許すが、それを加法版（単独予測の和）と比較していない。
- 項目 1 = 実施なし: Norman での非 DL 比較は Control average（normalized MSE = 1 で尺度上自明）のみ。
  Training average baseline は単独摂動 4 データセットのみ（[SI] Sec. 10 Baseline 2, SI Fig. 2）。

### 09 scLong（Bai et al., Nat Commun 2026）

- **加法モデル（ALM）を全 Seen 区分で報告する、本コホートで最も踏み込んだ論文**（SI Table 1）。
  Seen 2/2: ALM MSE 0.135 / Pearson 0.846 vs scLong 0.123 / 0.884、GEARS 0.130 / 0.855、scFoundation 0.119 / 0.809。
  Discussion でも "the superior performance of scLong over the additive linear model (ALM) stems from ..." と
  正面から論じている。
- **項目 10 の定義の取り違え（本監査の最重要所見のひとつ）**: ALM の定義・学習データ・未見遺伝子の扱いが
  **本文・SI・コードのいずれにも書かれていない**。Main p.4 は "(Methods)" と参照するが Methods に ALM 節は存在せず、
  Repo を grep しても ALM の実装は無い。さらに RBA の再現では、**同じ Seen 2/2 の 18 条件で
  Additive-Single が MSE 0.069 / Pearson 0.964、Additive-Regression が 0.044 / 0.968**（`docs/audits/09_scLong.md` §6）で、
  報告された ALM（0.135 / 0.846）の**約半分の MSE** である。したがって報告された ALM は
  実測単独効果の和ではない可能性が高い。01 CPA の "linear"（＝平均）に続く、**2 例目のベースライン定義の乖離**である。
  特に単一未見摂動（Seen 0/1）で加法モデルが Pearson 0.509 を出す機序は文書から判断できない。
- **アブレーションは実施あり（項目 3/4/8）で、しかも不利な結果を隠していない**: w/o LEG, Random LEG, w/o GO, Random GO を
  SI Table 6/8 と Main Fig. 7a,b に報告し、検定も SI Table 15 にある。**Seen 2/2 では w/o LEG の Pearson 0.891 が
  full の 0.884 を上回り、w/o GO の MSE 0.114 が full の 0.123 を下回る**。すなわち著者自身のデータが、
  提案構造の主要部分（低発現遺伝子エンコーダ、GO グラフ）が Seen 2/2 では寄与していないことを示している。
- **項目 2 = 実施なし**: ランダム初期化 scLong に同じ head を付けた比較は無い。
  GEARS 自体を「事前学習なし」の比較対象として扱っているが、これは head も規模も異なるので統制比較ではない。
- **項目 6 = 実施なし**: 二重摂動は GEARS と同じく単一摂動埋め込みの**和**
  （Repo `GEARS/gears_reduce/model.py` L284–298 `pert_embeddings.sum(1)`）で、
  その後の非線形 decoder を除く/線形化するアブレーションは無い。
- **項目 5 の扱い（判断の明示）**: w/o LEG は 3 つの Performer モジュールのうち低発現遺伝子用 mini Performer
  （2 層, 8 heads, hidden 200）を除くものである。これを「Attention 機構の除去」に数えると過大評価になるので、
  項目 5 は「実施なし」とし、mini Performer の除去は項目 3 に計上した。

---

## 3. 横断的な所見

### 3.1 最も不足している項目

1. **項目 11（アブレーションごとの HP 再最適化）: 9 本すべてで実施なし（6 本）または対象なし（3 本）。
   実施あり 0 本。** アブレーションを持つ 6 本（01 を除く 02, 03, 04, 05, 08, 09）のいずれも、
   ablated 変種について HP を再探索したと述べていない。多くは「提案手法の最良構成で 1 度だけ探索し、
   全条件に固定」である（02 SI Note 22、03 Supp §3、08 Main "Selection of hyperparameters"、09 Main Methods p.13）。
   **アブレーションによる性能低下が、構造の必要性ではなく HP の不整合を反映している可能性を排除できない。**
2. **項目 7（非線形性の除去）: 実施あり（結果付き）0 本。** 唯一 01 CPA に実行可能なコード
   （linear decoder 版）があるが結果が公表されていない。**9 本すべてが「単独摂動効果の和」から
   予測を逸脱させる仕組み（非線形 decoder）を持ちながら、その仕組みを外した予測値を誰も報告していない。**
   これは RQ2/RQ3 にとって最も直接的に不足している実験である。
3. **項目 9（パラメータ数・計算量を考慮した比較）: 実施あり 1 本（08 Scouter）のみ、未確認 1 本（04）。**
   03 AttentionPert と 07 AIDO.Cell に至っては GPU 機種・時間の記載すら無い。
   RBA 実測では、05 scFoundation は GEARS baseline の約 53 倍（353 分 vs 6.7 分/epoch）の計算で
   top20 DE MSE を 0.2335→0.1827 に改善している一方、全遺伝子 MSE は悪化している。
4. **項目 6（摂動間相互作用の除去）: 適用対象 4 本中 2 本（02, 03）のみ実施あり。**
   「非加法効果を捉えられること」を売りにする手法群でありながら、その機構を外した比較は半数に留まる。
5. **項目 2（事前学習の除去）: 適用対象 5 本（04–07, 09）中 1 本（04）のみ、しかも Replogle 単独摂動限定。**
   基盤モデル 4 本（05, 06, 07, 09）は、いずれも「事前学習の有無を揃えた統制比較」を行っていない。
   GEARS baseline を「事前学習なし」の代用としているが、head もパラメータ数も HP も異なる。

### 3.2 原著のベースライン定義の取り違え・不整合が見つかった論文

| 論文 | 原著のベースライン名 | 原著での実際の定義 | RBA の Additive-Single との違い | 根拠 |
|---|---|---|---|---|
| **01 CPA** | linear | 2 つの単独摂動の pseudobulk の**平均** `(mean_A+mean_B)/2`。さらに `str.contains` の部分一致で train 中の二重摂動と部分文字列衝突（PTPN1⊂PTPN12 等）の細胞が混入 | 和ではなく平均。効果が半減する。ctrl + (δA+δB)/2 に相当 | [Paper] Methods "Linear baseline"; [repro] `Fig4d.ipynb` cell 3/10; `results/01_CPA/baselines_meta.json` |
| **09 scLong** | ALM (additive linear model) | **不明**。本文・SI・コードのいずれにも定義・実装が無い | 同一 18 条件で報告値 MSE 0.135 vs RBA Additive-Single 0.069（約 2 倍の差）→ 実測単独効果の和ではない可能性が高い | Main p.4; SI §2.1, §2.2; Repo grep; `docs/audits/09_scLong.md` §6 |
| **08 Scouter** | biolord（加法とは呼んでいない） | 単独効果の加算（seen2 では観測単独平均の和 − ctrl ＝ 実質 Additive-Single）。未観測遺伝子は biolord の予測単独で代替 | 定義は Additive-Single に近いが、未観測遺伝子では**モデル予測の単独効果**を使う点が異なる。また test 組合せが Scouter と異なる | [SI] Sec. 3 式 4; [misc] `run_biolord_norman.py` L35–64, L203–217; `docs/audits/08_Scouter.md` §7 |
| **04 scGPT** | LR (Linear Regression) | **定義未記載**（入力特徴・目的変数とも不明） | 加法的線形モデルに当たるか判断できない | [S] Supp Table 6, 9（"the Linear Regression (LR) model" とのみ記載） |
| 02 GEARS | Naive additive | δḡa + δḡb（**実測単独効果の和**）＝ Additive-Single と同種で、定義の取り違えは無い | 定義は一致。問題は**置かれた場所**（主図 Fig. 2f に無く ED Fig. 6a のみ）と、ED6a の遺伝子選択が加法モデルに不利なこと | SI Note 18; ED Fig. 6a legend; [misc] `Fig2f.ipynb` |

- 01 CPA（平均）と 09 scLong（定義不明・値が 2 倍乖離）は、**原著が「加法モデルと比較した」と述べながら、
  実際には加法モデルより弱いベースラインと比較していた**可能性が高いケースである。
- 02 GEARS は定義自体は正しいが、ED Fig. 6a の評価遺伝子が「真値が加法予測から最も乖離した top-20」であるため、
  **加法モデルに不利になるよう構成された評価**になっている。これは定義の取り違えではなく評価設計の問題で、
  Phase 4A（Metric Audit）にも関係する。

### 3.3 結論ありきにしないための記載

- 02 GEARS、03 AttentionPert、09 scLong の 3 本は、**アブレーションを体系的に実施し、自手法に不利な結果も
  本文・Supplementary に明記している**。特に 03 は seen1/2・seen2/2 で改変 GEARS に負けることを Supp §5.2.1 に書き、
  09 は w/o LEG / w/o GO が Seen 2/2 で full を上回ることを SI Table 6/8 に載せている。これらは高く評価すべき点である。
- 01 CPA は、多重遺伝子摂動について**自手法の優位性を主張していない**唯一の論文であり、
  「CPA・linear・baseline が同程度」という記述は RBA でも再現された（`docs/audits/01_CPA.md` §5.2, §7）。
  本監査の指摘は「CPA が過大評価されている」ではなく「原著が置いた加法ベースラインが弱すぎた」である。
- **逆に、加法モデルに有利な方向の偏りも記録しておく**: 02 GEARS の ED Fig. 6a のように、
  評価遺伝子の選び方によっては加法モデルが構成上不利になる。逆方向（加法モデルが構成上有利になる評価）の
  例は 01–09 の範囲では見つからなかった（探索したが見つからなかった、という意味で記録する）。
  ただし「train にしか単独摂動が無い条件に限って比較する」こと自体が加法モデルに有利な条件選択になりうる点は、
  Phase 3 で既に適用率として記録済みである（`docs/phase3_report.md` §2）。

---

## 4. 追加アブレーションの候補（計画 §9.3.2。**実行はしない**。承認は統括エージェント経由でユーザーが行う）

分類: **(a) 推論時に構造を変えるだけ（再学習なし）** / **(b) 構造を変えて再学習**。
所要時間は Phase 2 の実測（`docs/phase2_report.md` §2、各 `docs/audits/*.md` §5）に基づく。
利用可能な学習済みモデル: 01 CPA 13 split（`/data/rba/models/01_CPA/main/model_split*.pt`）、
02 GEARS seed 1–5、04 scGPT seed 0–2 + GEARS、05 scFoundation + GEARS baseline、06 GeneCompass 版 GEARS、
07 AIDO.Cell + GEARS baseline、08 Scouter 5 split × 2 埋め込み。
**03 AttentionPert は予測値のみ（25 run の `.npz`）でチェックポイントが無い。09 scLong は fine-tune 済みモデルが無い**
（本学習未実施。backbone 重みのみ `/data/rba/models/09_scLong/`）。

### 4.1 (a) 推論時のみ（再学習なし）

| # | 内容 | 対象 | 所要見積もり | 何を切り分けるか |
|---|---|---|---|---|
| A1 | **予測加法化 readout**: 学習済みモデルで単独摂動 A・B を各々予測し、二重摂動の予測を ctrl + (pred_A − ctrl) + (pred_B − ctrl) として合成し、モデル自身の二重摂動予測と比較する | 01, 02, 04, 05, 06, 07, 08 | GPU 計 **約 6–8 h**（02/06/08 各 0.1–0.3 h、04 0.3 h/seed、07 約 1.3 h、05 約 2.0 h、01 は 13 split で CPU/GPU 各数分） | モデルが実際に出力している非加法成分の大きさ。H4（複雑なモデルが非加法効果を学習できていない）の直接検証 |
| A2 | **合成演算子の加法化**: GEARS 系で `pert_fuse(Σ emb)` を `Σ pert_fuse(emb)` に置き換えて推論する（重みは変えない） | 02, 05, 06, 07（09 は適用可能だがモデル無し） | GPU 計 **約 4 h**（A1 と同じ推論量） | 潜在空間の合成が非加法か、decoder が非加法かの切り分け |
| A3 | **cross-gene 層の推論時無効化**: `cross_gene_state` の寄与を 0 にして推論（GEARS の No Cross-gene 再学習版に対する推論時版） | 02, 05, 06, 07 | GPU 計 **約 4 h** | 学習された cross-gene 寄与が test 時に実際に効いているか。原著の再学習版アブレーションと対になる |
| A4 | **FM 埋め込みのランダム置換（推論時）**: scFoundation / GeneCompass / AIDO.Cell の gene embedding をノルムを揃えたランダムベクトルに置換して推論 | 05, 06, 07 | GPU 計 **約 3.5 h** | 埋め込みの情報が推論時に使われているか。**ただし「ランダム埋め込みで学習した場合」とは別物であり、感度解析としてのみ解釈する**（混同しないこと） |
| A5 | **CPA の非加法性の所在の特定**: decode(z+V_A+V_B) と decode(z+V_A)+decode(z+V_B)−decode(z) を比較 | 01（13 split） | CPU/GPU **約 0.5 h** | CPA の非加法性が非線形 decoder のみに由来するという構造的事実の定量化 |

### 4.2 (b) 構造を変えて再学習

| # | 内容 | 対象 | 所要見積もり（根拠） | 優先度の理由 |
|---|---|---|---|---|
| B1 | **02 GEARS: `pert_fuse` を純加法に置換して再学習**（項目 6 の欠落部分を埋める） | 02 | GPU **約 2 h**（5 seed × 約 0.4 h。実績 2.1 h / 5 seed + no_perturb） | 最も安く、SI Note 12 の主張を直接検証できる |
| B2 | **02 GEARS: No Cross-gene / No GO Graph / Random GO の再学習**（原著 ED Fig. 3 の再現 + 加法モデル併記） | 02 | GPU **約 6 h**（3 変種 × 5 seed × 0.4 h） | 原著アブレーションを加法モデルと同じ図に載せられる |
| B3 | **08 Scouter: Norman での埋め込み劣化・加法 readout 再学習**（原著が単独摂動でしか行わなかった実験を二重摂動で行う） | 08 | GPU **約 1–2 h/変種**（5 split × 0.2 h。実績 1.9 h / 10 run） | 極めて安く、論文の中心的主張の条件で欠けている実験を埋める |
| B4 | **05/07: HP を揃えた統制比較**（GEARS baseline を提案手法側の hidden/lr で再学習し、埋め込みの効果と HP の効果を分離） | 05, 07 | GPU **約 4 h**（05 GEARS baseline 1.7 h、07 GEARS baseline 2.2 h） | §2 の最重要所見（単一因子になっていない）を解消できる。安い |
| B5 | **04 scGPT: 事前学習なし（ランダム初期化）で fine-tune**（Norman 二重摂動での事前学習除去。原著未実施） | 04 | GPU **約 5 h**（3 seed × 1.67 h。実測 1 epoch 6.0 分 × 15 epoch） | 項目 2 の未確認を解消し、Supp Fig. 13C の「事前学習の寄与は僅少」が Norman でも成り立つかを見る |
| B6 | **03 AttentionPert: NA-bias 除去（β=0）と PW only の再学習 + 加法モデル併記** | 03 | GPU **約 5 h**（Split 1 のみ、2 変種 × 5 反復 × 1.0 h）／全 5 split × 5 反復なら **約 25 h/変種** | 相互作用項を持つ唯一の手法で、加法モデルと同一集合で比較できる |
| B7 | **01 CPA: linear decoder 版の学習**（[repro] `seml/norman_splits_linear.py` の未公表実験） | 01 | GPU **約 14 h（4 split）／約 47 h（13 split 全部）**（実測 3.5–3.6 h/split） | 項目 7 で唯一コードが存在する実験。CPA の非加法性の寄与を直接測れるが、13 split だと高価 |
| B8 | **06 GeneCompass: co-expression 経路（`pos_emb`）を復元して再学習** | 06 | GPU 約 0.4 h（GEARS 側のみ）。**ただし GeneCompass の事前計算 embedding が非公開のため、提案手法側は実行不能** | 実行不能部分があるので、提案としては記録のみ |
| B9 | **09 scLong: 再学習を伴うアブレーション** | 09 | **提案しない**（1 run ≈ 173 GPU h、5 run ≈ 860 GPU h。`docs/phase2_report.md` §2） | 計算量が非現実的。ALM の定義は著者照会または文献調査で扱うべき |

### 4.3 推奨順（費用対効果）

1. **B1（2 h）+ B4（4 h）+ B3（1–2 h）= 計 7–8 GPU h** — いずれも安く、§2 で指摘した「単一因子になっていない」
   「主張の条件でアブレーションが無い」という欠落を直接埋める。
2. **A1–A5 のまとめ実行（計 18–20 GPU h、再学習なし）** — 非加法成分の所在を 7 本横断で測れる。H4 の主要証拠になる。
3. **B5（5 h）+ B6（Split 1 のみ 5 h）= 計 10 GPU h**。
4. **B2（6 h）**。
5. **B7（14–47 h）** — 価値は高いが高価。実施するなら 4 split（14 h）の縮小版から。

合計: 1–4 を全部実施しても **約 40–45 GPU h**（Phase 2 の実績 259.9 h の約 17%）。B7 を全 split で足すと約 90 h。

---

## 5. 未確認事項（Phase 4B 時点）

1. **04 scGPT の項目 5・9**: 掲載版 Nat Methods 本文（Results / Online Methods）がペイウォールで、
   PMC にも全文が無い（2026-12-22 に eutils で確認）。bioRxiv v3 は HTTP 429 で取得できなかった。
   → attention のアブレーションと計算量比較の有無は未確認のまま。
2. **04 scGPT の LR baseline の定義**（入力特徴・目的変数）。Supplementary には "the Linear Regression (LR) model" のみ。
3. **04 scGPT の完全な from-scratch アブレーション**の有無（Supp Note 4 は事前学習データ量のみ）。
4. **09 scLong の ALM の定義・学習データ・未見遺伝子の扱い・反復数**。本文・SI・コードのいずれにも無い。
   RBA の Additive-Single と MSE が約 2 倍乖離しており、何を計算した値なのか判断できない。
5. **01 CPA の linear decoder 版が実際に実行されたか**、結果がどこかに保存されているか。
6. **06 GeneCompass の co-expression 経路の無効化が意図的か**（`geares/model.py` L225–249）。
   また Fig. 5 に使われた embedding 種別・hidden size・GEARS baseline の学習条件。
7. **03 AttentionPert の Table 5 の w/o G2V の数値**（Phase 0 の文献監査に転記されていない）。
8. **02 GEARS の ED Fig. 3 / ED Fig. 6a の数値表**（source data の有無）。現状は図の目視読み取りのみ。
9. **05 scFoundation / 06 GeneCompass の掲載版 Methods**。05 は bioRxiv v2 で代替、06 は Cell Research の
   掲載ページがログインへリダイレクトされたため Phase 0 の記録で代替した。

---

## 6. 他 Phase への申し送り

- **Phase 4A（Metric Audit）へ**: (1) 02 GEARS の ED Fig. 6a は「真値が加法予測から最も乖離した top-20 遺伝子」で
  評価しており、尺度設計が加法モデルに不利な例である。(2) 05 scFoundation の GI magnitude score は、
  純加法予測に対して定数 √2 を返すので加法モデルを識別できない。(3) 04 scGPT の Supp Table 9 は、
  生発現 Pearson で Control が 0.981–0.994 を得ることを示しており、計画 §9.2.4 の
  「尺度が性能を区別できない」判定基準（No-Change が原著手法の 90% 以上）に該当する実例である。
- **Phase 4C へ**: 項目 7（非線形性の除去）が 9 本すべてで未公表であること、および A1（予測加法化 readout）は、
  「各モデル自身が予測した単独摂動効果を基準とした残差」（計画 §9.4.5(b)）の計算そのものである。
  A1 を実施すれば 4C.5(b) の材料がそのまま得られる。
- **Phase 5 へ**: ベースライン定義の乖離は 01 CPA（平均）・09 scLong（定義不明）・04 scGPT（定義未記載）の 3 本。
  「原著が加法モデルと比較したと述べているか」と「実際に単独効果の和と比較したか」は別の事象として数えること。
