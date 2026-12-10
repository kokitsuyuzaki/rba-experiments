# 08 Scouter — Phase 2/3 監査報告

> 作成: 2026-12-10 / 担当: 08 サブエージェント / Notebook: `notebooks/08_Scouter.ipynb`（生成元 `scripts/papers/08_Scouter/nb_source.py`）
> 結果ファイル: `results/08_Scouter/`（`repro.tsv`, `applicability.tsv`, `baseline_medians.tsv`, `claims.tsv`, `claims_sensitivity.tsv`, `claim_summary.tsv`, `split_check.tsv`, `per_condition_metrics.tsv.gz`, `figures/`）

## 1. 概要と状態

| 項目 | 状態 |
|---|---|
| 文献・コード確認、Zenodo deposit の中身確認 | **実行済み** |
| 環境 `rba-scouter` | **作成済み**（Python 3.11, torch 2.4.1+cu121, scouter-learn 0.1.10 = git fe2a73b） |
| データ・埋め込み取得 | **実行済み**（provenance.tsv） |
| 分割の再生成と照合 | **実行済み**: Scouter `subgroup()` split・GEARS simulation split とも、原著 test 集合と全 20 単位（5 split × 4 サブグループ）で完全一致 |
| GEARS・biolord の Fig. 2e,f 値 | **実行済み**（公開予測値の再評価。`norman.csv` と誤差 ≤4e-16 で一致） |
| Scouter の再学習（公式コード, scELMo, 5 split） | **実行済み**（GPU ジョブ `all_runs`, 2026-12-10 20:02–21:53 UTC, rc=0。split あたり 7–10 分、early stopping 13–19 epoch、peak VRAM 0.54 GB） |
| GenePT V1 感度解析、GEARS split 上の Scouter（追加解析） | **実行済み**（同じ GPU ジョブ） |
| GEARS・biolord の再学習 | **実行しない**（統括判断: 02・13 で扱う。公開予測値の再評価で代替） |
| Additive-Single / Additive-Regression（Scouter split・GEARS split, train / train+val） | **実行済み** |
| 暫定 Claim Audit | **実行済み**: A = Scouter 再現値（RBA 再学習）。A = 原著公開値での判定は感度解析として併記 |

## 2. 環境
- `envs/08_Scouter.yml`, `envs/08_Scouter.lock.yml`。原著は版を固定していない（`setup.py` の下限のみ）。deposit 内の `cpython-311.pyc` から Python 3.11 を採用。
  torch 2.4.1+cu121 / numpy 1.26.4 / pandas 2.2.3 / scipy 1.14.1 / anndata 0.10.9 / scanpy 1.10.4 / scikit-learn 1.5.2（scouter-learn 0.1.10 公開時期 2024-11 前後の版）。
- Scouter パッケージは git clone（fe2a73b）から `pip install --no-deps`。0.1.10 以降のコード変更は `split_TrainVal` の `key_label` 修正（bf763aa）のみで、`key_label='condition'` では影響なし。
- 原著は A40、RBA は L40S。原著 `results/README.md` は PyTorch 版間での完全再現を保証しないと明記。
- 実行ラッパ `scripts/papers/08_Scouter/run_scouter_norman_rba.py`（原著 `run_scouter_norman.py` との diff を `run_scouter_norman.diff` に保存）: パスと埋め込みを引数化、1 split ずつ実行、予測平均・損失履歴・時間・VRAM を追加保存。学習・評価の呼び出しとハイパーパラメータ（λ=0.05, lr=0.001, 他は既定）は不変。

## 3. データ
| データ | 取得元 | ハッシュ | 備考 |
|---|---|---|---|
| GEARS 版 Norman `perturb_processed.h5ad` | Dataverse 6154020（共有 raw） | md5 0b7f5cd2… | 91,205 細胞 × 5,045 遺伝子、単独 105・組合せ 131、対照 7,353。論文別ディレクトリにシンボリックリンク |
| scELMo Gene-GPT 3.5 埋め込み | Google Drive 17x9jfDo…（scELMo library ページのリンク、匿名取得） | md5 0ef9fb6e… | 41,247 遺伝子 × 1,536。Norman の 105 遺伝子すべてを含む（条件の除外 0）。Drive 上のファイルの版は固定されておらず、著者の使用ファイルとの同一性は未確認 |
| GenePT V1 | Zenodo 10030426 `data_embedding.zip` | md5 eabb1f71…（Zenodo と一致） | 感度解析用 |
| Scouter Zenodo deposit | Zenodo 17239634（4.15 GB zip） | zip md5 9fc64066…; 抽出メンバーは CRC 検証 | HTTP range で中央ディレクトリを読み、Norman の結果・予測・コード・split のみ抽出（約 191 MB）。**h5ad と埋め込みは含まれない** |

前処理: Scouter は GEARS 前処理済み値をそのまま使い（GO フィルタなし）、条件名を `condition_sort` で正規化（`ctrl+A`→`A+ctrl`）。shape・条件数は文献値と一致。発現は log 正規化値（expm1 行和は一定でなく、正規化の詳細は未確認）。

## 4. 分割
- **Scouter split**（`subgroup()`, seed 1–5）を anndata 0.12/pandas 2.2 で再生成 → 原著 `norman.csv` の Scouter test 条件と全 split・全サブグループで一致。test 組合せは split あたり 24–26（seen2 12–16, seen1 8–12, seen0 1–2）、5 split 計 seen2 71 / seen1 48 / seen0 6。
- **GEARS split**（cell-gears 0.1.2, GO フィルタ後, `make_gears_splits.py`、分割ファイルは `/data/rba/processed/08_Scouter/gears_data/norman/splits/`）→ GEARS・biolord の test 条件と全 20 単位で一致。計 seen2 90 / seen1 254 / seen0 32 / unseen_single 185 ラベル（`A+ctrl` と `ctrl+A` を別に数えるため。文献監査の未確認事項を解消）。
- 両分割の test 組合せの重なりは小さい（`split_check.tsv`）。**Fig. 2e,f は手法間で test 集合が異なる比較**。
- **サブグループの意味の違い（重要）**: Scouter split の seen1/seen0 は「単独摂動が train に無い遺伝子」を含むが、その遺伝子の多くは **train の組合せには出現する**（train に一度も現れない遺伝子を含む test 組合せは seen1 で 3/48, seen0 で 0/6）。
  GEARS split の seen1/seen0 は全件（254/254, 32/32）が train に一度も現れない遺伝子を含む。同じ "seen1/seen0" でも難しさが大きく異なり、Fig. 2e,f の seen1/seen0 の差には分割の違いが寄与している可能性がある（定量化は §11b 追加解析で予定）。
- validation の使われ方: Scouter = early stopping（patience 5）＋ハイパーパラメータのグリッド選択（全 split の val 平均）。best model 復元は `state_dict()` を複製せず参照保持するため実質無効（最終 epoch の重みを使用）。GEARS = val での best model 選択。biolord = GEARS val を early stopping に使用（patience 200 = max_epochs）。

## 5. 原著再現
§6.2 区分: Scouter = **公式実装による再現**（実装の由来）。結果の軸では順位・結論は再現され、数値は 3–21% 悪化（下表）; GEARS・biolord = **原著の公開済み予測値による再評価**。

| Fig. | サブグループ | 手法 | 報告値（pooled median） | 再現値 | n |
|---|---|---|---|---|---|
| 2e NormMSE | seen2 / seen1 / seen0 | Scouter | 0.0540 / 0.0688 / 0.0831 | **0.0652 / 0.0778 / 0.0856**（相対差 +20.6% / +13.0% / +3.0%） | 71 / 48 / 6 |
| 2e NormMSE | seen2 / seen1 / seen0 | biolord | 0.0983 / 0.2545 / 0.3761 | 同値（再評価） | 90 / 254 / 32 |
| 2e NormMSE | seen2 / seen1 / seen0 | GEARS | 0.2209 / 0.3455 / 0.4338 | 同値（再評価） | 90 / 254 / 32 |
| 2f 1−PCC | seen2 / seen1 / seen0 | Scouter | 0.0141 / 0.0186 / 0.0376 | **0.0162 / 0.0210 / 0.0371**（+14.4% / +13.0% / −1.3%） | 同上 |
| 2f 1−PCC | seen2 / seen1 / seen0 | biolord | 0.0254 / 0.0706 / 0.1158 | 同値 | 同上 |
| 2f 1−PCC | seen2 / seen1 / seen0 | GEARS | 0.0647 / 0.1062 / 0.1326 | 同値 | 同上 |

- 単独（Fig. 2a,b 相当の single 行）: 報告 0.1640 / 0.0716 → 再現 0.1779 / 0.0776（+8.5% / +8.4%）。
- 許容誤差の感度（§6.2）: 2 遺伝子 6 単位のうち 5% 以内 2、10% 以内 2、20% 以内 5（seen2 NormMSE +20.6% のみ 20% 超）。原著は 50% bootstrap CI のみで反復間変動を報告しない。
- 摂動単位の一致: 再現値と公開値の Spearman 相関 NormMSE 0.980、1−PCC 0.986（n = 230）。
- **順位と結論は再現**: 全 6 単位で Scouter < biolord < GEARS（報告・再現とも）。本文の比率 34.7%/38.2%（vs biolord）・21.2%/22.6%（vs GEARS）は再現値では 39.9%/41.8%・23.9%/24.3%（「biolord の半分未満・GEARS の 1/4 未満」は維持）。
- 評価関数の検証: 平均ベクトル用の評価関数 `eval_mean()` は、同じ run の `Scouter.evaluate()` 出力と NormMSE 差 1e-6 以内で一致。再学習時の DEG は公開 `degs_all.pkl` と全条件で一致。
- 感度解析（GenePT V1 埋め込み, 本文 Methods の記述）: NormMSE seen2/seen1/seen0 = 0.0612 / 0.0614 / 0.1075、1−PCC 0.0161 / 0.0193 / 0.0518。scELMo との差は seen0（6 条件）で大きい。
- 評価コードの確認: `Combine_Results.ipynb` の `read_metric` を複製し、deposit の GEARS・biolord 予測 pkl から `norman.csv` を再現（最大差 4.4e-16）。DEG は `degs_all.pkl`（全データで計算、摂動遺伝子を除外、18–20 遺伝子）。
- **deposit の不整合**: `results/Scouter/Scouter_norman_{1..4}.pkl` は `norman.csv` と一致するが、**`Scouter_norman_5.pkl` は split 5 の全 46 条件で一致しない**（最大差 0.28; 同じ test 条件の別の学習実行と考えられる）。Fig. 2g,h の例示（`Fig2_hi.ipynb`）はこの pkl を読む。図 2e,f の報告値は `norman.csv` を用いた。
- 論文とコードの不一致: 本文は GenePT 埋め込み・GEARS/biolord 準拠の分割と記載するが、数値を生成したコードは scELMo 埋め込み・独自 `subgroup()` 分割。主解析はコード側（数値を生んだ実装）に従い、GenePT V1 は感度解析（上記）。

## 6. Baseline Audit（Additive-Single / Additive-Regression, 学習情報範囲 = train）
適用率（`applicability.tsv`）:

| 分割 | サブグループ | test | Additive-Single 適用 | Additive-Regression 推定可能 |
|---|---|---|---|---|
| Scouter split | seen2 / seen1 / seen0 | 71 / 48 / 6 | 71 / 0 / 0 | 71 / 44 / 4 |
| GEARS split | seen2 / seen1 / seen0 | 90 / 254 / 32 | 64 / 0 / 0 | 64 / 0 / 0 |
| （train+val） Scouter split | 同上 | | 71 / 7 / 0 | 71 / 46 / 5 |
| （train+val） GEARS split | 同上 | | 90 / 0 / 0 | 90 / 0 / 0 |

原著尺度での pooled median（適用可能条件で全手法を再集計; `baseline_medians.tsv`。Scouter 列は原著公開値。再現値を用いた同一集合の値は §7 の表）:

| 尺度 | サブグループ | Scouter（公開値） | Add-Single | Add-Regression | biolord | GEARS |
|---|---|---|---|---|---|---|
| NormMSE | seen2 | 0.0540（Scouter split, 71） | 0.0893（Sc split）/ 0.0684（G split, 64） | 0.0664（Sc）/ 0.0548（G, 64） | 0.0983（全 90）/ 0.0817（G 適用 64） | 0.2209 / 0.1825 |
| NormMSE | seen1 | 0.0688（全 48）/ 0.0651（Reg 適用 44） | 適用不能 | 0.0455（Sc, 44） | 0.2545（全 254） | 0.3455 |
| NormMSE | seen0 | 0.0831（6）/ 0.0831（Reg 適用 4） | 適用不能 | 0.0710（Sc, 4） | 0.3761（32） | 0.4338 |
| 1−PCC | seen2 | 0.0141 | 0.0243（Sc）/ 0.0200（G） | 0.0157（Sc）/ 0.0157（G） | 0.0254 / 0.0191 | 0.0647 / 0.0496 |
| 1−PCC | seen1 | 0.0186 / 0.0177 | 適用不能 | 0.0149（Sc） | 0.0706 | 0.1062 |
| 1−PCC | seen0 | 0.0376 / 0.0376 | 適用不能 | 0.0387（Sc） | 0.1158 | 0.1326 |

- 図: `results/08_Scouter/figures/fig2ef_with_additive.png`（左: Scouter split、右: GEARS split）、`fig2ef_reproduction.png`。
- 順位（点推定）: GEARS split seen2 では加法モデル 2 種が biolord・GEARS を上回る（同一条件集合）。Scouter split では seen2 で Scouter < Add-Regression < Add-Single（Scouter が最良）、seen1 では Add-Regression（0.0455）が Scouter（0.0651, 同一 44 条件）を NormMSE・1−PCC とも点推定で下回る（順位逆転, 非有意）、seen0 は NormMSE で Add-Regression が下回る（4 条件）。
- **biolord と Additive-Single の関係（experiment_plan §5.5）**: 原著の biolord スクリプトの seen2 予測は「観測単独平均の和 − ctrl」だが、単独平均を `A+ctrl` ラベルの細胞だけから取る。両単独が train にある 64 件中 41 件で公開 biolord 予測は `A+ctrl` のみの和と 1e-5 以内で一致し、`A+ctrl`/`ctrl+A` をプールした Additive-Single とは 64 件すべてで異なる（最大差 0.05–0.29）。残り 23 件の不一致の理由は未確認。プールした Additive-Single は biolord より良い（0.0684 vs 0.0817）。

## 7. 暫定 Claim Audit（C1: Fig. 2e,f, Scouter vs 加法モデル）
方法（判定前に Notebook §14 に記述）: Scouter split 上で D の適用可能条件に限定し（Scouter も同じ条件集合で再集計）、split ごとの中央値差 Δ_s = med_s(D) − med_s(A) の split 間 t 区間（95%）。
A = **Scouter 再現値**。M(D) vs M(B*) は GEARS split の同一条件集合（D 適用可能）で比較。GEARS split で D が適用不能な単位（seen1/seen0 の Regression）は、原著と同じ別 test 集合間の比較で代用した（注記）。

| 尺度 | サブグループ | 加法モデル | n 適用/全 | median A / D（同一集合） | Δ 平均 [95% CI] | 順位逆転（点） | M(D) vs M(B*=biolord) | 判定 |
|---|---|---|---|---|---|---|---|---|
| NormMSE | seen2 | Single | 71/71 | 0.0652 / 0.0893 | 0.0151 [−0.0289, 0.0590] | なし | 0.0684 < 0.0817（同一集合） | 明確な差なし |
| NormMSE | seen2 | Regression | 71/71 | 0.0652 / 0.0664 | −0.0062 [−0.0227, 0.0102] | なし | 0.0548 < 0.0817 | 明確な差なし |
| NormMSE | seen1 | Single | 0/48 | — | — | — | — | 判定不能（加法比較不能） |
| NormMSE | seen1 | Regression | 44/48 | 0.0778 / 0.0455 | −0.0133 [−0.0324, 0.0058] | **あり** | 0.0455 < 0.2545（別集合） | 明確な差なし |
| NormMSE | seen0 | Single | 0/6 | — | — | — | — | 判定不能（加法比較不能） |
| NormMSE | seen0 | Regression | 4/6（3 split） | 0.0856 / 0.0710 | −0.0009 [−0.0622, 0.0604] | **あり** | 0.0710 < 0.3761（別集合） | 明確な差なし |
| 1−PCC | seen2 | Single | 71/71 | 0.0162 / 0.0243 | 0.0067 [−0.0036, 0.0170] | なし | 0.0200 > 0.0191 | 明確な差なし |
| 1−PCC | seen2 | Regression | 71/71 | 0.0162 / 0.0157 | 0.0003 [−0.0026, 0.0033] | **あり** | 0.0157 < 0.0191 | 明確な差なし |
| 1−PCC | seen1 | Single | 0/48 | — | — | — | — | 判定不能（加法比較不能） |
| 1−PCC | seen1 | Regression | 44/48 | 0.0204 / 0.0149 | 0.0000 [−0.0073, 0.0073] | **あり** | 0.0149 < 0.0706（別集合） | 明確な差なし |
| 1−PCC | seen0 | Single | 0/6 | — | — | — | — | 判定不能（加法比較不能） |
| 1−PCC | seen0 | Regression | 4/6 | 0.0371 / 0.0387 | 0.0007 [−0.0187, 0.0201] | なし | 0.0387 < 0.1158（別集合） | 明確な差なし |

（Δ>0 は Scouter が良い。尺度は小さいほど良い。Holm 補正 p は全単位 1.0（参考）。「明確な差なし」は同等を意味しない。）

**判定のまとめ（加法モデル別）**:
- Additive-Single: seen2 は 2 尺度とも「明確な差なし」、seen1・seen0 は「判定不能（加法比較不能）」。
- Additive-Regression: 6 単位すべて「明確な差なし」。尺度間で判定は変わらない。点推定の順位逆転は seen1（両尺度）・seen0 NormMSE・seen2 1−PCC の 4 単位。
- 原著の C1（biolord・GEARS に対する大差）は再現値でも成り立つ。ただし加法モデルを加えると、Scouter が有意に優れると言える単位は**主解析で 0**。seen2 では加法モデル 2 種が同一 test 集合で biolord を点推定で上回る（1−PCC の Additive-Single を除く）。
- 感度解析: train+val でも全単位「明確な差なし」または「判定不能」。seen1 の Single は 7 件適用。A = 原著公開値でも同じ（公開値を A とした暫定版で 1−PCC seen2 Regression（train+val）にあった「優位性縮小」は、A = 再現値では CI が 0 を含み消える）。
- 不確かさの制約: split 数 5。seen0 は適用可能条件 4 件・3 split。split 間で組合せが重複しうる。

### 7b. 追加解析（主判定に使わない）: GEARS split で Scouter を再学習した同一 test 集合比較
| 尺度 | サブグループ | Scouter（GEARS split） | biolord | GEARS | Add-Single / Add-Regression（適用 64/90） | 適用可能 64 件上の Scouter / biolord |
|---|---|---|---|---|---|---|
| NormMSE | seen2 | 0.0631 | 0.0983 | 0.2209 | 0.0684 / 0.0548 | 0.0524 / 0.0817 |
| NormMSE | seen1 | **0.2869** | **0.2545** | 0.3455 | 適用不能 | — |
| NormMSE | seen0 | **0.3761** | **0.3761** | 0.4338 | 適用不能 | — |
| 1−PCC | seen2 | 0.0214 | 0.0254 | 0.0647 | 0.0200 / 0.0157 | 0.0169 / 0.0191 |
| 1−PCC | seen1 | **0.0825** | **0.0706** | 0.1062 | 適用不能 | — |
| 1−PCC | seen0 | 0.1304 | 0.1158 | 0.1326 | 適用不能 | — |

- 同一の GEARS split では、Scouter の seen1・seen0 での優位は消える（seen1 は両尺度で biolord が良く、seen0 は NormMSE が同値、1−PCC は biolord が良い）。原著 Fig. 2e,f の seen1/seen0 の大差（Scouter 0.069–0.083 vs biolord 0.25–0.38）は、主に**分割の違い**（Scouter split の seen1/seen0 では「未観測」遺伝子の多くが train の組合せに出現する; §4）によると考えられる。seen2 では同一集合でも Scouter が biolord より良い。
- 原著の分割を変えた比較なので、Claim Audit の判定には用いず、注記として報告する（RQ5: 分割設計の妥当性に関わる所見）。

## 8. 問題と対応・未確認事項・ユーザー判断事項
- 再現値は報告値より seen2 で 14–21% 悪い。環境（L40S/torch 2.4.1 vs A40/未記録）・埋め込みファイルの版・学習乱数の違いが候補で、原因は未特定。順位と結論は不変。
- deposit の `Scouter_norman_5.pkl` と `norman.csv` の不一致（§5）。
- biolord 予測のうち 23/64 件が `A+ctrl` のみの和とも一致しない理由（モデル予測で代替された単独か）は未確認。
- scELMo 埋め込みファイルの版（Google Drive、版管理なし）と著者使用ファイルの同一性は未確認。
- GEARS 前処理の正規化方法は未確認。
- GEARS・biolord は再学習しない（統括判断: 02・13 で扱う。公開予測値の再評価で十分）。
- ユーザー判断事項: 緊急なし。§7b の分割依存の所見を RQ5 の論点として扱うかは、統括・ユーザーの判断に委ねる。

## 9. 次の作業
1. （Phase 4）GI スコア（C4）の加法モデル版、基盤モデル比較（C5）の報告値の扱い、Metric Audit。
2. §7b の分割依存性を、Scouter split で GEARS・biolord を再評価する形で補強するか（02/13 の成果との連携）を検討。
3. 原著の Fig. 2a,b（単独）は加法比較の対象外であることを台帳に記録。
