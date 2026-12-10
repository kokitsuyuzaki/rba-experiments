# C07 SAMS-VAE — Literature Audit (Phase 0, 追加候補)

> Status: Phase 0 (desk research only; no code run, no data downloaded)
> Auditor: Claude Code subagent / Date: 2026-12-10
> Rule: 確認できない情報は「未確認」と書き、推測で補完しない。各項目に出典（節・Figure・Table・Supplementary・コードのファイル名/行）を付す。
>
> 位置づけ: 追加候補（`docs/literature/candidates/C03_screening_others.md` §1, §2.6 で include 推奨）。コホートへの追加はユーザー承認待ち（`docs/experiment_plan.md` §3）。
>
> 略記:
> - [arXiv] = arXiv:2311.02794v2（2024-01-16, 19 pp., 本文 + Appendix A.1–A.6）。v1 は 2023-11-05。v2 の更新内容は arXiv コメント欄に "cosmetic fixes, updated references, added simulation to appendix" とある。
> - [NeurIPS] = proceedings 版本文 PDF（8 pp.+refs, `0001ca33...-Paper-Conference.pdf`）と Supplemental PDF（`...-Supplemental-Conference.pdf`, 7 pp.）。§4.2 と Fig. 4 の記述は [arXiv] と同一であることを `pdftotext` 出力の grep で確認した（全文 diff は取っていない）。
> - [code] = github.com/insitro/sams-vae @ 10d781c（最終コミット 2023-10-20 "adding aws cli imnstructions"）。行番号はこのコミット時点のもの。
> - [nb] = [code] `paper/experiments/norman_ood/figures.ipynb` に**保存されていたセル出力**（著者の実行結果。RBA が実行したものではない）。
> - [sc-pert] = github.com/theislab/sc-pert `datasets/Norman_2019.ipynb`（main ブランチ、2026-12-10 取得。保存出力を参照）。
> - ※ スクリーニング（C03）との相違点は §19 にまとめた（前処理の出典が GEARS ではないこと、Fig. 9 に限定的な加法比較があること）。

## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | Modelling Cellular Perturbations with the Sparse Additive Mechanism Shift Variational Autoencoder | [arXiv] p.1; NeurIPS proceedings ページ |
| Authors | Michael Bereket, Theofanis Karaletsos（いずれも研究当時 insitro） | [arXiv] p.1 脚注 |
| Year / Venue | NeurIPS 2023（Advances in Neural Information Processing Systems 36, Main Conference Track） | proceedings.neurips.cc の abstract ページ |
| DOI | 10.52202/075280-0001（proceedings ページ記載。doi.org は proceedings.com/075280-0001.html にリダイレクトすることを確認）。arXiv DOI: 10.48550/arXiv.2311.02794 | proceedings ページ HTML; `curl -I https://doi.org/...`; arXiv abs ページ |
| Preprint (if any) | arXiv:2311.02794 v1（2023-11-05）, v2（2024-01-16） | arXiv abs ページの submission history |
| Official code | https://github.com/insitro/sams-vae（本文 §4 "Code availability"） | [arXiv] §4 |
| Code license / last commit | CC-BY-NC 4.0（`LICENSE`、Insitro, Inc. 2023。非営利限定）/ 10d781c, 2023-10-20 | [code] `LICENSE`, `git log` |

## 2. Method overview（提案手法の概要）
- 生成モデル: 細胞 i の潜在状態を z_i = z_i^b + z_i^p とし、z_i^p = Σ_t d_{i,t} (e_t ⊙ m_t)（式(1)）。e_t ∈ R^{Dz} は摂動 t の潜在埋め込み、m_t ∈ {0,1}^{Dz} は疎マスク（事前分布 Bern(α)）。z^b ~ N(0, I)。摂動 t の効果は**潜在空間での加算**で合成される（[arXiv] §2.1, Algorithm 1; [code] `sams_vae/models/sams_vae/model.py` L109 `z = samples["z_basal"] + torch.matmul(D, samples["E"] * samples["mask"])`）。
- 観測モデル: ρ_i = f_θ(z_i)（softmax 出力の NN）、λ_i ~ Γ(ρ_i l_i, θ_d)、x_i ~ Poisson(λ_i)。すなわちライブラリサイズ l_i を条件とする負の二項分布（[arXiv] §2.2）。デコーダは residual 接続と leaky ReLU を持つ全結合 NN（[arXiv] A.4）。
- 推論: 確率的変分推論（ELBO）。mean-field と "correlated" 変分族（q(z^b | x, z^p), q(e_t | m_t)）を提案（[arXiv] §2.3, 式(4)(5)）。m_t の勾配は Gumbel-Softmax straight-through 推定量で計算する。
- CPA-VAE: m_t ≡ 1 に固定したアブレーション（疎性を除いたもの。CPA の潜在加算仮定を持つ完全な生成モデル）（[arXiv] §2.4, Algorithm 2）。
- 組合せの扱い: `encode_combos_as_unique=False` の場合、組合せ細胞の d_i は 2 つの単独 guide の one-hot の和（[code] `sams_vae/data/norman/data_module.py` L77–81）。**未観測組合せの予測は、学習済みの単独摂動の潜在効果の和を非線形デコーダに通すことで行われ、組合せ固有のパラメータは存在しない**（式(1) とコードからの読み取り）。

## 3. Original claims（原著の主要な主張、特に多重摂動予測に関するもの）
- Abstract: "SAMS-VAE outperforms comparable models in terms of generalization across in-distribution and out-of-distribution tasks, including a combinatorial reasoning task under resource paucity"。
- Introduction: "SAMS-VAE achieves superior predictive capability over baselines ... including combinatorial generalization when multiple perturbations are applied"。
- §4.2 Results（norman-ood）: "SAMS-VAE and CPA-VAE both achieve strong performance on the norman-ood task across metrics, often within 1 standard deviation of one another. Conditional VAE achieves similarly strong performance for average treatment effect prediction, though is weaker on the IWELBO metric." / "SVAE+, which models combinations as totally new treatments, is unable to predict the effect of a new combination" / "These results support the utility of the compositional mechanisms in SAMS-VAE and CPA-VAE"。
- §4.2 Results（norman-data-efficiency）: "These results further support the utility of the additive composition mechanism from SAMS-VAE and CPA-VAE in low data settings."
- Fig. 9 キャプション（A.6）: "We observe that SAMS-VAE improves prediction beyond a naive linear model that predicts the sum of each perturbation independently, though it still faces difficult predicting some nonlinear interactions (e.g DUSP9 + ETS2)"。
- Conclusion: "improved predictive performance compared to omitting the sparsity assumption"。
- 注意: 多重摂動について、本文は SAMS-VAE が全比較手法より優れるとは主張していない（CPA-VAE と 1 SD 以内、ATE では Conditional VAE と同程度、と自ら記述）。主な主張は「合成機構を持つモデル（SAMS-VAE / CPA-VAE / CVAE）が SVAE+ より優れる」ことと「IWELBO で SAMS-VAE / CPA-VAE が上位」であることである。

## 4. Multi-gene perturbation benchmark: target Figures / Tables
| Figure/Table | 内容 | データセット | 指標 | 比較手法 |
|---|---|---|---|---|
| **Fig. 4 左（主対象）: norman-ood** | 学習に含める組合せの割合 f ∈ {0, 0.25, 0.5, 0.75, 1.0}。test は held-out 25% の組合せ（f=1.0 のみ test 組合せも学習に含む in-distribution 条件）。5 random splits | Norman 2019（sc-pert 版, 5,000 HVG） | Relative test IWELBO, ATE-Pearson（全遺伝子） | CPA-VAE, Conditional VAE, SVAE+（SAMS-VAE / CPA-VAE は correlated inference）。**加法モデルは含まれない** |
| Fig. 4 右: norman-data-efficiency | 全組合せの細胞を一様にサブサンプリングして学習（割合 0–1.0）。test 組合せは学習に含まれる（f=0 を除く） | 同上 | 同上 | 同上 |
| Fig. 10（A.6） | Fig. 4 の拡張アブレーション（mean-field E / Z の組合せ、CPA-VAE mean-field Z） | 同上 | 同上 | SAMS-VAE 変種, CPA-VAE 変種, CVAE, SVAE+ |
| **Fig. 9（A.6）** | norman-ood の held-out 組合せ 4 例（CEBPE+CNN1, FOSB+PTPN12, DUSP9+ETS2, CBL+PTPN12）。GEARS（Roohani et al.）で強い非線形 GI とされた組合せ・遺伝子（各 10 遺伝子）を表示 | Norman | 平均 DE（log2 fold change）の MSE | **"naive linear model"（単独効果の和）** と SAMS-VAE のみ |
| Table 1, Fig. 2, 3, 7, 8 | replogle-filtered（単独 CRISPRi のみ） | Replogle 2022 | IWELBO, mask 精度, ATE-Pearson | — **多重摂動ではないため RBA 対象外** |

多重遺伝子摂動（2 guide 組合せ）を定量評価している（yes）: Fig. 4 左 の f ∈ {0, 0.25, 0.5, 0.75} が「未学習組合せの予測」に該当する。数値は図のみで本文の表は無い。ただし [nb] の保存出力に集計値の全表がある（§15）。

[nb] cell 11 の保存出力から読み取った Fig. 4 左の値（mean ± SD, n = 5 splits。行の選択は `n_layers==1`, `mean_field_encoder != True`, `encode_unique==False`（SVAE+ のみ True）で、[nb] cell 10/12 の Fig. 4 用フィルタと同じ。図の目視と整合することを確認）:

| 指標 | モデル | f=0 | 0.25 | 0.5 | 0.75 | 1.0（in-dist.） |
|---|---|---|---|---|---|---|
| ATE-Pearson (test) | SAMS-VAE (corr.) | 0.682±0.011 | 0.720±0.030 | 0.736±0.021 | 0.733±0.016 | 0.775±0.012 |
| | CPA-VAE (corr.) | 0.643±0.049 | 0.703±0.047 | 0.719±0.044 | 0.723±0.047 | 0.779±0.031 |
| | Conditional VAE | 0.689±0.021 | 0.707±0.024 | 0.717±0.018 | 0.722±0.015 | 0.769±0.009 |
| | SVAE+ | −0.034±0.077 | −0.025±0.061 | −0.076±0.070 | 0.006±0.031 | 0.764±0.014 |
| Relative IWELBO (test) | SAMS-VAE | 0（基準） | 4.41±0.48 | 6.38±0.53 | 7.59±0.44 | 11.19±0.64 |
| | CPA-VAE | 0.40±0.44 | 3.91±0.77 | 5.70±0.41 | 7.24±0.39 | 10.84±0.64 |
| | Conditional VAE | −2.43±0.80 | 0.96±0.82 | 3.41±0.67 | 4.91±0.54 | 9.29±0.64 |
| | SVAE+ | −3.55±0.34 | −1.36±0.50 | 0.07±0.41 | 1.20±0.57 | 8.35±0.69 |

- 上表は**原著の報告値に準ずる値**（著者 notebook の保存出力）であり、RBA の再現値ではない。論文本文には数値が無いため、Phase 2 ではこれを報告値として扱うか（図の読み取りと併記）を決める必要がある。
- 点推定では、f=0 の ATE-Pearson は Conditional VAE（0.689）が SAMS-VAE（0.682）を上回る。f=1.0 では CPA-VAE（0.779）が上回る（原著本文の「1 SD 以内」という記述と矛盾しない）。
- [nb] には `ATE_pearsonr_top20-test` も保存されている（例: SAMS-VAE f=0.75 で 0.907±0.010, CPA-VAE 0.905±0.015, CVAE 0.908±0.012）。ただし論文の図には使われていない。

## 5. Datasets
| Dataset | 取得元(URL/accession) | 摂動方式 | 細胞種/セルライン | 単独摂動数 | 多重摂動組合せ数 | 細胞数 | 推定サイズ | 出典 |
|---|---|---|---|---|---|---|---|---|
| Norman et al. 2019（sc-pert "Norman processed" 版） | コードの取得先: `s3://insitro-research-2023-sams-vae/data/norman.h5ad`（[code] `sams_vae/data/norman/download.py` L3）。元データ: figshare https://ndownloader.figshare.com/files/34027562（[code] `sams_vae/data/norman/README.md`）。原データ GEO GSE133344 | CRISPRa Perturb-seq | K562 | 105 unique targeting guides（本文）。guide 列数のコード上の確認は未実施 | 131（本文）。[code] docstring は "132 unique combinations"（`data_module.py` L231）で、本文と不一致 → 未確認 | 111,255（本文; [sc-pert] 保存出力 111,255 × 19,018 と一致） | ~1.6 GB（[code] README "the Norman dataset is approximately 1.6GB"） | [arXiv] §4.2; [code]; [sc-pert] |
| Replogle 2022（replogle-filtered） | `s3://.../replogle` 系（[code] `sams_vae/data/replogle/`） | CRISPRi | K562 | 722 guides | 0 | 118,461 | ~550 MB（README） | [arXiv] §4.1 — 多重摂動なし、RBA 対象外 |

- S3 上の `norman.h5ad` と figshare 34027562 が同一ファイルかは未確認（ダウンロード禁止のため）。
- 本文の前処理の出典 [6] は Ji, Lotfollahi, Wolf, Theis (2021) Cell Systems（sc-pert）であり、**GEARS 版 Norman（91,205 細胞, 5,045 遺伝子）とは別の版**である（[arXiv] §4.2, 参考文献 [6]; GEARS 版の値は `02_GEARS.md` §5, §6）。

## 6. Preprocessing
- 遺伝子フィルタリング（sc-pert 側, [sc-pert] cell 2–3）: `filter_cells(min_genes=200)`, `filter_genes(min_cells=20)`, `n_genes_by_counts < 6000`, `pct_counts_mt < 15` → 111,255 細胞 × 19,018 遺伝子。
- HVG: [sc-pert] cell 4 で normalize_total(1e4) → log1p の後に `sc.pp.highly_variable_genes(adata, n_top_genes=5000, subset=False)`（flavor は既定値）。SAMS-VAE は sweep 設定 `highly_variable_genes_only: True` でこの 5,000 HVG に絞る（[code] `data_module.py` L56–57; `paper/experiments/norman_ood/configs/*_hvg.yaml`）。本文の "5,000 gene expression features" と整合する。被摂動遺伝子を HVG に追加する処理は無い（[code] に該当処理が無いことを確認）。
- 正規化・変換: モデルは**生カウント**（`adata.layers["counts"]`）を学習する（[code] `data_module.py` L58）。エンコーダ入力のみ log 変換 + 標準化（`log_standardize`。統計量は train 細胞から計算, L113–124; [arXiv] A.4）。
- 評価空間: DE / ATE は細胞ごとに total = 1e4 に正規化 → log2(x+1) → 群平均の差（`method="perturbseq"`; [code] `sams_vae/analysis/average_treatment_effects.py` L51–66, L160–163; `paper/experiments/norman_ood/2_launch_sweep_evals.py` L20 `perturbseq=1`）。**GEARS の ln(1+x) とは底が異なる**。
- 対照: guide one-hot 列の和が 0 の細胞を "non-targeting" とする（[code] `data_module.py` L72–76）。`guide_` 列に NegCtrl が含まれるかは未確認。

## 7. Data split
- 方式（norman-ood; [code] `data_module.py` `NormanOODCombinationDataModule._get_split_labels` L268–336）:
  1. `num_guides==2` の `guide_identity`（組合せ）を sort し、`np.random.default_rng(split_seed)` でシャッフルする。
  2. 先頭 `int(f × N)` 個を train 組合せ、末尾 `ceil(0.25 × N)` 個を test 組合せとする（`frac_combinations_test: 0.25`, 各 sweep yaml）。N=131 でも 132 でも test 組合せは 33 個。
  3. 組合せ細胞全体を先に細胞単位で test 20% / 残り（さらに val 20%）に分割（`train_test_split(random_state=split_seed)`）し、その後で組合せラベルにより絞り込む。そのため **test は test 組合せの細胞の約 20% のみ**で、test 組合せの残り約 80% の細胞はどの split にも使われない（f<0.75 の場合）。
  4. 単独 guide 細胞と対照細胞（`num_guides<2`）は 80/20 で train/val に分ける。**test には含めない**。
- train/val/test の構成: train = 単独 + 対照の 80% + train 組合せ細胞。val = 単独 + 対照の 20% + train 組合せの val 細胞。test = test 組合せの細胞（約 20%）。f=1.0 では test 組合せも train に入るため、未学習組合せの評価ではない。
- 単独摂動が train に含まれるか: すべての単独 guide の細胞の約 80% が、全 split・全 f で train に含まれる。したがって**構成要素の単独が train に無い組合せは、設計上は存在しない**（GEARS の seen 2/2 に相当するもののみ）。ただし、Norman の全 131 組合せについて両方の構成 guide の単独細胞がデータ中に存在するかは未確認（データ取得後に obs で確認できる）。
- seed / 反復: `split_seed` ∈ {0,…,4}（5 splits）。学習 seed は 0 で固定（sweep yaml `seed: value: 0`）。split ごとの学習は 1 回のみ。
- 組合せのラベル順序: `guide_identity` の文字列単位で組合せを数えるため、A_B と B_A が別 identity として存在すれば別条件になる。これが 131 と 132 の差の原因かは未確認。

## 8. Baselines / comparison methods
| 手法 | 学習条件 / ハイパーパラメータ | 出典 |
|---|---|---|
| CPA-VAE | SAMS-VAE で m≡1。correlated z^b guide。embedding prior scale 1, latent 200, decoder hidden 400, n_layers {1,2,4}, encode_unique {T,F}, mean_field_encoder {T,F} の grid | [arXiv] §2.4; [code] `configs/sweep_cpa_vae_hvg.yaml` |
| Conditional VAE (Sohn et al. 2015) | d_i（multi-hot）を z_i に連結してデコード。encode_unique {T,F} の grid | [arXiv] A.4; `sweep_conditional_vae_hvg.yaml` |
| SVAE+ (Lopez et al. 2023) | Beta(1,2) mask prior。**組合せを新しい one-hot として符号化**（`encode_combos_as_unique: True` 固定）するため、未学習組合せは予測できない | [arXiv] §4.2, A.3.2; `sweep_svae_plus_hvg.yaml` |
| SAMS-VAE アブレーション（mean-field E / z^b） | Fig. 10 のみ | [arXiv] Fig. 10 |
| "naive linear model" | 単独効果の和（Fig. 9 の 4 組合せのみ）。単独効果を data と model のどちらから取ったか、どの split/seed か、計算コードはいずれも未確認（[code] 内に該当コードが見つからない） | [arXiv] Fig. 9 |
| CPA 本体, GEARS | **比較していない**（GEARS は Related Work で言及のみ） | [arXiv] §5 |

共通設定: Adam, lr 3e-4, batch 512, 30,000 steps, gradient clip 100, 学習時の粒子数 5, NB likelihood（`library_nb`）（各 sweep yaml）。

## 9. Hyperparameters of the proposed method（設定・選択方法）
- latent 200, decoder/encoder hidden 400, mask prior Bern(0.01), embedding prior scale 1, embedding encoder 4 層 × 400（correlated guide）（`sweep_sams_vae_correlated_hvg.yaml`; [arXiv] §4.2 "Based on validation performance ... SAMS-VAE is trained with a Bern(0.01) prior"）。
- Grid: n_layers {1,2,4} × encode_unique {T,F} × mean_field_encoder {T,F}。
- 選択: [nb] cell 4 "Selecting n_layers ... using validation IWELBO when trained with all combos ... we will use the simplest models (1 hidden layer)"。つまり n_layers は f=1.0 の val IWELBO を見て決めたが、最終的には最良値ではなく「最も単純な 1 層」を選んでいる（SAMS-VAE correlated では 1 層が val 最良, [nb] cell 5）。Fig. 4 では encode_unique=False（SVAE+ のみ True）と mean_field_encoder=False を使う（[nb] cell 10, 12）。
- チェックポイント: `val/loss`（負の ELBO）が最小のもの（[code] `train.py` L211–219）。val に test 組合せは含まれない。
- 本文は "single hidden layer MLP encoders and decoders" と記載しており、選択結果と一致する。

## 10. Metrics
| 指標 | 定義（対照・平均・DEG選択等） | 評価対象遺伝子 | 集計方法 | 出典 |
|---|---|---|---|---|
| test IWELBO | 重要度重み付き ELBO（Burda et al.）による held-out 対数周辺尤度 log p(X\|D) の下界推定。K=100 粒子。摂動変数（E, mask）は guide から 1 組をサンプルしてバッチ間で共有。**z^b は test 細胞の発現 x をエンコーダに入れて推論**する。観測ライブラリサイズを条件とする。グローバル変数の事前項は評価に含めない（"does not score plated variables against priors"） | 5,000 HVG の生カウント | 細胞ごとの IWELBO の test 細胞平均 | [arXiv] §3.1 式(6)(7), §4.2; [code] `eval.py` L65–74; `sams_vae/models/utils/predictor.py` `compute_predictive_iwelbo` L67– |
| Relative IWELBO | 同じ split の「SAMS-VAE correlated, f=0, n_layers 一致」の test IWELBO を引いた値。split 間の変動（SD ~18）を除くための正規化 | 同上 | split ごとに差を取り、5 split の mean±SD | [arXiv] Fig. 4 caption; [nb] cell 7–9 |
| ATE-Pearson（主尺度の一つ） | モデル側: ATE_model(d*) = E[log2(1e4·x/Σx + 1) \| do(d*)] − E[同 \| do(d0)]。z^b は**事前分布**から、E, M は事後（guide）からサンプルし、NB から x をサンプルする。library size 1e4。2,500 粒子。データ側: DE_data(d*) = mean_cells∈d* log2(CP10k+1) − mean_ctrl log2(CP10k+1)。**DE_data は全細胞**（split を問わず `adata` 全体。test 組合せのどの split にも属さない細胞と、val/train の対照も含む）で計算する。Pearson r は **test 摂動 × 遺伝子の行列を平坦化した 1 本のベクトル**で計算する（摂動ごとの相関の平均ではない） | 5,000 HVG 全部 | split ごとに 1 値、5 split の mean±SD | [arXiv] §3.2; [code] `eval.py` L76–109, `get_ate_metrics` L114–123; `data_module.py` L199–210（`split=None`）; `average_treatment_effects.py` |
| ATE-Pearson top20 / ATE-R² / ATE-R² top20 | top20: 各摂動で \|DE_data\| 上位 20 遺伝子（全データから選択）に限定した平坦化 Pearson。R²: sklearn `r2_score(DE_data, ATE_model)` | top20 or 全遺伝子 | 同上 | [code] `eval.py` L114–133。**論文の図には不使用**（[nb] には top20 の値が保存されている） |
| Fig. 9 MSE | 選んだ約 10 遺伝子での平均 DE（log2FC）の予測と実測の MSE | GEARS で非線形とされた遺伝子 | 組合せごと（4 例のみ） | [arXiv] Fig. 9。計算コードは [code] に無い（未確認） |

## 11. Replicates, seeds, statistical tests
- 反復は split のみ（5 splits, split_seed 0–4）。学習 seed は 0 固定で、seed の反復は無い（sweep yaml）。
- エラーバーは 5 split 間の SD（[nb] cell 10 `agg(["mean","std","count"])`, count=5）。
- 統計検定は無い（本文と [nb] で確認）。"within 1 standard deviation" という記述的比較のみ。
- 同じ組合せが複数の split の test に重複して現れうる（ランダムシャッフル × 5）。重複数は未確認。
- RBA §7.2: split が 5 なので「split 単位の対応のある差 Δ_s の t 区間」が基本になる。ただし各 split の test は 33 組合せで、平坦化した Pearson なので組合せ単位の分解はできない。

## 12. Ablations
- 内容: (a) 疎マスクの有無（SAMS-VAE vs CPA-VAE）、(b) 推論族（mean-field / correlated の E, z^b）（Fig. 4, Fig. 10, Table 1）、(c) 組合せの符号化（加算 multi-hot vs unique one-hot。grid には含まれるが図では SVAE+ のみ unique）。
- 非加法効果を学習する構成要素を除いた比較の有無: **無い**。SAMS-VAE で非加法性を生む要素はデコーダの非線形性（と softmax 正規化、NB サンプリング後の log 変換）だけである。線形デコーダ版や発現空間での加法予測との体系的な比較は無い。Fig. 9 の 4 例のみが「単独効果の和」との比較である。

## 13. Additive model comparison
- 原著に加法モデルとの比較はあるか: **限定的にある**（C03 スクリーニングの「加法比較は無い」は不正確なので訂正が必要）。Fig. 9（Supplement）で "naive linear model that predicts the sum of each perturbation independently" と SAMS-VAE を、held-out 組合せ 4 例について比較している。
- 結果（図中の値）: CEBPE+CNN1: SAMS-VAE MSE 0.05 vs Linear 0.97 / FOSB+PTPN12: 0.07 vs 0.59 / DUSP9+ETS2: 0.43 vs 0.83 / CBL+PTPN12: 0.10 vs 0.33。
- 制約: (i) 組合せと遺伝子は GEARS で「強い非線形 GI を示す」と同定されたものから選ばれており、加法予測が外れやすい条件に偏っている。(ii) 4 例で、split/seed、単独効果の推定に使った細胞（train のみか全データか）、空間（図の y 軸は log2FC）が未記載。(iii) 定量的な集計（全 test 組合せでの加法 vs SAMS-VAE）は無い。(iv) Fig. 4 の主尺度（ATE-Pearson, IWELBO）では加法モデルを評価していない。
- No-change / mean baseline: 無い。

## 14. Basis of superiority claim（原著が優位性を判断した根拠）
- 多重摂動について: Fig. 4 の棒グラフ（5 split の mean±SD）を目視比較したもの。IWELBO では SAMS-VAE ≈ CPA-VAE > CVAE > SVAE+ の順。ATE-Pearson では SAMS-VAE ≈ CPA-VAE ≈ CVAE ≫ SVAE+（未学習組合せ）。
- SAMS-VAE 固有の優位性（疎性の効果）は、多重摂動ではほぼ主張されていない（CPA-VAE と 1 SD 以内と自ら記述）。主な根拠は「潜在加算による合成機構を持つモデル群が、組合せを新規処理として扱う SVAE+ に勝つ」ことである。
- 非加法性の捕捉は Fig. 9 の 4 例（選択された非線形例）を根拠にしている。
- RBA の観点: 比較対象に「合成機構を持たない手法」（SVAE+）しか無いため、「発現空間での単純な加算」に対する付加価値は Fig. 4 からは判断できない。

## 15. Availability
| 対象 | 公開状況 | URL | 推定サイズ |
|---|---|---|---|
| Code | 公開（CC-BY-NC 4.0）。sweep 設定、評価、集計、図 notebook を含む | https://github.com/insitro/sams-vae | 小 |
| Processed data | 公開: S3（README は「AWS アカウントでのログインが必要」と注記）。元の sc-pert 版は figshare 34027562 | `s3://insitro-research-2023-sams-vae/data/norman.h5ad` | ~1.6 GB |
| Pretrained weights | Fig. 用のベストチェックポイント（f=0.75, n_layers=1 等）を S3 で公開（`4_download_checkpoints.py --precomputed`）。全 f の重みがあるかは未確認 | `s3://insitro-research-2023-sams-vae/norman_ood/checkpoints/` | 未確認 |
| Split files | ファイルとしては無い。`split_seed` から決定的に再生成できる（numpy `default_rng` と sklearn `train_test_split`）。ライブラリ版の違いで結果が変わらないかは未確認 | [code] `data_module.py` | — |
| Reported raw numbers (source data) | (1) [nb] の保存出力（Fig. 4 の全モデル × f の mean/SD/count。§4 の表）。(2) 全 run の metrics CSV（S3）。(3) W&B sweep ID は空欄（`sweep_ids.yaml`） | `s3://insitro-research-2023-sams-vae/norman_ood/norman_ood_results.csv` | 小 |

## 16. Reproducibility assessment（Phase 0時点の見込み）
- 再現の見込み: **中〜高**。コード、設定、データ、集計 notebook、保存済みの集計値がそろっている。
- 主な障害:
  - S3 からの取得に AWS 認証が必要とされている（`--no-sign-request` で取れるかは未確認）。figshare 版で代替できるかは同一性の確認が要る。
  - 学習と評価のパイプラインは wandb sweep + redun 前提（`launch_sweep.py`）。単体の `train.py --config` / `eval.py` でも実行できる（README）が、sweep の展開は自前で行う必要がある。
  - 学習 seed は 1 つのみで、GPU の非決定性による差の大きさは不明。
  - 組合せ数 131 / 132 の不一致は、データで確認する必要がある。
- 必要計算資源の見積り: 未確認（論文・README に GPU 種別・時間の記載が無い）。Fig. 4 左に必要な最小構成は 4 モデル × 5 f × 5 split = 100 run（各 30,000 steps, batch 512, 5,000 遺伝子, MLP 1 層 × 400）。全 grid では SAMS-VAE correlated だけで 5×5×2×3×2 = 300 run。モデルは小さく、L40S 1 枚で十分と思われるが、run あたりの時間は**未確認**。評価は ATE 2,500 粒子 × 全処理（~240 条件）の前向き計算と IWELBO 100 粒子で、評価用 executor は `sweep_agent_batch_large`（中身は非公開、`.redun/redun.ini` には local のみ）。RAM: `X.toarray()` で 111,255 × 5,000 の float テンソル（~2.2 GB, float32 の場合）を作る（`data_module.py` L69）。
- 環境（[code] `env/conda-linux-64.lock`）: Python 3.9.16, PyTorch 2.0.1（CUDA 11.7, cuDNN 8.5）, pytorch-lightning 2.0.2, pyro-ppl 1.8.4, anndata 0.9.1, scanpy 1.9.3, numpy 1.24.3, pandas 2.0.1, scipy 1.10.1, wandb 0.15.2, redun 0.15.0。README は「論文の結果は Linux 環境で生成した」と記載。

## 17. Additive baseline applicability（Phase 0時点の見込み）

### 17.1 潜在空間の加法性と発現空間の加法性（RBA 上の位置づけ）
- SAMS-VAE（と CPA-VAE）は**潜在空間で加法的**である: z = z^b + Σ_t d_t (e_t ⊙ m_t)（式(1)）。組合せ固有のパラメータは無い。
- **発現空間では加法的ではない**: ρ = softmax(f_θ(z))（f_θ は leaky ReLU を持つ MLP）→ NB サンプル → 1e4 正規化 → log2(x+1) → z^b の事前分布で平均、という非線形写像を経るため、ATE_model(A+B) ≠ ATE_model(A) + ATE_model(B) が一般に成り立つ。デコーダが線形であっても、softmax の正規化、log の外側での期待値、z^b についての周辺化によって、発現空間での加算性は保証されない。
- したがって SAMS-VAE の未学習組合せの予測は「単独の潜在効果の和を非線形デコーダで写したもの」である。f=0 では組合せデータを一切見ずにデコーダの形だけで非加法性が決まり、f>0 でも test 組合せに固有の情報は無い（デコーダと単独効果の推定が組合せデータから間接的に影響を受けるだけ）。発現空間の Additive-Single / Additive-Regression との比較は、**「潜在空間での加算 + 非線形デコーダ」が「発現空間での単純な加算」に勝るか**を直接問う設計になる。CVAE も組合せを multi-hot の和で入力するため同じ構造（組合せ固有パラメータなし）である。
- 原著は「加法的合成機構」を明示的な設計目標としており（§3）、RBA の比較は原著の主張（合成機構の有用性）と矛盾するものではない。比較の対象は「デコーダの非線形性による付加価値」である。

### 17.2 適用可能性
- **Additive-Single**: 適用可能と見込む。全 split・全 f で全単独 guide の細胞が train に入る（§7）。予測 = DE_train(A) + DE_train(B)。DE_train(g) は train split の単独 g 細胞と train split の対照細胞から、原著の評価空間（細胞ごとに 1e4 正規化 → log2(x+1) → 平均の差）で計算する。発現平均 ŷ が必要なら ȳ_ctrl,train + Σ を使う。
  - 想定される適用不能条件: 構成 guide の単独細胞がデータに存在しない組合せ（存在の有無は未確認）。
  - f=1.0 は未学習組合せの評価ではない（test 組合せが train にある）。加法モデルは比較できるが、RBA の主対象からは区別する。
- **Additive-Regression**: train 条件 = 対照 + 単独（全 guide）+ train 組合せ（f × N 個）。全単独が train にあるので、すべての test 組合せの x_P は推定可能と見込む。f=0 では多重摂動の学習条件が 0 なので、CV 不能 → λ=0（`experiment_plan.md` §5.2）となり、Additive-Single と（等重み OLS で単独ごとに指示変数がある場合）一致すると予想される（数学的帰結。実装で確認する）。f=0.25 以降は train 組合せが 32 個以上あり、K=5 の CV が可能。
- **細胞レベル / 摂動レベル**: 評価尺度（ATE-Pearson）は摂動 × 遺伝子の平均効果ベクトルしか使わないので、摂動平均の予測で足りる。細胞レベルの予測は不要。

### 17.3 原著尺度の計算可否（加法モデル = 決定的な点予測）
| 原著尺度 | 加法モデルで計算可能か | 理由 / 扱い |
|---|---|---|
| ATE-Pearson（全 5,000 HVG, test 摂動 × 遺伝子を平坦化） | **可能** | 予測 ATE ベクトルを `get_ate_metrics` にそのまま入れられる（[code] `eval.py` L114–123）。DE_data（評価対象）は原著どおり全細胞から計算し、加法予測の学習には使わない（§5.0）。主解析の尺度とする |
| ATE-Pearson top20 / ATE-R² | 可能 | 同じ関数で計算できる。ただし論文の図には無いため副解析扱い |
| test IWELBO / Relative IWELBO | **不可能** | 尤度 p(x\|d) を定義しない決定的予測には定義できない。原著自身も "a marginal likelihood cannot be computed for models that are not fully specified as probabilistic models"（§3.1）と述べている。さらに IWELBO では test 細胞の x をエンコーダに入れて z^b を推論しており、加法モデルにこれに対応する操作は無い |
| Fig. 9 MSE（4 例） | 可能（ただし定義に未確認事項が多い） | 対象組合せが当該 split の test にあるかによる。参考扱い |

- IWELBO を補う案（**追加解析としてのみ。主解析ではない。ユーザー承認が必要**）: 平均を加法予測、分散（NB dispersion）を train から推定した確率的加法モデルを作り、test 細胞の対数尤度を計算する案がある。ただしこれは原著に無いモデル仕様を新たに設けることになり、かつ VAE の IWELBO（下界、エンコーダ使用）と厳密な対数尤度とは比較の意味が異なる。このため RBA の事前登録範囲外と考える。
- 結論: Claim Audit で使える原著尺度は ATE-Pearson のみである。IWELBO 系は「判定不能（加法比較不能: 尺度が定義されない）」として尺度単位で記録することを提案する（`experiment_plan.md` §8.3 には「尺度が定義できない」場合の判定区分が無いため、扱いのユーザー確認が必要）。

### 17.4 不確かさ
- 5 split → `experiment_plan.md` §7.2-2 の split 単位の Δ_s による t 区間（df=4）。各 split の ATE-Pearson は 33 組合せを平坦化した 1 値なので、組合せ単位の bootstrap は Pearson を組合せ単位でリサンプルして再計算する形でのみ可能（副解析）。
- 適用可能条件に限定する場合（単独を欠く組合せがあった場合）は、SAMS-VAE 等も同じ条件集合で Pearson を再計算する必要がある。そのため原著モデルの ATE 予測を摂動単位で保存する必要がある（[code] の `estimate_average_effects_data_module` は摂動 × 遺伝子の AnnData を返すので、保存できる見込み）。

## 18. Unconfirmed items（未確認事項）
1. Norman の組合せ数: 本文 131 vs コードの docstring 132（`data_module.py` L231）。A_B / B_A の重複などが原因か。データ取得後に `guide_identity` で確認する。
2. 全組合せの構成 guide に単独細胞が存在するか（Additive-Single の適用率に直結）。
3. `guide_` one-hot 列の数（105 か）と、NegCtrl が列に含まれるか。
4. S3 `norman.h5ad` と figshare 34027562（sc-pert）の同一性。S3 が匿名で取得できるか。
5. Fig. 9 の "naive linear model" の定義（単独効果を data / model のどちらから取ったか、train のみか、空間、split/seed）と計算コード（[code] に見当たらない）。
6. GPU 種別と run あたりの学習・評価時間（論文・README に記載なし）。評価用 executor `sweep_agent_batch_large` の仕様。
7. 公開チェックポイントの範囲（f=0.75 のみか、全 f・全 split か）。
8. 5 split 間で test 組合せがどの程度重複しているか。
9. 本文 Fig. 4 の値と [nb] 保存出力が同一の run から生成されたか（図の目視では一致する。生成過程の確認は Phase 2 で行う）。
10. HVG 選択（sc-pert）は全細胞（test 組合せを含む）で行われている。モデル学習・加法モデルとも同じ遺伝子集合を使うので比較の公平性は保たれるが、その旨を記録する。

## 19. Notes / candidate related papers / future research candidates
- **C03 スクリーニングからの訂正**:
  - (a) 前処理は GEARS 版ではなく sc-pert（Ji et al. 2021）の Norman 版（111,255 細胞, 5,000 HVG）である。
  - (b) Fig. 9 に限定的な加法比較（4 例）がある。「加法比較なし」ではなく「主尺度での加法比較なし、選択した 4 例のみ定性的に比較」が正確である。
  - (c) ATE-Pearson は摂動 × 遺伝子を平坦化した 1 本の Pearson である。DE_data は split を問わない全細胞から計算する。
  - (d) 評価の test は held-out 組合せの細胞の約 20% のみ（残りは未使用）。
- 平坦化 Pearson は摂動間の効果の大きさの違い（強い摂動ほど寄与が大きい）に支配されやすい。摂動ごとの Pearson との違いは Metric Audit（副解析）の候補である。
- norman-data-efficiency の f=0（組合せ細胞なしで学習し、全組合せの 20% の細胞で評価）も「未学習組合せ」の評価になっている。主対象（norman-ood）とは別の評価単位として扱うかは要判断。
- 関連: CPA（01, コホート内）は潜在加算の祖型である。CPA-VAE は本論文内の再定義であり、CPA 本体ではない。
- 将来の研究候補（記録のみ）: 「潜在空間加法 + 非線形デコーダ」型モデル群（CPA, SAMS-VAE, biolord 等）が、発現空間の加法モデルに対してどこで付加価値を持つかを横断的に整理する。

## 20. Sources consulted
- arXiv:2311.02794v2 PDF（https://arxiv.org/pdf/2311.02794, 2026-12-10 取得, `pdftotext` で抽出, p.9 と p.18–19 を画像で目視確認）。arXiv abs ページ（submission history, comments, DOI）。
- NeurIPS proceedings: https://proceedings.neurips.cc/paper_files/paper/2023/hash/0001ca33ba34ce0351e4612b744b3936-Abstract.html （DOI 10.52202/075280-0001）; Paper-Conference.pdf（8 pp.）; Supplemental-Conference.pdf（7 pp.）。
- GitHub insitro/sams-vae @ 10d781c（`git clone --depth 1`, 実行していない）: `README.md`, `LICENSE`, `train.py`, `eval.py`, `launch_sweep.py`, `.redun/redun.ini`, `env/environment-linux.yml`, `env/conda-linux-64.lock`, `sams_vae/data/norman/{README.md,download.py,data_module.py}`, `sams_vae/analysis/average_treatment_effects.py`, `sams_vae/models/sams_vae/{model.py,predictor.py}`, `sams_vae/models/utils/predictor.py`, `paper/experiments/norman_ood/{README.md, configs/*.yaml, 2_launch_sweep_evals.py, 3_aggregate_results.py, 4_download_checkpoints.py, figures.ipynb（保存出力を JSON から読み出し）, sweep_ids.yaml}`, `tests/data/norman/test_data_module.py`。
- theislab/sc-pert `datasets/Norman_2019.ipynb`（raw.githubusercontent.com, 保存出力を参照）。
- RBA 内部: `docs/literature/candidates/C03_screening_others.md`, `docs/literature/02_GEARS.md`, `docs/experiment_plan.md` v0.2。
