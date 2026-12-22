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
| AIDO.Cell(100M)+GEARS（独自再実装） | **実行済み**（2026-12-18T04:36 → 12-19T15:54 UTC、35.3 GPU 時間、rc=0、15 epoch 完走）。4 列すべて相対差 20% 以内（§5.2） |
| scFoundation(100M)+GEARS | **報告値のみ**（統括決定: 05 の実行結果は環境と対照細胞割り当てが異なり条件が同一でないため再利用しない。07 での実行は GPU 混雑の解消後に判断） |
| 暫定 Claim Audit | **実行済み**（§7）。0/2 Unseen では 2 つの加法モデルとも「逆転」。他の 3 列は「判定不能（加法比較不能）」 |

状態: `Baseline Audit完了`（GPU ジョブはすべて完了。追加の GPU ジョブは予定していない）。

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
| **AIDO.Cell+GEARS 再現値**（独自再実装、seed 1、1 実行） | **0.187** | **0.104** | **0.183** | **0.229** | `results/07_AIDO.Cell/repro.tsv` |
| AIDO 相対差（再現 − 報告）/報告 | −0.1% | **−12.2%** | −9.2% | −1.4% | 1 Unseen と 2/2 は 5% 以内、1/2 は 10% 以内、0/2 は 20% 以内 |

原著に反復・SD の報告はない（単一値）。再現も 1 split × 1 実行。

GEARS baseline の実行内容（`/data/rba/logs/07_AIDO.Cell/gears_baseline_seed1.log`、出力 `/data/rba/runs/07_AIDO.Cell/gears_baseline_seed1/`）:
- 設定は fork の `run_singlecell_norman.sh` と同じ（epochs 20, batch 10, test batch 32, hidden 128, lr 1e-3（`train.py` の既定値）, seed 1, simulation split）。所要時間は 2.2 GPU 時間。
- val top-20 DE MSE は epoch 4 で最小（0.2235）となり、そのモデルを best とした。以降は StepLR（γ=0.5/epoch）で学習率がほぼ 0 になり、0.2240 で横ばいだった。
- test 全体の top-20 DE MSE は 0.2923。
- **所見**: 単独摂動の unseen（1 Unseen）は報告値とほぼ一致した（0.226 vs 0.222）。一方、組合せの 3 列はいずれも報告値より大きかった。報告値は 0/2 < 1/2 ≈ 2/2 という差のある並びだが、再現値では差が小さくなった（0.276 / 0.317 / 0.332）。
- 原因は未確認。候補は次のとおり。(a) 対照細胞の割り当て乱数（原著は seed なし）。(b) 学習乱数。単一実行なので、学習乱数による変動の大きさは分からない。(c) AIDO.Cell 著者が実行した GEARS の設定・版の違い。"used the same hyperparameters referenced in the paper" とだけあり、詳細は未確認。(d) 列とサブグループの対応の誤り（§4）。ただし、ほかの対応づけでも組合せ 3 列の値の大小関係は報告値と合わない。
- 05 scFoundation の文献監査によれば、scFoundation `Plot.ipynb` の保存出力では GEARS baseline の test 全体の mse_de が 0.2335 である。RBA は 0.2923 で、これより大きい（参考比較。scFoundation 論文はサブグループ別の数値を保存出力に残していない）。
- 判定: GEARS 行は「実行したが数値は再現できなかった（組合せ 3 列）」。1 Unseen は 5% 以内で再現した。

### 5.2.1 AIDO.Cell(100M)+GEARS（独自再実装）の実行

- 実行: 2026-12-18T04:36 → 2026-12-19T15:54 UTC、**35.3 GPU 時間**（smoke からの見積もり 33.2 時間に対し +6%）。15 epoch 完走、rc=0。
- 設定: batch 30（= 6 × 累積 5）、lr 1e-2、15 epoch、hidden 640、frozen、mode v1、seed 1。train 全体評価は省略（§5.1）。
- val top-20 DE MSE は **epoch 7 で最小（0.1418）** となり、そのモデルが best として選ばれた（以降は 0.16–0.17 で推移）。論文も "the best validation score over differentially expressed genes" でモデルを選ぶと記載しており、手順は一致する。
- test 全体の top-20 DE MSE は 0.1776。
- **所見**: 独自再実装にもかかわらず、4 列すべてが報告値の 20% 以内に収まり、1 Unseen（−0.1%）と 2/2 Unseen（−1.4%）は 5% 以内だった。再現値はすべて報告値より小さい（良い）側にずれている。列の大小関係（0/2 < 1/2 < 2/2、1 Unseen は中間）も報告値と一致した。
- ただし一致の良さを過大評価しない。(i) 原著の統合コードは非公開で、埋め込みの抽出層・注入点・epoch 数は未確認のまま仮定している（§8）。(ii) 原著・再現とも 1 split × 1 実行で、反復間変動が不明である。(iii) HP スイープは 4 設定のうち 1 設定のみ実行した（統括決定、部分スイープの逸脱）。偶然の一致の可能性を排除できない。
- **判定**: AIDO.Cell+GEARS 行は「**独自再実装により、報告値を 20% 以内で再現した**」。GEARS 行（比較手法）は組合せ 3 列で再現できておらず（§5.2）、Table 4 全体としては部分的な再現にとどまる。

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

### 6.3 適用可能部分集合での比較（0/2 Unseen、原著手法も同一条件で再集計）

`results/07_AIDO.Cell/baseline_audit.tsv`。原著手法（AIDO.Cell+GEARS）と原著比較手法（GEARS）を、加法モデルが適用できる条件だけで再集計した。全テスト条件の値と区別して併記する。

| 情報範囲 | n（/14） | GEARS | AIDO.Cell+GEARS | Additive-Single | Additive-Regression |
|---|---|---|---|---|---|
| train（主解析） | 9 | 0.212 | 0.078 | **0.032** | **0.018** |
| train+val（感度解析） | 14 | 0.276 | 0.104 | **0.030** | **0.017** |
| （参考）全 14 条件 | 14 | 0.276 | 0.104 | – | – |

順位（適用可能部分集合、点推定）: 原著手法のみでは AIDO.Cell+GEARS 1 位・GEARS 2 位。加法モデルを加えると **加法モデル 1 位・AIDO.Cell+GEARS 2 位・GEARS 3 位**（Single・Regression のどちらを加えても同じ）。
図: `results/07_AIDO.Cell/figures/table4_additive.{png,svg}`（左: Table 4 の全条件での再現値と報告値、右: 0/2 Unseen の適用可能部分集合）。

参考として GEARS（比較手法）と加法モデルの差も記録した（`gears_vs_additive_reference.tsv`。train: Δ = −0.180 / −0.194、train+val: Δ = −0.246 / −0.259。いずれも 9/9・14/14 条件で加法モデルが良い）。GEARS は原著提案手法ではないので Claim Audit の判定は付けない。

## 7. 暫定 Claim Audit（experiment_plan v0.3 §8。Phase 3 時点の暫定判定）

主要比較（Notebook §2 に判定前に指定済み）: C1 × MSE(top20 DE) × 0/2 Unseen × {Additive-Single, Additive-Regression}（別々に判定）。
A = AIDO.Cell(100M)+GEARS（独自再実装の再現値）、D = 各加法モデル、B* = 再現した原著比較手法のうち最良 = GEARS（scFoundation+GEARS は未実行のため B* の候補に入らない。§8）。
尺度は「大きいほど良い」向きに揃えた M = −MSE。Δ = M(A) − M(D) = MSE(D) − MSE(A)。

**不確かさ**（判定前に記載済み）: 原著・再現とも 1 split × 1 実行。CI は test 条件単位の対応付き bootstrap（10,000 回）を主とし、遺伝子クラスター bootstrap を感度解析として併記する。**学習乱数・split による変動は含まれない。**

| Claim | サブグループ（列） | 加法モデル | 情報範囲 | n/全 | M(A) の MSE | M(D) の MSE | B* (GEARS) | Δ | 95% CI | 遺伝子クラスター CI | 方向 | 順位逆転（点推定） | 判定 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C1 | 0/2 Unseen (combo_seen2) | Additive-Single | train（主） | 9/14 | 0.078 | 0.032 | 0.212 | −0.046 | [−0.063, −0.027] | [−0.073, −0.012] | 加法が有意に優れる | あり（8/9 条件） | **逆転** |
| C1 | 0/2 Unseen | Additive-Regression | train（主） | 9/14 | 0.078 | 0.018 | 0.212 | −0.060 | [−0.080, −0.038] | [−0.093, −0.018] | 加法が有意に優れる | あり（9/9 条件） | **逆転** |
| C1 | 0/2 Unseen | Additive-Single | train+val（感度） | 14/14 | 0.104 | 0.030 | 0.276 | −0.073 | [−0.131, −0.033] | [−0.205, −0.020] | 加法が有意に優れる | あり（13/14 条件） | （感度解析）逆転 |
| C1 | 0/2 Unseen | Additive-Regression | train+val（感度） | 14/14 | 0.104 | 0.017 | 0.276 | −0.086 | [−0.147, −0.045] | [−0.228, −0.029] | 加法が有意に優れる | あり（14/14 条件） | （感度解析）逆転 |
| C1b | 1/2 Unseen (combo_seen1) | Single / Regression | train・train+val | 0/60 | – | – | – | – | – | – | – | – | **判定不能（加法比較不能）** |
| C1b | 2/2 Unseen (combo_seen0) | Single / Regression | train・train+val | 0/10 | – | – | – | – | – | – | – | – | **判定不能（加法比較不能）** |
| C1c | 1 Unseen (unseen_single) | Single / Regression | train・train+val | 0/25 | – | – | – | – | – | – | – | – | **判定不能（加法比較不能）**（単独摂動であり多重摂動の主張の対象外） |

出力: `results/07_AIDO.Cell/claims.tsv`。

**解釈と留保**:
- 判定は plan §8.3 の規則を機械的に適用した結果である。0/2 Unseen の適用可能条件では、2 つの加法モデルはどちらも AIDO.Cell+GEARS より有意に誤差が小さく、点推定で順位が逆転した。train / train+val、条件 bootstrap / 遺伝子クラスター bootstrap のいずれでも符号は変わらなかった。
- ただし **これは Table 4 の 4 列のうち 1 列、14 条件のうち 9 条件（主解析）での判定にすぎない**。残り 3 列（95 条件）では加法モデルを適用できず、原著の主張の大部分は加法モデルでは検証できない。「AIDO.Cell が GEARS を上回る」という原著の主張自体は、再現値でも 4 列すべてで成立している（§5.2）。
- CI は学習乱数と split の変動を含まない。単一実行どうしの比較であり、検定的な結論は 1 split 内に限られる。
- 同等性は主張しない（マージン未設定、plan v0.3）。
- 0/2 Unseen は定義上「両遺伝子の単独摂動が学習側にある」サブグループであり、加法モデルが最も有利な条件である。この 1 列での逆転をもって原著の全主張が否定されたとは判定しない（plan §8.3）。
- 主解析（train）の 9 条件のうち 5 条件は、GEARS 定義では seen2 でありながら片方の単独摂動が val にある条件を除外した結果である（§4）。train+val の 14 条件は原著のサブグループ定義どおりだが、原著手法が学習に使っていない val の発現値を加法モデルが使うため、感度解析として扱う。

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

## 9. 統括エージェントの判断と追加作業（2026-12-19）

### 9.1 未実施とした項目（統括判断、GPU 時間の優先による）
- **scFoundation(100M)+GEARS 行の 07 での実行: 未実施。** 理由（統括判断 2026-12-19）: 主要比較の判定は 0/2 Unseen の C1 で既に確定しており、この行を加えても §7 の判定方向は変わらない。一方で所要は約 35 GPU 時間で、残りの GPU 予定（17 SAMS-VAE 約 15 時間、15 scGenePT 約 22 時間）に加えると全体完了が約 1.5 日後ろ倒しになる。
  → Table 4 の scFoundation+GEARS 行は **原著の報告値を参照した比較**（§6.2 の区分）にとどまる。B* の候補が GEARS のみである点は §7 の留保に記載済み。
- **AIDO.Cell の残り 3 HP 設定（各約 35 時間）: 未実施。** 理由は同じ（統括判断 2026-12-19）。「HP スイープ 4 設定のうち 1 設定のみ実行」という部分スイープの逸脱は §5.1・§8 に記載のまま残す。

### 9.2 GEARS 組合せ 3 列が再現しない件の切り分け（実施、統括了承）
§5.2 の未解決点（1 Unseen は +1.8% で一致するが、組合せ 3 列は報告値より +29〜75% 大きい）について、原因候補のうち **学習乱数による変動の大きさ** だけを 1 回の再実行で測る。約 2.2 GPU 時間、`scripts/gpu_run.sh` で投入する。

**変える点（1 つだけ）**: 学習の乱数シード。fork の `gears/gears.py` L23 は import 時に `torch.manual_seed(0)` を固定しており、モデル初期化と DataLoader のシャッフル順を決めている。これを環境変数 `RBA_TORCH_SEED` で上書きできるようにし（既定は 0 のままなので既存の実行結果は変わらない）、`RBA_TORCH_SEED=1` で再実行する。

**変えない点**: データ（`perturb_processed.h5ad`）、分割（`splits/` の seed 1 の pkl を読み込むので同一）、対照細胞の割り当て（`cell_graphs.pkl` を再生成せずそのまま使うので同一）、ハイパーパラメータ（epochs 20, batch 10, hidden 128, lr 1e-3）、評価コード、top-20 DE 遺伝子。

**この 1 回で分かること / 分からないこと**:
- 分かる: 学習乱数だけを変えたときに、サブグループ別 MSE がどの程度動くか（2 点のみなので幅の下限の目安であり、分布の推定ではない）。
- **分からない（未確認のまま残す）**: 対照細胞の割り当て乱数（原著は seed なし。再生成すれば `cell_graphs.pkl` が変わるが今回は変えない）、AIDO.Cell 著者が実行した GEARS の設定・版、列とサブグループの対応。
- 変動幅が報告値との差（+29〜75%）を説明できない場合でも、**原因を特定できたとは書かない**。候補の切り分け結果のみを記録する。

### 9.3 切り分けの結果（2026-12-20）

実行: `gears_baseline_seed1_torch1`、2026-12-20T10:0x → 12:19:11 UTC、2.2 GPU 時間、rc=0。`RBA_TORCH_SEED=1` 以外は §9.2 のとおり同一（データ・分割・`cell_graphs.pkl`・HP・評価コード）。test 条件は両実行とも同じ 109 条件。
数値: `results/07_AIDO.Cell/gears_training_rng_check.tsv`。

| 列 | n | 報告値 | 再現 A（torch seed 0） | 再現 B（torch seed 1） | B − A | B/A の相対差 | （参考）A と報告値の相対差 |
|---|---|---|---|---|---|---|---|
| 1 Unseen | 25 | 0.222 | 0.22606 | 0.22616 | +0.0001 | **+0.04%** | +1.8% |
| 0/2 Unseen | 14 | 0.158 | 0.27644 | 0.27727 | +0.0008 | **+0.30%** | +75.0% |
| 1/2 Unseen | 60 | 0.245 | 0.31707 | 0.31796 | +0.0009 | **+0.28%** | +29.4% |
| 2/2 Unseen | 10 | 0.240 | 0.33195 | 0.33276 | +0.0008 | **+0.24%** | +38.3% |

test 全体の top-20 DE MSE は 0.2923（A）と 0.2930（B）。best epoch は A が 4、B が 5（val DE MSE はいずれも 0.2235–0.2239 でほぼ同じ水準）。条件ごとの差の最大値も 0.0055 にとどまった。

**読み取れること**: 学習乱数のみを変えたときの変動は、4 列いずれも **0.3% 以下**だった。組合せ 3 列の報告値との差（+29〜75%）は、この変動幅よりおよそ 2 桁大きい。すなわち **学習乱数の違いだけでは、組合せ 3 列が報告値より大きいことを説明できない。**

**この結果で言えないこと（未確認のまま残す）**:
- **原因は特定できていない。** 本実験は候補を 1 つ（学習乱数）外しただけである。
- 2 点の比較にすぎず、学習乱数による変動の分布を推定したものではない（示したのは幅の目安であり、外れ値的な実行が起こらないことの証明ではない）。
- 残る候補はいずれも未確認: (a) 対照細胞の割り当て乱数（原著は seed なし。今回は `cell_graphs.pkl` を再生成していないため変えていない）、(b) AIDO.Cell 著者が Table 4 の GEARS 行を得た際の設定・コード版（"used the same hyperparameters referenced in the paper" としか記載がない）、(c) Table 4 の列とサブグループの対応（§4）。
- なお 1 Unseen 列は報告値と +1.8% で一致しており、データ・分割・評価コードの経路自体は共通である。組合せ列だけが乖離する理由は未確認である。



## 9.4 退化した DE 条件の確認（2026-12-22、05 scFoundation の疑義を受けた横断確認）

追加学習は行わず、保存済みの予測値・評価出力とコードのみ確認した。確認範囲: `results/07_AIDO.Cell/per_condition_all.tsv`（`mse_de` 列、全 6 系列 = GEARS / AIDO.Cell+GEARS / 加法 2 種 × 情報範囲 2 種）、`additive_per_condition.tsv`、および fork が保存した `rba_test_results.pkl` の `test_pert_res`（`mse`, `pearson`, `mse_de`, `pearson_de`）。
新規ファイル: `results/07_AIDO.Cell/degenerate_de_check.tsv`（全 109 test 条件）、`degenerate_de_sensitivity.tsv`（除外前後の集計）。既存ファイルは上書きしていない。

**1. 同じ問題は 07 にも存在する。** test 109 条件のうち **15 条件**で、top-20 DE 遺伝子上の真値（細胞平均）が全遺伝子 0 で一定だった（`truth_ptp_on_de == 0`、平均も 0）。該当条件（サブグループ内訳: combo_seen1 11 件、combo_seen0 3 件、combo_seen2 1 件）:
`BCL2L11+BAK1`, `CBL+UBASH3A`, `CDKN1B+CDKN1A`, `CDKN1C+CDKN1A`, `CDKN1C+CDKN1B`, `CEBPB+CEBPA`, `CEBPE+CEBPB`, `FOSB+CEBPB`, `FOXA3+FOXL2`, `JUN+CEBPA`, `JUN+CEBPB`, `PRDM1+CBFA2T3`, `ZBTB10+DLX2`, `ZBTB10+SNAI1`, `ZC3HAV1+CEBPA`。
05 の報告と同じ 15 件規模で、`FOXA3+FOXL2` が含まれる点も一致する。なお DE リスト自体は空ではなく、どの条件も 20 遺伝子が `var_names` に一致している（`n_de_idx=20`, `de_names_in_var=20`）。退化しているのは「選ばれた 20 遺伝子がその条件で発現 0」という形である。原因（`rank_genes_groups_cov_all` の計算側の問題か、データ側か）は**未確認**。

**2. 0 への置換は原著（fork）の評価コードによる。** `pearson_de` がちょうど 0.0 になる 15 条件は上記と完全に一致し、GEARS・AIDO.Cell の両実行で同一だった（NaN として残った条件は 0 件）。該当行は fork `gears/inference.py` の `compute_metrics` 内:
- L87–89: `val = fct(results['pred'][p_idx].mean(0), results['truth'][p_idx].mean(0))[0]` に続く `if np.isnan(val): val = 0`（全遺伝子 pearson）
- L101–103: 同じ処理の DE 版（`pearson_de`）
定数ベクトルどうしの Pearson は NaN になり、この 2 か所で 0 に落ちている。**RBA の集計側で 0 にしたのではない。** 当方の `per_condition_all.tsv` は `mse_de` のみを集計しており、相関系の指標は含めていない（したがって当方の表に「0 ちょうど」「空欄」は無い）。`frac_in_range_45_55` は fork では `deeper_analysis`（L206 など）で計算されるが、07 では集計対象にしておらず出力していない。
`mse_de` は NaN ではなく、真値 0 に対する小さな実数として計算されている（例: `FOXA3+FOXL2` は GEARS 0.00144 / AIDO 0.00667 / 加法 0.00045–0.00049）。すなわち **Table 4 の尺度（MSE on DEGs）には NaN→0 の置換は効いておらず、効いているのは「真値が 0 の条件が平均に混ざること」である。**

**3. 15 条件を除外した場合の影響（Table 4 の 4 列）.** `degenerate_de_sensitivity.tsv`。

| 列 | n（全 / 除外後） | AIDO 全条件 | AIDO 除外後 | 報告値との相対差（全 → 除外後） | GEARS 全条件 | GEARS 除外後 | 同（全 → 除外後） |
|---|---|---|---|---|---|---|---|
| 1 Unseen | 25 / 25 | 0.187 | 0.187 | −0.1% → −0.1% | 0.226 | 0.226 | +1.8% → +1.8% |
| 0/2 Unseen | 14 / 13 | 0.104 | 0.111 | −12.2% → **−5.8%** | 0.276 | 0.298 | +75.0% → +88.4% |
| 1/2 Unseen | 60 / 49 | 0.183 | 0.217 | −9.2% → **+8.0%** | 0.317 | 0.387 | +29.4% → +58.1% |
| 2/2 Unseen | 10 / 7 | 0.229 | 0.305 | −1.4% → **+31.4%** | 0.332 | 0.472 | +38.3% → +96.5% |

除外すると AIDO.Cell の 2/2 Unseen が報告値から +31.4% ずれ、**「4 列すべて 20% 以内」という §5.2.1 の再現評価は成立しなくなる**（1 Unseen・0/2 Unseen・1/2 Unseen は 10% 以内のまま）。原著がこの 15 条件を含めて集計したか除外したかは論文・コードからは判断できず、**未確認**。ただし原著が fork の `compute_metrics` をそのまま使ったのであれば、含めて集計したと考えるのが自然である（除外する処理はコードに無い）。全条件での集計（含める）が原著条件の再現であり、本節は副次的な感度解析として扱う。

**C1 × 0/2 Unseen の判定は変わらない。** 退化条件は combo_seen2 では `FOXA3+FOXL2` 1 件のみで、主解析（train）の適用可能 9 条件に含まれている。除外すると n=8 になるが、4 通りすべてで符号・有意性・判定は不変だった。

| 情報範囲 | 加法モデル | n（含む → 除く） | Δ 含む | 95% CI 含む | Δ 除く | 95% CI 除く | 遺伝子クラスター CI 除く | 判定 |
|---|---|---|---|---|---|---|---|---|
| train | Additive-Single | 9 → 8 | −0.046 | [−0.063, −0.027] | −0.051 | [−0.067, −0.032] | [−0.075, −0.015] | 逆転（不変） |
| train | Additive-Regression | 9 → 8 | −0.060 | [−0.080, −0.038] | −0.066 | [−0.085, −0.045] | [−0.095, −0.024] | 逆転（不変） |
| train+val | Additive-Single | 14 → 13 | −0.073 | [−0.131, −0.033] | −0.079 | [−0.140, −0.035] | [−0.215, −0.022] | （感度）逆転（不変） |
| train+val | Additive-Regression | 14 → 13 | −0.086 | [−0.147, −0.045] | −0.093 | [−0.157, −0.048] | [−0.239, −0.034] | （感度）逆転（不変） |

除外後も 3 手法の順位（加法 1 位・AIDO 2 位・GEARS 3 位）は変わらない（train 除外後: 加法 0.036 / 0.021、AIDO 0.087、GEARS 0.239）。したがって §7 の暫定 Claim Audit は修正しない。本節は併記の感度解析として残す。

**未確認のまま残す点**: 退化の原因、原著が 15 条件を含めたか否か、05 scFoundation の 15 条件と 07 の 15 条件が同一集合か（05 側の条件リストと突き合わせていない）。

## 10. 次の作業
1. 追加の GPU ジョブは予定していない（§9.2 の切り分けは完了、§9.3）。
2. §9.4 の退化 DE 条件について、05 scFoundation 側の該当条件リストと突き合わせるか、原著の集計方法を再調査するかは統括判断。
3. Phase 4（Metric Audit / Ablation Audit）は brief §1 により実施しない。
