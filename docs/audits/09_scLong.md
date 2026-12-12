# 09 scLong — Phase 2/3 監査報告

作成: 2026-12-10、更新: 2026-12-12（GPU 見積もりの実測値とユーザー判断を反映） / 担当: 論文別サブエージェント / Notebook: `notebooks/09_scLong.ipynb`（実行済み）/ 結果: `results/09_scLong/`
文献監査: `docs/literature/09_scLong.md`。**scLong 本体の再現学習は、ユーザー判断（2026-12-12）により実施しない**。実測の見積もりは 1 run（16 epoch）約 173 GPU h、5 run で約 860 GPU h。

## 1. 概要と状態

| 項目 | 状態 |
|---|---|
| 環境 `rba-sclong` | **実行済み**（作成・import 確認） |
| データ・重みの取得 | **実行済み**（著者 SharePoint から匿名で取得。ログインは要求されなかった） |
| 分割の再生成（seed 1–5） | **実行済み**（同梱 fork の公式コード） |
| 原著の分割・評価キーの特定 | **実行済み**: split seed 1、`mse_top20_de_non_dropout` / `pearson_delta_top20_de_non_dropout`（§4, §5） |
| No-Change の再計算 | **実行済み**（Seen 0/2・1/2・2/2 の MSE が報告値と一致。Seen 0/1 は一致しない） |
| Additive-Single / Additive-Regression | **実行済み**（CPU、原著の評価関数を使用） |
| GPU タイミング試験（batch 16、VRAM 計測） | **実行済み**（rc=0、2026-12-10T17:07Z、ログ `/data/rba/logs/09_scLong/timing_bs16.log`） |
| scLong 本体の再現学習（5 run） | **実施せず**（ユーザー判断 2026-12-12、§5） |
| 原著の比較手法（GEARS, scGPT, scFoundation, Geneformer, UCE） | **未実行**。原著の報告値（5 run の個別値つき）を参照する |
| Claim Audit | **暫定版として確定**: Seen 0/2, 1/2, 0/1 は「判定不能（加法比較不能）」。Seen 2/2 は「判定不能（再現未完了）」。報告値参照比較は副次として記録 |

## 2. 環境
- `envs/09_scLong.yml` → `envs/09_scLong.lock.yml`。Python 3.9.19、torch 2.3.1+cu118、torch-geometric 2.5.3、scanpy 1.10.1、anndata 0.10.8、numpy 1.26.4、pandas 2.2.1、scipy 1.11.4、cell-gears 0.1.2、einops 0.8.0、local-attention 1.9.1、dcor 0.6、statsmodels 0.14.2、scikit-learn 1.5.0。版は原著 `sclong.yml` と同じ。
- 原著からの差: torch は conda の pytorch-cuda 11.8 版ではなく、同じ版・同じ CUDA の pip wheel（cu118）で入れた。jax、scvi-tools など、摂動タスクが import しないパッケージは入れていない。追加したのは openpyxl、pytest、ipykernel。
- 摂動タスクのコードは cell-gears パッケージではなく、同梱の fork `GEARS/gears_reduce` を使う（`version.py` は 0.0.2 と表示）。fork は **GO フィルタを行わない**（`load(exclude_pert=set())`）。

## 3. データ
| 対象 | 取得元 | md5 | サイズ |
|---|---|---|---|
| Norman `perturb_processed.h5ad` | GEARS dataverse file 6154020（fork の `load('norman')` と同じ URL。共有 raw） | 0b7f5cd203a27ff6e54c242213885ccc | 2.23 GB |
| scLong ckpt `gocont_4096_48m_pretrain_1b_mix_2024-02-05_16-23-37.pth` | 著者 SharePoint（匿名ゲストリンク） | 4718da84134abf53da3659a1f23ea651 | 12.1 GB |
| hyperparam `gocont_4096_48m_pretrain_1b_mix.pkl`、`selected_genes_27k.txt`、`selected_gene2vec_27k.npy` | 同上 | provenance.tsv | 8.5 MB / 0.4 MB / 44.6 MB |
| `gears_data/norman/go.csv`（fork の GO グラフ） | 同上 | bb1a57d4… | 20.2 MB（689,021 行。GEARS dataverse 版の 673,900 行とは別物） |
| `results/norman_mse_pod_pearson.pkl`（Fig. 2b の 5 run 個別値） | 同上 | 5925d399… | 3 KB |
| Source Data（MOESM4 と同等） | 同上 | 9f8140f2… | 0.55 MB |

- 全項目は `results/09_scLong/provenance.tsv` に記録した。Norman は `/data/rba/processed/09_scLong/data/norman/` に symlink を置き、分割と `data_pyg/` はこのディレクトリに作った。
- 前処理は原著どおり（GEARS の前処理済みデータをそのまま使う）。91,205 細胞 × 5,045 遺伝子、284 条件、X は非整数の log 正規化値。
- PyG の細胞グラフキャッシュ（`cell_graphs.pkl`、md5 b24363c5…）は公式の `PertData.load` で作った。対照細胞の対応付けは原著では seed 未固定の `np.random` だが、RBA では `np.random.seed(0)` で固定した（逸脱）。

## 4. 分割
- fork の `PertData.prepare_split(split='simulation', seed, train_gene_set_size=0.75)` で seed 1–5 を再生成した（`results/09_scLong/splits/seed*.json`、`split_summary.tsv`、分割 pkl の md5 は `baselines/meta*.json`）。
- **原著の分割は seed 1 と判断した。** No-Change（対照平均）を原著評価関数 `non_dropout_analysis` の `mse_top20_de_non_dropout` で計算すると、SI Table 1 と次のように一致する。seed 2–5 では一致しない。
  | | Seen 0/2 | Seen 1/2 | Seen 2/2 | Seen 0/1 |
  |---|---|---|---|---|
  | 報告（SI Table 1） | 0.503 | 0.689 | 0.604 | 0.912 |
  | 再計算（seed 1） | 0.503 | 0.689 | 0.604 | **0.301** |
  | 再計算（`mse_de` キー、seed 1） | 0.374 | 0.537 | 0.589 | 0.267 |
  
  - Seen 0/1 の不一致は原因不明（未確認）。`A+ctrl` と `ctrl+A` の向き別や中央値でも 0.9 付近にはならない。
  - したがって「5 independent runs」は同じ split seed 1 で、学習の非決定性だけが変わったものと考えられる。scLong の run 間 SD は Seen 1/2 Pearson で 0.0005 と極めて小さく、この解釈と整合する。
- seed 1 の test サブグループ（GEARS の定義）: Seen 0/2 9、Seen 1/2 52、Seen 2/2 18、Seen 0/1 37 条件（train 138 / val 30 / test 116 条件）。この構成は cell-gears 0.0.2 系の分割（03 AttentionPert / scGenePT の 9/52/18）と同じで、Phase 1 の cell-gears 0.1.2 + GO フィルタ版（9/43/19/36）とは異なる。
- 細胞数: 論文は train 58,134 / val 6,792 / test 26,279。再生成した seed 1 は train 51,283（対照 7,353 を含む）/ val 8,024 / test 31,898 で、**一致しない**（未確認。条件構成は No-Change の一致から seed 1 と判断した）。
- validation の使い方: 各 epoch の後で val の `mse_de` が最小のモデルを保存し、test はそのモデルで評価する（`gears_ddp.py` `train()`）。用途は**モデル選択のみ**。
- 原著の定義と実際の学習データでの観測（seed 1）: GEARS 定義の Seen 2/2 18 条件のうち 4 条件は、構成遺伝子の単独摂動が第 2 段階で validation に移っており、train には現れない。train のみで加法モデルを適用できるのは 14 条件。

## 5. 原著再現
- 評価キーの特定: Fig. 2b / SI Table 1 の MSE は `mse_top20_de_non_dropout`（No-Change の一致による）。Pearson は論文式(6) の delta 版で、同じ遺伝子集合の `pearson_delta_top20_de_non_dropout` と判断した。ただし No-Change の Pearson は数値誤差のみで約 0 になるため、値の一致による確認はできない。論文の DE 定義（"highest variance"）とコードは異なる。
- 区分（§6.2）: No-Change は「非公開部分の独自再実装（決定論的）+ 原著評価コード」。**scLong 本体は「原著の報告値を参照した比較」のみ**（本学習はユーザー判断で実施せず）。原著の比較手法は「原著の報告値を参照した比較」。
- 再現を実行する場合の設定（未実行。記録のため残す。`scripts/papers/09_scLong/run_rep.sh`）: README の設定（hidden 1024、frozen backbone、lr 1e-3、16 epochs、batch 16、`-record_pred`）を使う。単一 GPU（torchrun nproc=1）で accumulation 32 とし、loss に 0.25 を掛けて、4 GPU DDP の勾配平均と実効 batch 512 に合わせる。この改変は `RBA_LOSS_SCALE` の patch で、diff は `scripts/papers/09_scLong/gears_ddp_rba.patch`。逸脱として記録した。
- GPU タイミング試験（`timing_test.py`、L40S 1 枚、batch 16 = 原著の per-GPU batch、40 step、DDP ラッパーなし）の実測値（`RBA_TIMING`）:
  | 項目 | 値 |
  |---|---|
  | 学習 1 step（batch 16）中央値 | 10.15 s |
  | 評価 1 step（batch 16）中央値 | 10.14 s |
  | ピーク VRAM | 25.0 GB（48 GB に収まる。batch 変更・混合精度は不要） |
  | ピーク RAM（RSS） | 18.9 GB |
  | パラメータ数 | 学習対象 34.3M / 全体 1.04B（backbone は凍結） |
  | 1 epoch（train 51,283 + val 8,024 細胞） | 約 627 分 |
  | 1 run（16 epoch + test 31,898 細胞） | **約 173 GPU h** |
  | 5 run | **約 860 GPU h** |
  | ckpt | 12.1 GB |
  
  律速は凍結した 1B backbone の forward（入力 27,874 トークン）。原著は 4 GPU で実行しており、1 GPU ではその約 4 倍の時間がかかる。
- **ユーザー判断（2026-12-12、統括エージェント経由）: scLong の本学習は 1 run も含めて実施しない。** このため scLong の再現値はなく、原著の数値は報告値としてのみ扱う。

報告値（scLong、mean±SD、n=5）: Seen 0/2 0.170±0.003 / 0.894±0.005、Seen 1/2 0.204±0.005 / 0.834±0.001、Seen 2/2 0.123±0.012 / 0.884±0.008、Seen 0/1 0.167±0.002 / 0.625±0.006（MSE / Pearson）。再現値: なし（本学習を実施しないため）。

## 6. Baseline Audit
- 加法モデルは `scripts/rba_additive.py`（set mode）で実装した。`A+ctrl` と `ctrl+A` は細胞数で重み付けしてプールした（GEARS 入力は順序を区別しないため）。予測は、原著手法と同じ入力対照細胞の平均（`cell_graphs.pkl`）に加法シフトを足したもので、原著の評価関数で評価した（`split_and_baselines.py --pairing`）。λ は train 内の CV で選び、全 seed・両情報範囲で 0.1 になった。デザイン行列はフルランク（train 71/71、train+val 79/79）。
- 適用率（seed 1）: Seen 2/2 は train で 14/18（78%）、train+val で 18/18。Seen 0/2・1/2・0/1 は両情報範囲とも 0 件（Additive-Single・Additive-Regression とも）。
- 原著尺度での値（seed 1、Seen 2/2）:
  | 手法 | 条件数 | MSE | Pearson | 出典 |
  |---|---|---|---|---|
  | scLong | 18 | 0.123 ± 0.012 | 0.884 ± 0.008 | 報告値 |
  | GEARS / scGPT / scFoundation | 18 | 0.130 / 0.126 / **0.119** | 0.855 / 0.877 / 0.809 | 報告値 |
  | ALM（原著の加法モデル） | 18 | 0.135 | 0.846 | 報告値（定義不明） |
  | Additive-Single（train+val） | 18 | 0.069 | 0.964 | RBA |
  | Additive-Regression（train+val） | 18 | 0.044 | 0.968 | RBA |
  | Additive-Single（train、主解析） | 14 | 0.058 | 0.964 | RBA（部分集合。18 条件の値と直接比較しない） |
  | Additive-Regression（train、主解析） | 14 | 0.028 | 0.967 | RBA（同上） |
- 図: `results/09_scLong/figures/fig2b_reported_plus_additive.{png,svg}`（Fig. 2b の報告値に train+val の加法モデルを追加）。表: `seen22_reported_vs_additive.tsv`。
- 報告値参照比較（§6.4、副次）: 18 条件・train+val では、加法モデル 2 種とも scLong と全比較手法の報告値を MSE・Pearson の両方で点推定上回る（順位逆転、点推定）。ただし train+val は scLong が validation をモデル選択にしか使っていないことと比べて情報量が多い（感度解析扱い）。不確かさ: 加法モデルは決定論的で、条件 bootstrap の CI は Notebook §11 に記載した。scLong との対応のある差は、条件別の予測（再現実行）がないと計算できず、本学習を実施しないため計算しない。
- 原著の ALM（Seen 2/2 0.135 / 0.846）は RBA の Additive-Single（0.069 / 0.964）と大きく異なる。ALM の定義・学習データは不明なので、RBA の加法モデルを ALM の代替とは扱わない。
- seed 2–5（副次、原著は使っていない）でも Seen 2/2 の加法モデルは MSE 0.03–0.10、Pearson 0.96–0.98（`baselines/summary_runpairing.tsv`）。

## 7. 暫定 Claim Audit（2026-12-12 確定）
| 主張 | 尺度 | サブグループ | 加法モデル | 判定（暫定） |
|---|---|---|---|---|
| C1「大半のケースで全 baseline を上回る」 | MSE, Pearson | Seen 2/2 | Single / Regression | **判定不能（再現未完了: 提案手法の再現値なし、ユーザー判断により本学習を実施せず）** |
| C1 | MSE, Pearson | Seen 0/2, 1/2, 0/1 | Single / Regression | 判定不能（加法比較不能、適用 0 件） |
| C2「Seen 0/1・0/2 で特に改善」 | MSE, Pearson | Seen 0/1, 0/2 | Single / Regression | 判定不能（加法比較不能） |
| C3「加法モデルを全尺度で一貫して上回る」 | MSE, Pearson | Seen 2/2 | Single / Regression | **判定不能（再現未完了: 提案手法の再現値なし、ユーザー判断により本学習を実施せず）** |
| C3 | MSE, Pearson | Seen 0/2, 1/2, 0/1 | Single / Regression | 判定不能（加法比較不能。原著 ALM のこれらの区分での定義は不明） |

副次（報告値参照比較、§6.4。主判定ではない）: Seen 2/2 の全 18 条件で、train+val の加法モデル 2 種（Single 0.069 / 0.964、Regression 0.044 / 0.968）は、scLong の報告値（0.123 / 0.884）と全比較手法の報告値を MSE・Pearson の両方で点推定上回る（順位逆転、点推定、不確かさは評価していない）。train+val は感度解析の情報範囲で、scLong と対応のある比較ではない。

## 8. 問題と対応・未確認事項・ユーザー判断事項
- 問題と対応:
  1. fork の `prepare_split` は `condition` を str 型に変換すると pandas 2.2 で落ちる。原著どおり categorical のまま使って回避した（コード変更なし）。
  2. 原著評価関数の補助統計（std / quantile）は 1 条件 1 行の入力でゼロ除算になる。条件平均を変えない ±1e-6 の 2 行入力で回避した。使う指標の値には影響しない。
  3. README は `--scfm_gene2vec_file` を指定しておらず、既定値が著者環境のパスになっている。SharePoint 版のファイルを指定した。
- 未確認: No-Change Seen 0/1 の不一致、論文に記載された細胞数との不一致、ALM の定義（特に未見遺伝子を含む区分）、Pearson キーの確定（値での確認は不可）、GPU 上の VRAM と所要時間。
- 未確認事項のうち「GPU 上の VRAM と所要時間」は実測済み（§5）。
- ユーザー判断（記録）: 2026-12-12、scLong の本学習は 1 run も含めて実施しない（見積もり 1 run 約 173 GPU h、5 run 約 860 GPU h）。Seen 2/2 の Claim Audit は「判定不能（再現未完了）」として確定し、報告値参照比較は副次として残す。統括エージェント経由で伝達された。

## 9. 次の作業
- 本論文の Phase 2/3 はこれで完了（state = Baseline Audit完了）。scLong の本学習は実施しない（ユーザー判断）。
- 将来、GPU 資源の方針が変わった場合の手順は残してある: `scripts/papers/09_scLong/run_rep.sh <k>` を gpu_run 経由で実行 → `eval_preds.py <k>` → Notebook 再実行（Seen 2/2 の train 14 条件で対応付き条件 bootstrap）。
- Phase 4（Metric Audit）の候補: No-Change Seen 0/1 の不一致と、ALM の定義の確認。
