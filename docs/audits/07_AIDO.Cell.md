# 07 AIDO.Cell — Phase 2/3 監査報告（原著再現 + Baseline Audit + 暫定 Claim Audit）

> 作成: 07 担当サブエージェント / 2026-12-10 / 計画: `docs/experiment_plan.md` v0.3 / 文献監査: `docs/literature/07_AIDO.Cell.md`
> Notebook: `notebooks/07_AIDO.Cell.ipynb`（CPU 部分は実行済み、GPU 結果は未着のため該当セルは「pending」を出力）
> 結果: `results/07_AIDO.Cell/` / 補助コード: `scripts/papers/07_AIDO.Cell/` / fork への差分: `scripts/papers/07_AIDO.Cell/scfoundation_gears_fork.diff`

## 1. 概要と状態

| 項目 | 状態 |
|---|---|
| 対象 | Table 4（Norman、MSE on DEGs、列 1 Unseen / 0/2 / 1/2 / 2/2 Unseen、GEARS・scFoundation(100M)+GEARS・AIDO.Cell(100M)+GEARS） |
| 環境・データ・分割 | **実行済み**（分割は scFoundation の公表構成と一致） |
| Additive-Single / Additive-Regression | **実行済み**（CPU。原著評価関数に差し込み済み） |
| GEARS baseline（Table 4 の Baseline 行） | **実行済み**（2026-12-10 17:51–20:02 UTC、rc=0）。1 Unseen は報告値と一致したが、組合せ 3 列は報告値より 29–75% 大きい（§5.2） |
| AIDO.Cell(100M)+GEARS（独自再実装） | **heavy gate で待機中**（了承済み 1 設定、`gpu_run_heavy.sh`、17:21 から HEAVY_WAIT）。見積もり 33.2 GPU 時間（smoke 実測）。4 設定スイープは行わない（統括決定） |
| scFoundation(100M)+GEARS | **報告値のみ**（統括決定: 05 の実行結果は環境と対照細胞割り当てが異なり条件が同一でないため再利用しない。07 での実行は GPU 混雑の解消後に判断） |
| 暫定 Claim Audit | **未実行**（AIDO.Cell+GEARS の再現値がまだない）。加法モデル側の数値は出ている |

状態: `原著再現実行中`（GEARS baseline 完了、AIDO.Cell+GEARS は heavy gate で待機中。小規模テスト `bench_aido`・`smoke_aido`・`smoke_gears` はすべて rc=0 で完了）。

## 2. 環境

`envs/07_AIDO.Cell.yml` → `rba-aido-cell`（lock: `envs/07_AIDO.Cell.lock.yml`）。Python 3.10、torch 2.6.0+cu124、flash-attn 2.7.4.post1、torch_geometric 2.6.1、transformers 4.46.3、scanpy 1.10.4、numpy 1.26。

- AIDO.Cell 側は ModelGenerator（commit bda6f2d）の Dockerfile と pyproject に合わせた（torch 2.6.0 / CUDA 12.4 / flash_attn 2.7.4.post1 / PyG 2.6.1）。
- scFoundation GEARS fork（biomap-research/scFoundation 397631c、`GEARS/`）は依存をピン留めしていない（"Install PyG, and then do pip install cell-gears"）。fork 同梱のローカル `gears/` パッケージ（version.py = 0.0.2 + 改変）を使い、PyPI の cell-gears はインストールしていない。
- 論文 Table 4 を作った実行環境は記載がない（未確認）。05 scFoundation は torch 2.1.2 / PyG 2.3.1 / scanpy 1.9.1 を選んでおり、07 とは版が異なる。
- scFoundation の maeautobin 経路は `local_attention` が無いため、現状の 07 環境では import できない（07 で scFoundation+GEARS を実行する場合は追加が必要）。

## 3. データ

| 項目 | 値 |
|---|---|
| Norman（scFoundation 処理版） | figshare 24049200 v3 file 44477939（共有 raw `/data/rba/raw/scfoundation/figshare/`、05 が取得）。zip md5 `f9c76065…`（figshare の computed_md5 と一致）。h5ad md5 `41c011cb…` |
| GO グラフ | `go.csv.zip`（scFoundation README の Dropbox URL、匿名取得）→ `/data/rba/raw/scfoundation_go/`、md5 `4b5286c5…` |
| AIDO.Cell 重み | HF `genbio-ai/GB.Cell-100M`（AIDO.Cell-100M の改名）rev a983b38、`model.safetensors` 399,481,732 B、sha256 `4602f099…` |
| 詳細 | `results/07_AIDO.Cell/provenance.tsv` |

前処理の照合（Notebook §6）:
- 84,986 細胞 × 19,264 遺伝子、float32 CSR。値は log1p 正規化値（最大 6.55、`expm1` の行和はおよそ 9,300。元の全遺伝子で 1e4 に正規化した後で 19,264 遺伝子に絞ったためと考えられる）。`obs.total_count` は生の総カウント（中央値 12,310）。
- 遺伝子順序は AIDO.Cell の語彙 `OS_scRNA_gene_index.19264.tsv` と完全一致（欠損遺伝子なし。attention mask はすべて 1）。
- 対照細胞 7,275、条件 227（ctrl 1、単独 101、2 遺伝子組合せ 125）。
- fork の `new_data_process()` が再計算する top-20 DE 遺伝子は、figshare h5ad の `uns['rank_genes_groups_cov_all']` と 226/226 条件で順序まで一致した。
- **AIDO.Cell への入力（仮定）**: h5ad に生カウントが無いため、`expm1(X)` に GB.Cell の公式前処理（`gb_cell/utils/preprocessing.py`: log1p(c/Σc·1e4)、深度トークン 2 個 = max(log10(total), 5)、上限 20、bf16）を適用した。正規化はスケールに依存しないので、CP10k 化された細胞に公式前処理をかけたのと同じになる。深度トークンには fork が付加する `total_count` を使った。最大でも 50,257（log10 = 4.7）なので、公式コードの下限 5 によりすべての細胞で 5 になる。

## 4. 分割

- scFoundation の `train.py` は、データディレクトリが無い初回実行では `load()` に失敗して `new_data_process()`（GO フィルタなし）を通る。2 回目以降は `load()`（GO フィルタあり。`gene2go.pkl` に無い IER5L を含む `IER5L+ctrl`, `LYL1+IER5L` を除外）を通る。
  両方の経路を fork の `DataSplitter` で seed 1–5 について再現した（`scripts/papers/07_AIDO.Cell/split_probe.py`）。**GO フィルタありの seed 1 は test = combo_seen0 10 / combo_seen1 60 / combo_seen2 14 / unseen_single 25 となり、scFoundation `Plot.ipynb` cell 5 の値と一致した。** GO フィルタなしでは 10/55/15/26 となり一致しない。したがって原著の数値は `load()` 経路で作られたと判断し、RBA の全実行もこの経路を使う（`prep_data.py` で初回処理を済ませてある）。
- AIDO.Cell 論文は分割を記載していない。"followed the same perturbation formulation to scFoundation" に基づき、scFoundation の設定（simulation、train_gene_set_size 0.75、seed 1）を採用した（**仮定**）。
- seed 1 の構成（GO フィルタ後 84,143 細胞・225 条件）: train 99 条件・45,359 細胞（対照を含む）/ val 17 条件・5,301 細胞 / test 109 条件・33,483 細胞（`results/07_AIDO.Cell/split_seed1.json`）。
- **validation の使われ方**: 毎 epoch の val top-20 DE MSE が最小のモデルを best model として選ぶ。用途はモデル選択だけで、学習データには加えない（fork `gears/gears.py` `train()`）。AIDO.Cell 論文も "the best validation score over differentially expressed genes" と記載している（§3.4）。
- **原著定義と実際の観測の違い**（`observed_status.tsv`）: combo_seen2（14 条件）のうち 5 条件（FOSB+CEBPE, FOSB+IKZF3, FOSB+OSR2, FOSB+UBASH3B, TBX3+TBX2）は、片方の単独摂動が第 2 段階の分割で val に入っており、train には無い。
- **Table 4 の列とサブグループの対応（未確認、RBA の解釈）**: 1 Unseen = unseen_single、0/2 Unseen = combo_seen2、1/2 Unseen = combo_seen1、2/2 Unseen = combo_seen0。根拠は次の 3 点。
  (i) AIDO.Cell は scFoundation の定式化に従ったと書いている。scFoundation は 2 遺伝子の test を "0/2, 1/2, 2/2 unseen" と表記し、分子は unseen 遺伝子の数である（05 文献監査 §7、SI Note 5）。
  (ii) Table 4 の 3 手法すべてで 0/2 Unseen の MSE が最小であり、GEARS 系で seen2 が最も易しいことと整合する。
  (iii) "1 Unseen" は 1 遺伝子摂動の unseen 条件と読むのが自然である。
- 制御細胞の割り当て: 原著コードは `np.random.randint` を seed なしで呼ぶ。RBA は `np.random.seed(0)` を設定し、07 の全実行で同じ `cell_graphs.pkl` を共有する。

## 5. 原著再現

### 5.1 実装の区分（§6.2）
| 行 | 区分 | 内容 |
|---|---|---|
| Baseline (GEARS) | 公式実装の最小限の修正による再現（予定） | scFoundation fork の `run_singlecell_norman.sh` の設定（epochs 20, batch 10, hidden 128, lr 1e-3（既定値）, seed 1）。修正は test 結果を pickle に保存する処理の追加だけで、学習には影響しない |
| scFoundation(100M)+GEARS | 原著の報告値を参照した比較（当面）。05 の結果は再利用しない | fork の `run_singlecell_maeautobin-0.1B-res0-norman.sh`（epochs 15, batch 6×accum 5, hidden 512, lr 0.01, frozen） |
| AIDO.Cell(100M)+GEARS | **非公開部分の独自再実装** | 下記 |

AIDO.Cell+GEARS の再実装（`/data/rba/cache/07_AIDO.Cell/work/GEARS/modules/aido_cell.py`、差分は `.diff`）:
- 論文の記述 "AIDO.Cell ... provides a latent representation for each gene in the cell. This representation is used to parameterize the nodes of GEARs" と "same perturbation formulation to scFoundation" に従い、fork の `MAEAutobinencoder`（scFoundation decoder の 19,264×512 の gene context embedding）を、**凍結した GB.Cell-100M の最終層隠れ状態（19,264×640、深度トークン 2 個は除く）**で置き換えた（`model_type='aidocell'`）。
- GEARS の hidden_size は 640 とした。fork が hidden_size = FM の出力次元を要求する設計をそのまま踏襲した。
- mode は v1（位置埋め込み `emb_pos` を使う。scFoundation のスクリプトと同じ）。
- HP: 論文は batch {30, 60} × lr {1e-2, 1e-3} から val DE スコアで選んだと記載している。RBA は batch 30 を scFoundation と同じ 6×累積 5 で実現した（60 は 6×10 の予定）。epoch 数は記載がないので 15（scFoundation と同じ）と仮定した。
- **逸脱（計算量削減）**: fork は毎 epoch に train 全体を評価するが、その結果は表示されるだけでモデル選択に使われない。AIDO.Cell の実行ではこの評価を省略した（`RBA_SKIP_TRAIN_EVAL=1`）。省略した分の torch RNG 消費（DataLoader の base seed と sampler の permutation）は再現してあるので、以降の epoch のシャッフル順は省略しない場合と同じになる。
- 小規模テストで確認する予定の事項（`bench_aido.py`）: 公式前処理との一致、forward の決定性、1 細胞あたりの時間と VRAM。

### 5.2 報告値 vs 再現値
| 手法 | 1 Unseen | 0/2 Unseen | 1/2 Unseen | 2/2 Unseen | 出典 |
|---|---|---|---|---|---|
| AIDO.Cell(100M)+GEARS 報告値 | 0.187 | 0.118 | 0.201 | 0.232 | Table 4 |
| scFoundation(100M)+GEARS 報告値 | 0.189 | 0.129 | 0.192 | 0.216 | Table 4 |
| GEARS 報告値 | 0.222 | 0.158 | 0.245 | 0.24 | Table 4 |
| **GEARS 再現値**（RBA、seed 1、1 実行） | **0.226** | **0.276** | **0.317** | **0.332** | `results/07_AIDO.Cell/repro.tsv` |
| GEARS 相対差（再現 − 報告）/報告 | +1.8% | +75.0% | +29.4% | +38.3% | 5/10/20% の閾値: 1 Unseen のみ 5% 以内、他はいずれも 20% 超 |
| scFoundation+GEARS 再現値 | – | – | – | – | 実行しない（当面は報告値のみ） |
| AIDO.Cell+GEARS 再現値 | 未着 | 未着 | 未着 | 未着 | heavy gate で待機中 |

原著に反復・SD の報告はない（単一値）。再現も 1 split × 1 実行。

GEARS baseline の実行内容（`/data/rba/logs/07_AIDO.Cell/gears_baseline_seed1.log`、出力 `/data/rba/runs/07_AIDO.Cell/gears_baseline_seed1/`）:
- 設定は fork の `run_singlecell_norman.sh` と同じ（epochs 20, batch 10, test batch 32, hidden 128, lr 1e-3（`train.py` の既定値）, seed 1, simulation split）。所要時間は 2.2 GPU 時間。
- val top-20 DE MSE は epoch 4 で最小（0.2235）となり、そのモデルを best とした。以降は StepLR（γ=0.5/epoch）で学習率がほぼ 0 になり、0.2240 で横ばいだった。
- test 全体の top-20 DE MSE は 0.2923。
- **所見**: 単独摂動の unseen（1 Unseen）は報告値とほぼ一致した（0.226 vs 0.222）。一方、組合せの 3 列はいずれも報告値より大きかった。報告値は 0/2 < 1/2 ≈ 2/2 という差のある並びだが、再現値では差が小さくなった（0.276 / 0.317 / 0.332）。
- 原因は未確認。候補は次のとおり。(a) 対照細胞の割り当て乱数（原著は seed なし）。(b) 学習乱数。単一実行なので、学習乱数による変動の大きさは分からない。(c) AIDO.Cell 著者が実行した GEARS の設定・版の違い。"used the same hyperparameters referenced in the paper" とだけあり、詳細は未確認。(d) 列とサブグループの対応の誤り（§4）。ただし、ほかの対応づけでも組合せ 3 列の値の大小関係は報告値と合わない。
- 05 scFoundation の文献監査によれば、scFoundation `Plot.ipynb` の保存出力では GEARS baseline の test 全体の mse_de が 0.2335 である。RBA は 0.2923 で、これより大きい（参考比較。scFoundation 論文はサブグループ別の数値を保存出力に残していない）。
- 判定: GEARS 行は「実行したが数値は再現できなかった（組合せ 3 列）」。1 Unseen は 5% 以内で再現した。

### 5.3 GPU 所要時間の見積もり（未実測。FLOP からの概算）
**実測（bench_aido, 2026-12-10 16:50）**: 前処理は公式 `preprocess_counts` と完全一致（最大差 0.0）。深度トークンは全細胞で 5。forward は決定的。
AIDO.Cell forward は 0.136 秒/細胞（micro-batch 6、VRAM 11.5 GB）、0.142 秒/細胞（micro-batch 12、22.8 GB）。
→ 1 epoch の AIDO forward だけで約 115 分。本番 1 設定は 15 epoch で約 28.7 時間、test で約 1.3 時間、**合計 30 GPU 時間以上**（GEARS 部分の時間は smoke_aido で測る）。以下の FLOP 概算はこの実測で置き換えられる。
**実測（smoke, 17:15–17:20）**: AIDO.Cell+GEARS は 1 step（6 細胞、GEARS 部分を含む）0.918 秒、評価 1 batch 0.811 秒、VRAM 13.8 GB、RSS 32 GB、チェックポイント約 0.74 GB。1 epoch（train 評価を省略）127.6 分、test 75.4 分で、**本番 1 設定は 33.2 GPU 時間**（了承条件の 45 時間以下 → `submit_after_smoke.sh` が 17:21 に heavy で投入）。GEARS baseline は 1 epoch 4.7 分、VRAM 2.5 GB（実績 2.2 時間）。
- AIDO.Cell-100M の forward は 1 細胞あたり 19,266 トークン × 18 層で、およそ 20 TFLOP と見積もった（dense attention が支配的）。L40S の bf16 では 0.1–0.2 秒/細胞と見込む。
- 1 epoch（train 45,359 細胞 + val 5,301 細胞、train 評価は省略）で 1.4–2.8 時間、15 epoch と test（33,483 細胞）で **1 設定あたり約 22–44 GPU 時間、4 設定のスイープで約 90–180 GPU 時間**。
- 埋め込みのキャッシュも検討したが採用しなかった。対照細胞 7,275 個 × 19,264 × 640 × bf16 で約 179 GB になり、RAM の上限を超える。ディスク（実測 125–150 MB/s）から毎 epoch 約 1.2 TB を読むのも非現実的である。
- GEARS baseline（19,264 遺伝子、batch 10、20 epoch）は未実測。数時間程度と見込む。
- 正確な値は `smoke_aido` / `smoke_gears` の完了後に status.json の `gpu_estimate` に書く。

## 6. Baseline Audit（加法モデル、実行済み）

実装: `scripts/rba_additive.py`（共通関数、無変更）、`scripts/papers/07_AIDO.Cell/run_additive.py`、`baseline_audit.py`。
- 発現空間: fork が評価する空間（log1p 正規化値、19,264 遺伝子）。`mode="set"`。fork の GEARS は摂動の順序を区別せず、本データの単独ラベルも 1 方向ずつしかない。
- 評価: fork の `inference.compute_metrics` に、条件ごとの平均予測 1 行を差し込んだ。fork の `mse_de` は「細胞平均の予測」と「細胞平均の真値」を top-20 DE 遺伝子上で比べる MSE なので、加法予測をそのまま入れても同じ定義になる。DE 遺伝子は fork と同じく全データから計算されたもので、評価対象遺伝子の選択にだけ使い、予測には使っていない。
- リーク防止: `assert_disjoint(train 条件, test 条件)` を通過。test の発現値はフィットにも λ 選択にも使っていない。

### 6.1 適用率（`applicability_summary.tsv`）
| サブグループ（列） | n_test | Single（train） | Regression（train） | Single / Regression（train+val） |
|---|---|---|---|---|
| combo_seen2（0/2 Unseen） | 14 | 9 (64%) | 9 (64%) | 14 / 14 (100%) |
| combo_seen1（1/2 Unseen） | 60 | 0 | 0 | 0 / 0 |
| combo_seen0（2/2 Unseen） | 10 | 0 | 0 | 0 / 0 |
| unseen_single（1 Unseen） | 25 | 0 | 0 | 0 / 0 |

Additive-Regression のフィット: train 99 条件、rank 68 = パラメータ数 68（フルランク）、train 内 5-fold CV で λ = 0.1。train+val では 116 条件、rank 76/76、λ = 0.1。

### 6.2 原著尺度での値（加法モデル側、実行済み）
| 加法モデル | 情報範囲 | 0/2 Unseen MSE (top20 DE) | n |
|---|---|---|---|
| Additive-Single | train（主） | 0.0321 | 9 |
| Additive-Regression | train（主） | 0.0184 | 9 |
| Additive-Single | train+val（感度） | 0.0303 | 14 |
| Additive-Regression | train+val（感度） | 0.0172 | 14 |

参考として原著の**報告値**（全 14 条件、別の条件集合）は AIDO.Cell+GEARS 0.118、scFoundation+GEARS 0.129、GEARS 0.158。部分集合上の加法モデルの値と、全条件の報告値を直接比べることはしない（plan §8.3）。

### 6.3 GEARS baseline（再現値）との同一部分集合比較（参考。主張の判定ではない）
GEARS は原著提案手法ではなく比較手法なので、Claim Audit の判定は付けない。同じ条件集合で再集計した順位の参考として示す（`results/07_AIDO.Cell/baseline_audit.tsv`、`gears_vs_additive_reference.tsv`）。

| 情報範囲 | 加法モデル | n | GEARS MSE（同一集合） | 加法 MSE | Δ = MSE(D) − MSE(GEARS) | 95% CI（条件 bootstrap） | 95% CI（遺伝子クラスター） | 加法が良い条件数 |
|---|---|---|---|---|---|---|---|---|
| train | Additive-Single | 9 | 0.212 | 0.032 | −0.180 | [−0.259, −0.103] | [−0.326, −0.040] | 9/9 |
| train | Additive-Regression | 9 | 0.212 | 0.018 | −0.194 | [−0.279, −0.112] | [−0.358, −0.049] | 9/9 |
| train+val | Additive-Single | 14 | 0.276 | 0.030 | −0.246 | [−0.350, −0.148] | [−0.437, −0.088] | 14/14 |
| train+val | Additive-Regression | 14 | 0.276 | 0.017 | −0.259 | [−0.366, −0.158] | [−0.456, −0.098] | 14/14 |

適用可能な部分集合では、2 つの加法モデルはどちらも点推定で GEARS（再現値）を上回った（順位: 加法 1 位、GEARS 2 位）。CI は 0 を含まない。CI は学習乱数の変動を含まない（1 実行のため）。
図: `results/07_AIDO.Cell/figures/table4_additive.{png,svg}`（左: Table 4 の再現値と報告値、右: 0/2 Unseen の適用可能部分集合）。AIDO.Cell+GEARS の結果が出た後に同じ部分集合へ追加する。

## 7. 暫定 Claim Audit

未実行（AIDO.Cell+GEARS の再現値が未着のため。本番は heavy gate で待機中）。主要比較は Notebook §2 に事前に指定済み: C1 × MSE(top20 DE) × 0/2 Unseen × {Additive-Single, Additive-Regression}（別々に判定。A = AIDO.Cell+GEARS の再実装、B* = 再現した GEARS / scFoundation+GEARS のうち良い方）。
- 1/2 Unseen、2/2 Unseen、1 Unseen は加法モデルの適用可能条件が 0 件なので、判定は「**判定不能（加法比較不能）**」となる（この判定は GPU 結果に依存しない）。1 Unseen は単独摂動であり、多重摂動の主張の対象外でもある。
- 不確かさ: 1 split × 1 実行なので、test 条件単位の対応付き bootstrap（10,000 回）を主とし、遺伝子クラスター bootstrap を感度解析とする。学習乱数による変動は推定できない。

## 8. 問題と対応、未確認事項、ユーザー判断が必要な事項

問題と対応:
- 初回と 2 回目以降で `train.py` のデータ経路が変わる（GO フィルタの有無）。公表構成と一致する `load()` 経路に固定した（§4）。
- AIDO.Cell を毎回 forward で計算すると重く、キャッシュも容量面で不可能（§5.3）。train 評価の省略（RNG は保存）だけを行った。

未確認事項:
1. Table 4 の列とサブグループの対応（§4 の解釈）。
2. AIDO.Cell が scFoundation の h5ad・seed 1・top-20 DE を使ったか。
3. AIDO.Cell 埋め込みの抽出層、frozen か finetune か、注入点、epoch 数、最終的に採用した HP。
4. Table 4 の GEARS 行と scFoundation+GEARS 行を AIDO.Cell 著者が再実行した条件（seed など）。著者は "used the same hyperparameters referenced in the paper" とだけ記載している。

統括エージェント / ユーザーの判断が必要な事項:
1. （統括決定 2026-12-10）HP スイープ 4 設定は実行しない。計測後に 1 設定の本番投入を提案し、了承後に投入する。論文が最終的に選んだ HP は記載がない（未確認）ため、scFoundation と同じ起点設定（batch 30 = 6×5, lr 1e-2）を提案する予定。「論文のモデル選択手順の一部のみ実行」という逸脱として記録する。
2. （統括決定）scFoundation(100M)+GEARS 行は 05 の結果を再利用しない（環境 torch 2.1.2 / scanpy 1.9.1 と対照細胞割り当ての乱数が異なり、条件が同一でない）。当面は報告値を併記する。07 で実行するか（環境に `local_attention` の追加が必要）は GPU 混雑の解消後に判断する。
3. **了承済み（統括 2026-12-10）**: AIDO.Cell 本番 1 設定（batch 30 = 6×5, lr 1e-2, 15 epoch）。条件は smoke_aido が rc=0 で終わった後に `scripts/gpu_run_heavy.sh` で投入すること。GEARS 部分を含めた合計が約 45 GPU 時間を超える見込みなら投入せず報告する。部分スイープの逸脱として記録する。この条件は `scripts/papers/07_AIDO.Cell/submit_after_smoke.sh`（tmux `07_aido_submit`、判定ログ `/data/rba/logs/07_AIDO.Cell/submit_decision.log`）で機械的に判定して投入する。

## 9. 次の作業
0. 投入規則（brief §9）: 6 GPU 時間を超えるジョブは、計測後に見積もりを記録し、統括エージェントの了承を得てから投入する。
1. `bench_aido` / `smoke_aido` / `smoke_gears` の結果で 1 epoch の時間・VRAM・RAM を実測し、status.json の `gpu_estimate` を更新する。計測値に基づく本番 1 設定の見積もりを status.json に書き、統括エージェントの了承後に投入する（自分では再投入しない）。
2. GEARS baseline と AIDO.Cell+GEARS の完了後に `final_audit.py` を実行し（同一部分集合での再集計、順位、bootstrap CI、図）、Notebook を再実行して §5.2・§6・§7 を埋める。
3. §8 の判断を受けて、scFoundation+GEARS 行と残りの HP 設定を実行する。
