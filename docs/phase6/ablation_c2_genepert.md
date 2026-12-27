# Phase 6 C2 — 14 GenePert: アブレーション（interaction 項）とリーケージ除去評価（nested CV）

担当: 論文別サブエージェント（14 GenePert）/ 開始: 2026-12-27 / 計算: CPU のみ（GPU 不使用）
事前登録: 本文 §1（**数値を確認する前に記述した**）/ 由来: `docs/phase4b_ablation_audit.md` §4.1 C2、`docs/experiment_plan.md` §9.3.2
既存監査: `docs/audits/14_GenePert.md`、`docs/phase4a_metric_audit.md` §8.2、`docs/phase5_report.md` §4.9

---

## 1. 事前登録（結果を見る前に確定した内容）

### 1.1 目的
14 GenePert には Phase 4A §8.2 で**確定した唯一のリーク**がある（validation 集合が無く、λ ∈ {0.1, 1, 10} と
モデル族 ∈ {ridge, kNN, train-mean, train-median} を **test fold の指標**で選んでいる。
`utils.get_best_overall_mse_corr`）。さらに Phase 2 で**条件名ずれ**（`GenePertExperiment.populate_X_y` が
埋め込みの無い条件を名前リストに追加しないため、以降の行が 1〜2 個前の条件名で記録される）が判明している。
本作業は次の 3 点を行う。

1. 原著実装にある `interaction=True`（埋め込みの要素積を連結する交互作用項）での再学習。
2. **モデル選択リーケージを排除した評価**（nested CV: 外側 fold で評価し、内側 fold だけで λ とモデル族を選ぶ。
   test fold を選択に一切使わない）。
3. **条件名ずれ**と**モデル選択リーケージ**の寄与を、可能な限り**別々に**定量化する。

結論の方向を事前に仮定しない。**リークを除いたら GenePert が加法モデルを上回る**という結果も、
**上回らない**という結果も、同等に重要な成果として同じ詳細さで報告する。

### 1.2 要因設計（2×2）

| 要因 | 水準 |
|---|---|
| **L（条件名）** | `shifted` = 原著 `populate_X_y` の名前リストのまま（ずれあり） / `correct` = 行と条件名を正しく対応させる |
| **S（モデル選択）** | `test` = 原著どおり外側 test fold の fold 平均で 1 つの (family, params) を選ぶ / `nested` = 外側 fold ごとに、外側 train 条件だけを 5 分割した内側 CV で選ぶ |

4 セル: (a) `shifted`×`test`（= 原著手続き、Phase 2 の再現値と一致するはず）、(b) `correct`×`test`（名ずれのみ修正）、
(c) `shifted`×`nested`（リーケージのみ修正）、(d) `correct`×`nested`（両方修正）。

**2×2 が実施可能である理由**: 名前ずれは「予測行に貼る名前」だけの問題であり、予測そのものには影響しない。
一方モデル選択は「どの候補の予測を採用するか」だけの問題である。したがって、外側 fold で全候補の予測を
一度だけ計算して行ごとの指標を保存すれば、4 セルすべてをその再集計として構成できる。

**事前に明記する限界**: L を `shifted` → `correct` に変えると、「2 重摂動」集合の**構成員そのものが変わる**
（Norman では 129 行 → 131 行、かつ中身が一部入れ替わる）。したがって L の効果は「名前の貼り替え」と
「評価集合の変化」の合成であり、分離できない。これは原著バグの性質上不可避である。
S の効果は同一行集合上の対応のある比較になる。

### 1.3 計算の設計（原著との差分を事前に宣言）

- データ・分割・評価関数は Phase 2 と同一（`KFold(5, shuffle=True, random_state=2024)` を
  `adata.obs['condition'].unique()` に適用、`GenePertExperiment.evaluate_performance_rowwise` で
  全 ctrl 平均による中心化、全遺伝子の RMSE と Pearson）。
- 候補集合は原著と同一: ridge α ∈ {0.1, 1.0, 10.0}、kNN k ∈ {1, 5, 10}、`TrainConditionModel` {mean, median}（MLP は原著の
  Table 1/3 設定どおり off）。GenePert 行は 8 候補すべてから選ぶ（`get_best_overall_mse_corr` が
  `train_condition` も候補に含めるため）。「Train mean」行は原著どおり `train_condition` の 2 候補から選ぶ。
- **内側 CV**: 外側 train 条件に `KFold(5, shuffle=True, random_state=2024)` を適用。内側 fold ごとに
  `evaluate_performance_rowwise` の行平均を取り、内側 fold 間平均で候補を比較する（原著の集計と同型）。
  **test fold の情報は一切使わない。**
- 原著 Table 3 は**相関で選んだモデルの RMSE と相関**を 2 重サブセットで再集計する
  （`get_subset_by_perturbation_type` が `ranked_genes` = `best_model_corr` 由来の行を使うため）。
  nested 版の主系列もこれに合わせ **内側 CV の相関で選ぶ**。内側 CV の RMSE で選ぶ系列を副系列として併記する。
- 乱数: 埋め込みが無い条件に与える乱数ベクトルは原著に seed が無い。Phase 2 と同じく
  `np.random.seed(2024)` を外側ループ開始時に設定し、`populate_X_y` と同じ順序で draw する
  （外側の予測が Phase 2 と一致することを assert で確認する）。内側 CV は別の乱数ストリーム
  （`np.random.seed(20242)`、外側ストリームを退避・復元）で行う。これは外側の再現性を壊さないための措置である。
- `interaction=True` 用の最小修正（**逸脱として宣言**）: 原著の `interaction` 分岐は**多重摂動のみ**に
  2d 次元の特徴を与え、単独摂動・埋め込み欠損条件には d 次元のままを与えるため、
  `np.array(X)` が不揃い長になり**そのままでは実行できない**と予想される（§3 で実測して確認する）。
  単独摂動については同分岐のループ意味論（`prod` を 1 要素に適用すると埋め込みそのもの）に従い
  `[e/||e||, e]` とし、埋め込み欠損条件には 2d 次元の乱数ベクトルを与える。
  この最小修正の内容と、原著の k-fold ドライバから `interaction` が**到達不能**であること
  （`run_experiment_with_conditions` は `populate_X_y` に `interaction` を渡していない）を併せて記録する。
- `interaction` 項は埋め込みが単位ノルムのとき要素積のノルムが約 √(3/d) と小さく、同一の α では
  ridge がほとんど使えないと予想されるため、交互作用ブロックを行ごとに L2 正規化した副変種
  （`interaction_l2`）も併せて実行する（原著には無い。**追加解析**として主解析と区別する）。

### 1.4 加法モデルとの再比較
- Additive-Single / Additive-Regression は Phase 3 の値（`results/14_GenePert/norman/additive_per_condition.tsv`、
  主解析 `main_original_dict`）をそのまま用いる。加法モデルは **train 内部 CV のみ**で λ を選んでおり、
  test を使っていないため、リーケージ修正の影響を受けない（再計算しても同じ値になる）。
- 比較はすべて**同一評価集合**で行う: `all_doubles`（correct ラベルの 2 重条件）、
  `single_applicable`（Additive-Single 適用可能）、`regression_estimable`（Additive-Regression 推定可能）。
- **Additive-Single と Additive-Regression は別々に報告する。test 上で良い方を選ばない。**

### 1.5 不確かさと判定基準（事前登録）
- S の効果（同一行集合）: 条件単位の対応つき bootstrap（10,000 回、`default_rng(2024)`）で Δ の 95% CI。
- L の効果（行集合が異なる）: **対応のない**平均差として報告し、CI は各セルの条件単位 bootstrap から
  差の分布を作る。「対応がない」ことを表に明記する。
- 2×2 の交互作用（= 2 つの問題の寄与が加算的か）: 点推定 (d)−(b)−(c)+(a) のみ。CI は付けない
  （対応あり・なしが混在するため）。
- 加法モデルとの比較: Phase 3 と同一の枠組み（`docs/experiment_plan.md` §8.3）。
  条件単位の対応つき bootstrap（主）と遺伝子クラスター bootstrap（感度）の 95% CI。
  判定ラベルは 優位性維持 / 優位性縮小 / 明確な差なし / 逆転 / 評価尺度によって異なる。
  **「明確な差なし」を「同等」とは書かない**（TOST を事前設定していないため）。
- **E3 厳格判定への影響（事前登録した再確認手順）**: Phase 5 §4.9 で 14 GenePert は
  Additive-Regression について E3 厳格 = yes（16 本中唯一）である。その根拠は
  (i) 原著の主張の評価単位（Table 3 の 2 重摂動全体）を 129/131 = 98% 覆えていること、
  (ii) RMSE・相関の両尺度で条件単位 bootstrap の CI が 0 を含まず加法モデルが良いこと、である。
  今回の (d)（両方修正）セルの GenePert 値で同じ比較をやり直し、
  **(ii) が維持されるか**を判定する。維持されなければ E3 厳格は 1/16 → 0/16 に変わる。
  この再判定は**結果を見る前に**この手順で行うと決めてある。
- 多重性は Phase 3 と同じく調整しない（主要比較を列挙するにとどめる）。

### 1.6 事前の予測（検証対象であって結論ではない）
1. nested CV でも各外側 fold で ridge α=0.1 が選ばれる可能性が高い（Phase 2 で α=0.1 が格子の端かつ
   test fold 上の最良だったため）。その場合、リーケージ修正による数値の変化はごく小さい。
2. `interaction=True`（素のスケール）は、交互作用ブロックのノルムが小さいためほぼ無変化と予想する。
3. 条件名ずれの修正は Phase 2 で既に RMSE を 3.51 → 3.83（×10⁻²）に悪化させることが分かっているので、
   L の寄与の方が S の寄与より大きいと予想する。
いずれも**予測であり、実測が異なればそのまま報告する**。

### 1.7 Wessels の位置づけ（事前に明記）
`docs/audits/14_GenePert.md` §3 のとおり、原著本文は「HEK293 [Wessels et al., 2020]」と記載する一方、
本監査が用いたのは scPerturb v1.4 の `WesselsSatija2023.h5ad`（CaRPool-seq, **THP-1**）であり、
細胞株・文献が一致しない。著者の処理済みデータは非公開で、前処理（HVG の flavor、計算対象細胞）も本文に記載が無い。
Phase 2 では RMSE が報告値の約 1.5 倍で、**再現できなかった**と分類されている。
したがって本 Phase 6 の Wessels に対する計算は、**原著と異なる可能性のあるデータセットを用いた再構成実験**であり、
**原著 Table 3 の Wessels 行に対する監査結果としては扱わない（参考値）**。本報告書の表では必ず `Wessels*` と表記する。

### 1.8 書き込み範囲
新規のみ: 本ファイル、`results/phase6/14_GenePert/`、`scripts/papers/14_GenePert/phase6_c2.py`、
`/data/rba/runs/14_GenePert/phase6_c2/`。`results/14_GenePert/` の既存ファイルと Phase 2–5 の出力は書き換えない。

---

（以下 §2 以降は実行後に記入）

## 2. 実施した計算と原著との差分

| 項目 | 内容 | 出典 |
|---|---|---|
| 計算環境 | Conda `rba-genepert`（Phase 2 と同一: Python 3.11, scikit-learn 1.5.2, numpy 1.26.4, scanpy 1.10.4）。CPU のみ。`OMP/OPENBLAS/MKL/NUMEXPR_NUM_THREADS=4`、2 プロセス（Norman・Wessels*）並列 | `envs/14_GenePert.lock.yml` |
| 所要時間 | Norman 4 分 10 秒（00:16:53 → 00:21:03）、Wessels* 3 分 37 秒。GPU 不使用 | `/data/rba/logs/14_GenePert/phase6_c2_{norman,wessels}.log` |
| 実行コード（新規） | `scripts/papers/14_GenePert/phase6_c2.py`（外側 fold × 全候補の予測・行ごと指標、内側 CV）、`phase6_c2_analyze.py`（2×2 再集計・加法比較・bootstrap）、`phase6_c2_verdicts.py`（判定と E3 再確認）、`phase6_c2_verify.py`（Phase 2 との照合）、`phase6_c2_figure.py` | — |
| 中間出力 | `/data/rba/runs/14_GenePert/phase6_c2/{norman,wessels}/{per_row_metrics,outer_fold_means,inner_cv_means}.tsv` | — |
| 原著コードの扱い | `GenePertExperiment.evaluate_performance_rowwise` と `populate_dicts` / `clean_condition` は**無修正で import して使用**。`populate_X_y` は、予測行に正しい条件名と原著のずれた名前の**両方**を付けるために本研究側で等価に再実装した（`phase6_c2.py: featurize`）。等価性は §3 で検証した | `GenePertExperiment.py` L140–200 |

### 2.1 条件名ずれ（要因 L）の扱い
`populate_X_y`（L160–200）は埋め込みの無い条件に乱数ベクトルを与えるが名前リスト `gene_name_X_map` に追加しない。
`run_experiment_with_conditions`（L283, L302, L319）は `enumerate(test_gene_name_X_map)` で行番号と名前を対応させるため、
欠損条件より後ろの行がすべて 1〜2 個前の条件名で記録される。さらに `run_kfold_experiments` は
`accumulated_results['per_gene'][gene_name][model] = ...` と**代入**するので、同じ（ずれた）名前が複数 fold に現れると
後の fold が前の fold を上書きする。本作業の `shifted` 水準はこの上書き規則まで含めて再現した
（`phase6_c2_analyze.py: doubles(..., 'shifted')`）。

### 2.2 モデル選択（要因 S）の扱い
- `test` 水準（原著）: `utils.get_best_overall_mse_corr`（L8–52）どおり、ridge/kNN/mlp/train_condition の順に
  **外側 test fold の fold 平均**を走査し、RMSE 最小の候補と相関最大の候補を 1 つずつ選ぶ。
  Table 3 は `get_subset_by_perturbation_type`（L55–105）が `ranked_genes`（= 相関で選んだモデルの行ごとの値）を
  2 重サブセットに絞って平均するので、**RMSE 列も相関で選んだモデルの値**である。
- `nested` 水準: 外側 fold ごとに、外側 train 条件に `KFold(5, shuffle=True, random_state=2024)` を適用した内側 CV を回し、
  内側 fold 平均の相関（主系列）または RMSE（副系列）で候補を選ぶ。**test fold の情報は選択に一切使っていない。**
- 2×2 のすべてのセルは、外側 fold で一度だけ計算した**同一の予測・同一の行ごと指標**の再集計である
  （どの候補を採用するか・行にどの名前を貼るかだけが違う）。

### 2.3 `interaction=True` に必要だった最小修正（逸脱）
事前登録 §1.3 の予想どおり、**原著の `interaction=True` はそのままでは実行できない**ことを実測で確認した。

- `populate_X_y(interaction=True)` は多重摂動にだけ 2d 次元の特徴を与え、単独摂動と埋め込み欠損条件には d 次元のまま与える。
  Norman の 40 条件の小テストで `X` の行長が {3072, 6144} に分かれ、`np.array(X)` が
  `ValueError: setting an array element with a sequence. ... inhomogeneous shape` で失敗することを確認した。
- さらに `run_experiment_with_conditions`（L251–252）は `populate_X_y` に `interaction` を渡していないため、
  **公開されている k-fold ドライバから `interaction=True` に到達する経路が存在しない**
  （`grep -n interaction GenePertExperiment.py utils.py` の出力は L140/L149/L180–187 の定義部のみ）。
  `docs/phase4/ablation_10_17.md` の項目 6 の記述（「既定 False で有効化した呼び出しが無い」）と整合する。
- 最小修正: 単独摂動には同分岐のループ意味論（1 要素の総積 = その埋め込み）に従い `[e/‖e‖, e]`、
  埋め込み欠損条件には 2d 次元の乱数単位ベクトルを与えた（`phase6_c2.py: featurize`）。
- 追加の副変種 `interaction_l2`（交互作用ブロックを行ごとに L2 正規化。**原著には無い追加解析**）も実行した。
  理由は交互作用ブロックのスケールが埋め込みによって大きく異なるためである（実測）:

| 埋め込み | d | ‖要素積‖ / ‖正規化した和‖（Norman 2 重 129 件の中央値） | cos(a,b) 中央値 |
|---|---|---|---|
| GPT-4（text-embedding-3-large） | 3072 | **0.028** | 0.463 |
| GPT-3.5（ada-002） | 1536 | **0.410** | 0.850 |

GPT-4 では交互作用ブロックのノルムが和ブロックの約 3% しかなく、同一の α では ridge がほとんど使えない。
GPT-3.5 では ada-002 の平均成分が大きい（cos 0.85）ため要素積のノルムが大きい。

### 2.4 乱数・その他の逸脱
| 項目 | 内容 | 影響 |
|---|---|---|
| 乱数 | 外側ループは Phase 2 と同じ `np.random.seed(2024)`。内側 CV は別ストリーム（`seed = 20242 + 97×fold`、外側の状態を退避・復元） | 外側の予測は Phase 2 と完全一致（§3） |
| 条件平均の計算 | `populate_dicts` を毎回呼ぶ代わりに、条件ごとの平均を 1 回だけ計算して部分集合ごとに組み立てた（分割は条件単位なので数学的に同一）。全 10 個の外側 fold 集合で `populate_dicts` の出力と**キー順・値ともにビット一致**することを実行時 assert で確認した | なし |
| bootstrap の乱数 | `default_rng(2024)`、10,000 回。Phase 3 と同じ方式だが resample の消費順が異なるため CI の下 3 桁が Phase 3 と一致しない（点推定は完全一致、有意性ラベルも一致。例: GPT-4 vs Additive-Regression の RMSE、Phase 3 [−0.579, −0.090] / 本作業 [−0.570, −0.084]） | 結論に影響なし |
| λ 格子 | 原著の {0.1, 1, 10} のまま。格子の拡張（`docs/phase4/ablation_10_17.md` P12(iv) の提案）は**実施していない**（§8） | §5.2 の解釈に関わる |

---

## 3. 小規模検証と再現性の確認

1. **小テストデータ**（Norman の先頭 40 条件 × 先頭 400 遺伝子、`/data/rba/runs/14_GenePert/phase6_c2/_small.h5ad`）で、
   本研究の外側ループ（`featurize` + 候補 8 種）の fold 平均が、公式 `run_kfold_experiments` の出力と
   **8 候補 × 2 尺度の 16 値すべてで一致**した（最大相対差 < 1e-8、`train_condition median` の 1 値のみ 1e-8 台、他は完全一致）。
2. **本番データでの照合**（`results/phase6/14_GenePert/verification_{norman,wessels}.txt`、
   `scripts/papers/14_GenePert/phase6_c2_verify.py`）:
   - セル (a)（名ずれ × test 選択）が Phase 2 の `table3_published_procedure.tsv` と一致
     （Norman: GPT-4 3.505521965 / 0.8534091715 / n=129、GPT-3.5 4.155907477 / 0.8062728837、Train mean 6.1578 / 0.5315577176）。
   - セル (b)（名ずれ修正 × test 選択）が Phase 2 の `doubles_all_models_correct_labels.tsv` と一致
     （Norman: GPT-4 3.825401981 / 0.8723496942 / n=131 ほか）。
   - 行ごとの指標も Phase 2 の `per_condition_metrics.tsv` と**相対差 0**（GPT-4 の ridge α=0.1 / train mean / train median で確認）。
3. **1 件だけ許容した不一致**: セル (a) の Train mean の RMSE が Phase 2 の 6.157752499 に対し 6.157752763（相対差 4.3e-8）。
   原因を特定した: `TrainConditionModel` の予測が float32 であるため `mean_squared_error` が float32 を返し、
   `utils.get_subset_by_perturbation_type` の `np.mean([...])` が**float32 で平均**される。本作業は float64 で平均している。
   構成員 129 件は完全に同一、各行の値も 1e-12 以内で一致することを確認済み。照合の許容を rtol=1e-6 とした。

---

## 4. 結果 1 — 2×2 要因設計（Norman, Table 3 の 2 重摂動）

`results/phase6/14_GenePert/factorial_cells_norman.tsv`、`factor_contributions_norman.tsv`、図 `phase6_c2_norman.png`

### 4.1 4 セルの値（相関で選んだモデル。原著 Table 3 と同じ選択基準）

| 行 | 指標 | (a) 名ずれ×test<br>= 原著手続き | (b) 名ずれ修正×test | (c) リーク修正×test名ずれ | (d) 両方修正 |
|---|---|---|---|---|---|
| GenePert (GPT-4) | RMSE×10⁻² | 3.506 (n=129) | 3.825 (n=131) | **3.506 (n=129)** | **3.825 (n=131)** |
| | Pearson | 0.8534 | 0.8723 | **0.8534** | **0.8723** |
| GenePert (GPT-3.5) | RMSE×10⁻² | 4.156 | 4.457 | 4.156 | 4.457 |
| | Pearson | 0.8063 | 0.8411 | 0.8063 | 0.8411 |
| Train mean | RMSE×10⁻² | 6.158 | 6.811 | 6.158 | 6.811 |
| | Pearson | 0.5316 | 0.5569 | 0.5316 | 0.5569 |

（参考: 原著 Table 3 の報告値は GPT-4 3.50 ± 0.14 / 0.85 ± 0.02、GPT-3.5 4.22 / 0.80、Train mean 6.16 / 0.53。）

### 4.2 2 つの問題の寄与の分離

| 要因 | 定義 | GPT-4 RMSE×10⁻² | GPT-4 Pearson | 対応 |
|---|---|---|---|---|
| **S（モデル選択リーケージ）** | (d)−(b)（および (c)−(a)） | **0.000**（95% CI [0.000, 0.000], n=131 対応つき） | **0.000**（CI [0.000, 0.000]） | あり（同一行） |
| **L（条件名ずれ）** | (b)−(a)（および (d)−(c)） | **+0.320**（95% CI [−0.090, +0.750]） | **+0.019**（CI [−0.030, +0.064]） | **なし**（行集合が 129→131 で入れ替わる） |
| L×S 交互作用 | (d)−(b)−(c)+(a) | **0.000** | **0.000** | 点推定のみ |

GPT-3.5 も同様（S = 0.000、L = +0.301 RMSE / +0.035 Pearson）。Train mean も S = 0.000、L = +0.653 RMSE / +0.025 Pearson。

**分離の結論**: 原著手続き (a) と完全修正版 (d) の差は、**100% が条件名ずれに由来し、モデル選択リーケージの寄与は厳密に 0 である**。
交互作用も 0 なので、2 つの問題は加算的に分解できる（片方が 0 なので自明に）。
ただし L の効果は不確かさが大きく（RMSE の CI が 0 をまたぐ）、かつ対応のない比較であることに注意する。

### 4.3 なぜ S の寄与が 0 なのか（根拠）
`results/phase6/14_GenePert/selection_by_cell_norman.tsv`。内側 CV は**すべての外側 fold・すべての特徴変種・
両埋め込み・両選択基準で ridge α=0.1 を選んだ**。原著の test fold 選択もすべて ridge α=0.1 である。
選択が一致したので採用される予測が同一になり、差が厳密に 0 になった。選択は僅差ではない:

| 埋め込み | 外側 fold | 内側 CV 1 位 | 2 位 | 差 |
|---|---|---|---|---|
| GPT-4 | 0–4 | ridge α=0.1（corr 0.752–0.790） | ridge α=1.0 | +0.048 〜 +0.054 |
| GPT-3.5 | 0–4 | ridge α=0.1（corr 0.712–0.754） | kNN k=5 または k=1 | +0.034 〜 +0.046 |

**解釈（重要な留保）**: この結果は「14 GenePert にモデル選択リーケージが無い」ことを意味しない。
リーケージは `utils.get_best_overall_mse_corr` に実在する（Phase 4A §8.2 の記述は撤回しない）。
意味するのは、**この論文のこの格子・この候補集合では、最良の候補が λ 格子の端（0.1）にあり、
かつ fold 間で安定しているため、リーケージが数値として現れなかった**ということである。
λ 格子がより広ければ（例えば 1e-3 まで）、内側 CV と test 選択が一致する保証は無い（§8 の未実施項目）。

### 4.4 リーケージが原著手法に有利とは限らない例（RMSE 基準の Train mean 行）
副系列（RMSE で選ぶ場合）では、Train mean の 2 候補（mean / median）で選択が分かれた。
test fold 選択は 5 fold すべてで median を選ぶが、内側 CV は fold 0, 4 で mean、fold 1–3 で median を選ぶ。

| セル | Train mean RMSE×10⁻² | Pearson |
|---|---|---|
| (b) 名ずれ修正 × test_rmse 選択 | 7.009 | 0.5254 |
| (d) 名ずれ修正 × nested_rmse 選択 | **6.927** | **0.5370** |

S 効果 = **−0.082**（95% CI [−0.118, −0.047]、対応つき）。つまり **test fold で選んだほうが 2 重摂動では悪い**。
リーケージは常にリークした側を有利にするとは限らないことの実例であり、記録しておく。

---

## 5. 結果 2 — `interaction=True` アブレーション（Norman）

`results/phase6/14_GenePert/additive_comparison_norman.tsv`（correct ラベル、nested CV 選択 = test 選択）

| 特徴 | 集合 | GPT-4 RMSE×10⁻² | GPT-4 Pearson | GPT-3.5 RMSE×10⁻² | GPT-3.5 Pearson |
|---|---|---|---|---|---|
| sum（原著） | 全 2 重 131 | **3.825** | **0.8723** | **4.457** | **0.8411** |
| interaction（最小修正） | 131 | 3.999 | 0.8564 | 4.457 | 0.8194 |
| interaction_l2（追加解析） | 131 | 4.003 | 0.8551 | 4.455 | 0.8196 |
| sum | 129（Regression 推定可能） | **3.768** | **0.8760** | 4.407 | 0.8443 |
| interaction | 129 | 3.941 | 0.8606 | 4.405 | 0.8230 |
| interaction_l2 | 129 | 3.947 | 0.8589 | 4.404 | 0.8231 |

**交互作用項を加えると、Norman では GenePert が一貫して悪化する**（GPT-4: RMSE +0.17、Pearson −0.015。
GPT-3.5: RMSE はほぼ不変、Pearson −0.021）。交互作用ブロックを L2 正規化して同じスケールにしても改善しない。
つまり「組合せ固有の項が無いこと」は、少なくとも**この形の（埋め込みの要素積という）組合せ項では埋められない**。
Wessels*（参考）では逆にごく僅かに改善する（GPT-4 5.384 → 5.371 RMSE、0.8110 → 0.8114 Pearson）が、
`interaction_l2` では悪化する（5.482 / 0.8039）ため、方向は一貫しない。

これは `docs/phase4b_ablation_audit.md` §2.1 の所見（「非加法性を生む当の要素を外して検証した論文が 1 本もない」）に対し、
14 GenePert については**逆向きの検証（組合せ固有項を入れてみる）を行った結果、改善しなかった**という追加情報になる。

---

## 6. 結果 3 — 加法モデルとの再比較（同一評価集合、Norman）

`results/phase6/14_GenePert/additive_comparison_norman.tsv`、`paired_differences_norman.tsv`、`e3_recheck_norman.tsv`
加法モデルは Phase 3 の主解析値（`results/14_GenePert/norman/additive_per_condition.tsv`, `variant=main_original_dict`）を
そのまま用いた。加法モデルの λ は train 内部 CV のみで選んでおり、本作業のリーケージ修正では値が変わらない。

### 6.1 Regression 推定可能な 129 条件（原著主張の評価単位の 98%）

| 手法 | RMSE×10⁻² | Pearson | RMSE 順位 | Pearson 順位 |
|---|---|---|---|---|
| **Additive-Regression** | **3.459** | **0.9035** | **1** | **1** |
| GenePert GPT-4（sum, リーク修正 = 原著と同値） | 3.768 | 0.8760 | 2 | 2 |
| GenePert GPT-4（interaction） | 3.941 | 0.8606 | 3 | 3 |
| GenePert GPT-4（interaction_l2） | 3.947 | 0.8589 | 4 | 4 |
| GenePert GPT-3.5（sum） | 4.407 | 0.8443 | 5 | 5 |
| Train mean | 6.789 | 0.5574 | 6 | 6 |

### 6.2 Additive-Single 適用可能な 91 条件（原著主張の評価単位の 69%）

| 手法 | RMSE×10⁻² | Pearson |
|---|---|---|
| Additive-Regression | **3.505** | 0.8935 |
| GenePert GPT-4（sum） | 3.730 | 0.8710 |
| GenePert GPT-4（interaction_l2） | 3.854 | 0.8472 |
| GenePert GPT-4（interaction） | 3.916 | 0.8489 |
| **Additive-Single** | 4.165 | **0.8862** |
| GenePert GPT-3.5（sum） | 4.312 | 0.8391 |
| Train mean | 6.614 | 0.5506 |

### 6.3 対応のある差と判定（Δ = 原著手法 − 加法モデル、Δ>0 は原著手法が良い向き）

| GenePert の条件 | 加法モデル | 尺度 | n | Δ | 95% CI（条件 bootstrap） | 95% CI（遺伝子クラスター） | 判定 |
|---|---|---|---|---|---|---|---|
| sum, リーク修正（= 原著手続きと同値） | Additive-Single | RMSE×10⁻² | 91 | +0.435 | [+0.058, +0.791] | [−0.385, +1.112] | 優位性縮小 |
| | Additive-Single | Pearson | 91 | −0.015 | [−0.058, +0.012] | [−0.115, +0.022] | 明確な差なし |
| | **Additive-Single（総合）** | | | | | | **評価尺度によって異なる** |
| | Additive-Regression | RMSE×10⁻² | 129 | −0.310 | [−0.570, −0.084] | [−0.997, +0.051] | 逆転 |
| | Additive-Regression | Pearson | 129 | −0.027 | [−0.065, −0.0006] | [−0.129, +0.006] | 逆転 |
| | **Additive-Regression（総合）** | | | | | | **逆転** |
| interaction, リーク修正 | Additive-Single | RMSE×10⁻² | 91 | +0.249 | [−0.076, +0.597] | [−0.435, +0.957] | 明確な差なし |
| | Additive-Single | Pearson | 91 | −0.037 | [−0.059, −0.017] | [−0.085, −0.003] | 逆転 |
| | Additive-Regression | RMSE×10⁻² | 129 | −0.482 | [−0.656, −0.305] | [−0.895, −0.172] | 逆転 |
| | Additive-Regression | Pearson | 129 | −0.043 | [−0.058, −0.029] | [−0.080, −0.019] | 逆転 |
| interaction_l2, リーク修正 | Additive-Regression | RMSE×10⁻² | 129 | −0.488 | [−0.687, −0.285] | [−0.914, −0.119] | 逆転 |
| | Additive-Regression | Pearson | 129 | −0.045 | [−0.061, −0.030] | [−0.081, −0.020] | 逆転 |

- 原著の sum 特徴では、Phase 3 の判定（Single = 評価尺度によって異なる、Regression = 逆転）が**そのまま維持される**。
  リーケージを除いても数値が動かないためである。
- `interaction` を入れた場合、Additive-Regression に対する逆転は**強まり**、
  Phase 3 では 0 をまたいでいた遺伝子クラスター bootstrap の CI も 0 を含まなくなる（RMSE [−0.895, −0.172]）。
- 「明確な差なし」は同等性の主張ではない（事前設定した TOST マージンが無い）。

---

## 7. Phase 5 の E3 厳格判定への影響

`results/phase6/14_GenePert/e3_recheck_norman.tsv`

Phase 5 §4.9 で 14 GenePert は、Additive-Regression について **E3 厳格 = yes（16 本中唯一）** とされた。
その根拠は (i) 原著主張の評価単位（Norman Table 3 の 2 重摂動）を 129/131 = 98% 覆うこと、
(ii) RMSE・Pearson の両尺度で条件単位 bootstrap の CI が 0 を含まず加法モデルが良いこと、である。
事前登録 §1.5 の手順どおり、(d) セル（両方修正）の GenePert 値で再判定した。

| 条件 | Additive-Single | Additive-Regression | 被覆率 | E3 厳格 |
|---|---|---|---|---|
| Phase 3/5（原著手続き準拠の値） | 評価尺度によって異なる | 逆転 | 129/131 = 98% | **yes**（Regression） |
| 本作業 (d) 両方修正（sum 特徴） | 評価尺度によって異なる | **逆転** | 129/131 = 98% | **yes（変化なし）** |
| 本作業 interaction 版 | 評価尺度によって異なる | 逆転（CI がより狭い） | 129/131 | yes |
| 本作業 interaction_l2 版 | 評価尺度によって異なる | 逆転 | 129/131 | yes |

**結論: Phase 5 の「E3 厳格 1/16（14 GenePert のみ）」は、2 つの問題をどちらも修正しても変わらない。**
Phase 5 の数値表（`results/phase5/t10_three_events.tsv` ほか）の更新は不要である。

ただし、この判定の**根拠の記述は補強が必要**である。Phase 4A §8.2 と Phase 5 §4.9 の脚注は
「GenePert の λ とモデル族は test fold 上で選ばれており、加法モデル（train 内部 CV）より有利な条件である。
それでも Additive-Regression が上回った」と書いている。本作業はこれをさらに強い形で確認した:
**GenePert からリーケージを取り除いても GenePert の値は 1 桁も変わらず、逆転はそのまま成立する。**
「リークのおかげで GenePert が過大評価されていた」という読み方は、この論文については成り立たない。

### 7.1 Norman の評価可能条件に限定した判定と、論文全体の主張の区別
- 上記の判定はすべて **Norman の Table 3（2 重摂動）に限定**されたものである。
- 原著 Table 3 には ESM2 / Geneformer / scGPT / GenePT+ESM2 の行があるが、埋め込みが非公開で**実行不能**
  （`docs/audits/14_GenePert.md` §5.1）。したがって比較に含められた原著比較手法は GPT-3.5 と Train mean だけであり、
  B*（再現できた最良の比較手法）= GPT-3.5 である。報告値では scGPT 埋め込みが RMSE で GPT-4 より良い（3.46 vs 3.50）。
- 原著の主張は Norman に加えて Wessels・Adamson・Replogle 等を含む。本作業が覆したと言えるのは
  **Norman の 2 重摂動の評価単位に限られる**。論文全体の主張を覆したとは述べない。
- Additive-Single の適用率は 69%（91/131）にとどまり、適用不能 40 件のうち 23 件は `ctrl` が fold 0 の test に入る
  という原著の分割設計に由来する。この 40 件は GenePert が予測でき Additive-Single が予測できない条件であり、
  原著の C3（「観測単独摂動を必要としない」）と関係する。

---

## 8. Wessels* の位置づけ（必ず併記する）

**`Wessels*` は原著と異なる可能性のあるデータセットを用いた再構成実験であり、原著 Table 3 の Wessels 行に対する
監査結果ではない。**（事前登録 §1.7、`docs/audits/14_GenePert.md` §3・§5.1、`results/14_GenePert/wessels/`）

- 原著本文は「HEK293 [Wessels et al., 2020]」と記載するが、著者の処理済みデータは非公開である。
  本監査は匿名で取得できる scPerturb v1.4 `WesselsSatija2023.h5ad`（CaRPool-seq, **THP-1**, md5 6897bfdc…）から
  `scripts/papers/14_GenePert/prep_wessels.py` で独自再構成した。**細胞株と引用文献が一致しない。**
- HVG の flavor・計算対象細胞は本文に記載が無く、条件の出現順も著者のファイルと同じ保証が無いため、
  fold は原著と一致しない可能性が高い。
- Phase 2 の再現では RMSE が報告値の約 1.5 倍（5.44 対 3.53）であり、**「実行したが再現できなかった」**に分類されている
  （2026-12-10 ユーザー判断: 著者への問い合わせは行わず、この分類のまま進める）。
- したがって Phase 6 の Wessels* の数値は**参考値**であり、Claim Audit の判定は
  **判定不能（再現不能）**のままとする（`e3_recheck_wessels.tsv` の `verdict_overall` 列）。
  同ファイルの `verdict_overall_mechanical` 列は、判定規則を機械的に当てはめた場合の値であり、**判定ではない**。

Wessels* の主な参考値（correct ラベル、nested CV = test 選択、`additive_comparison_wessels.tsv`）:
- Regression 推定可能な 157 条件: GPT-4 5.384 / 0.8110、GPT-3.5 5.439 / 0.8080、Train mean 7.487 / 0.6596、
  **Additive-Regression 5.398 / 0.8105**。Additive-Single 適用可能な 71 条件: Additive-Single 9.481 / 0.6622、
  同集合の GPT-4 5.394 / 0.8155。
- S（リーケージ）の効果は Norman と同じく**全行・全尺度で厳密に 0**（内側 CV もすべて ridge α=0.1 を選択）。
  例外は GPT-4 の `interaction_l2` 変種だけで、ここでは test 選択・内側 CV ともに α=1.0 を選び、やはり一致した。
- L（条件名ずれ）の効果は Norman と**符号が逆**（RMSE −0.059、つまり名ずれ修正で GenePert が良くなる）。
  Wessels* では skip 条件が `ctrl` 1 件だけで 2 重の件数が 158 のまま変わらないため、Norman とは性質が異なる。

---

## 9. 逸脱・未確認事項・ユーザー判断が必要な事項

### 9.1 逸脱（§2.3, §2.4 の再掲と追加）
1. `interaction=True` は原著のままでは実行不能であり、単独摂動・欠損条件に対する最小修正を加えた（§2.3）。
2. `interaction_l2` は原著に無い追加解析である（主解析と区別して報告した）。
3. `populate_X_y` を等価に再実装した（正しい条件名を保持するため）。等価性は小テストと本番照合で確認した（§3）。
4. 内側 CV の乱数ストリームを外側と分けた（外側の Phase 2 再現性を保つため）。
5. bootstrap の乱数消費順が Phase 3 と異なり、CI の下 3 桁が一致しない（点推定・判定は一致）。
6. Train mean 行の RMSE に 4.3e-8 の float32/float64 差がある（§3-3）。

### 9.2 未確認事項
- **λ 格子を広げた場合の挙動は未確認**。本作業は原著の {0.1, 1, 10} のまま行った。選ばれた α=0.1 は格子の端なので、
  より小さい λ で GenePert が改善する可能性は否定できない。`docs/phase4/ablation_10_17.md` P12(iv) が提案した
  「λ 格子の拡張（1e-3〜1e2）＋入れ子 CV」は**実施していない**（本作業の事前登録に含めなかったため）。
  これを行う場合は、原著の仮説空間を変える別のアブレーションとして事前登録し直す必要がある。
- 原著 Table 3 が実際に `get_subset_by_perturbation_type` で作られたか（著者のスクリプトが無いため推定のまま）。
- Wessels の原データ（細胞株の不一致、accession、前処理、条件順序）。
- Zenodo の埋め込みと論文・デモで使われたファイルの同一性。
- ESM2 / Geneformer / scGPT / GenePT+ESM2 の埋め込みは非公開のままで、これらの行は依然として実行不能。
- ピーク RAM は計測していない（Phase 2 の実測は 4.8 GB）。

### 9.3 ユーザー判断が必要な事項
1. **Phase 4A §8.2 と Phase 5 の記述の補強**。「14 GenePert は確定したリークを持つ唯一の論文」という事実は変わらないが、
   「そのリークは Table 3 の数値を 1 桁も動かさない」という本作業の結果を併記するかどうか。
   併記しないと、リークの存在が結論を左右したかのように読まれうる。
   （本サブエージェントは既存報告書を書き換えていない。統括エージェントの判断を仰ぐ。）
2. λ 格子を広げたアブレーション（§9.2）を追加で承認するかどうか。
3. `interaction_l2`（原著に無い正規化）を最終報告に残すか、`interaction`（最小修正版）のみに絞るか。

---

## 10. 次の作業
- 統括エージェントによる確認、`docs/phase5_report.md` / `docs/phase4a_metric_audit.md` への反映可否の判断、commit。
- （承認が得られた場合のみ）λ 格子を拡張した入れ子 CV アブレーション。

## 付録: 生成物一覧
- 報告書: 本ファイル
- コード（新規のみ）: `scripts/papers/14_GenePert/{phase6_c2.py, phase6_c2_analyze.py, phase6_c2_verdicts.py, phase6_c2_verify.py, phase6_c2_figure.py}`
- 結果: `results/phase6/14_GenePert/{factorial_cells,factor_contributions,selection_by_cell,additive_comparison,paired_differences,e3_recheck}_{norman,wessels}.tsv`、
  `verification_{norman,wessels}.txt`、`phase6_c2_norman.{png,svg}`
- 中間（大容量側）: `/data/rba/runs/14_GenePert/phase6_c2/{norman,wessels}/`、
  小規模検証用 `/data/rba/runs/14_GenePert/phase6_c2/{_small.h5ad, _smalltest/}`、
  ログ `/data/rba/logs/14_GenePert/phase6_c2_{norman,wessels}.log`
- **既存ファイルは一切書き換えていない**（`results/14_GenePert/`、Phase 2–5 の出力、`docs/` の既存報告書、`scripts/rba_*.py`、他論文のファイル）。
