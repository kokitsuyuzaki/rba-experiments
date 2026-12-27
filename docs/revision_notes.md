# Revision Notes

Phase 0 成果物（commit `f1b8da6`）に対するレビュー指示（2026-12-10）を受けて行った修正の記録。

## 1. `docs/experiment_plan.md` v0.1 → v0.2

| 指示 | v0.1 | v0.2 | 箇所 |
|---|---|---|---|
| 2.1 有意差と同等性の区別 | CI が 0 を含めば「同等」 | 「原著手法が有意に優れる」「加法モデルが有意に優れる」「明確な差を確認できない」を区別。同等性は事前設定した科学的マージンがある場合のみ TOST で評価、なければ主張しない。点推定の順位逆転と有意差を別記録 | §8.2, §8.3 |
| 2.2 適用率 | 適用率 < 20% を判定不能、20–50% を「限定的」 | 閾値撤廃。全条件数・適用可能数・適用率・適用条件上の精度・不確かさを報告。0 件のときのみ比較不能。GEARS seen0/1/2 は原著定義と実際の train 観測を区別。Additive-Regression はデザイン行列の行空間による推定可能性で判定 | §5.2, §5.4 |
| 2.3 再現性判定 | 報告値 ±2SD または相対 ±10% で成功/部分/失敗 | 報告値・再現値・絶対差・相対差・反復間変動（双方）・順位・結論維持・逸脱を記録。5/10/20% は便宜的閾値として感度分析。「実行不能（非公開）」「実行不能（計算資源）」「実行したが再現されない」を区別 | §6.1, §6.2 |
| 2.4 加法モデルの選択 | D* = 2 種のうち最良を比較対象 | 2 種を独立に報告・判定。test でのモデル選択禁止。λ 選択の尺度（全遺伝子 MSE）、分割（train 内 5-fold、多重摂動条件で fold）、推定可能性を明記 | §5.0, §5.2, §8.1 |
| 2.5 不確かさ | 反復 ≥3 で t 区間、なければ条件単位 bootstrap | split / seed / test 条件 / 遺伝子共有の階層を明示。対応のある差、split 単位の集計、遺伝子クラスター bootstrap（感度解析）。推定不十分なら制約を明記 | §7 |
| 2.6 論文とコードの不一致 | Phase 0 報告で推奨のみ | 数値を生成した実装・分割・設定を優先、不一致は記録、生成コードと確認できない場合は明記、独自再実装は区別 | §6.3 |
| 2.7 評価尺度の監査 | No-Change/Train Mean は任意（判断待ち） | Metric Audit の参照モデルとして導入。原著条件と修正条件の結果を区別 | §5.3, §9 |
| 3 追加候補 | 記録のみ | 4 条件の採用基準を明記。採否はユーザー承認 | §3 |
| （Phase 1 で判明） | — | 摂動ラベルの順序・guide 位置（GEARS 版 Norman の `A+ctrl`/`ctrl+A`）の扱い | §5.0 |

## 2. その他の文書

| ファイル | 修正内容 |
|---|---|
| `CLAUDE.md` | `/data` ストレージ・Conda の場所と使い方、日本語でのやり取り、判定基準の参照先（v0.2）を追記 |
| `docs/literature_audit.md` | §7 を追加候補の調査結果に更新（`docs/candidate_screening.md` へ）。GEARS 分割の実測結果を §4 に追記 |
| `docs/audit_registry.tsv` | 論文単位の台帳を更新（Phase 1 列を追加）。`docs/registry/` に論文×データセット、論文×Figure/Table、論文×分割×尺度の台帳を新設 |
| `docs/resource_plan.md` | 構築済みの環境（/data、ドライバ、Miniforge、共通環境）を反映 |
| `docs/phase0_report.md` | 変更なし（Phase 0 時点の記録として保持）。§6 の判断事項のうち A-1〜A-3 は Phase 1 で承認・実施済み |

## 3. Phase 0 文書中の記述の訂正
- `docs/phase0_report.md` §4 の「10 PertAdapt・09 scLong は単一 L40S で原著条件を満たせない可能性」は Phase 0 の commit 直前に修正済み。
- `docs/literature_audit.md` §7 で「biolord の組合せ予測は単独効果の和」と記載した点は、候補調査により**出力空間での和**
  （ŷ_A + ŷ_B − 対照平均）であると確認した（`docs/literature/candidates/C02_biolord.md`）。

---

# Phase 1 レビュー後の修正（2026-12-10、Phase 2/3 開始時）

## A. 実験計画書 v0.2 → v0.3
| 指示 | 変更 | 箇所 |
|---|---|---|
| 2 コホート拡大 | 17 論文（初期 11 + 追加 6）。SC-MAMBA2 は再現性の懸念があっても除外しない | §3 |
| 2 biolord | 構造的に加法の特殊例。モデル推定単独効果の和と実測単独効果の和を区別し、一致を仮定しない | §5.5 |
| 4.1 学習データ範囲 | 主: train、副: train+val。原著の validation 利用を論文ごとに確認。train+val 使用時は情報量の差を明記。test は学習・前処理推定・ハイパーパラメータ選択に不使用 | §5.0 |
| 3.2 対照細胞 | 学習範囲に対照が無ければ Additive-Single 適用不能。共通参照として提供される場合のみ外部参照。test fold の対照は使わない。Regression は切片を含む識別可能性で判定 | §5.0 |
| 3.1 位置情報 | 原著がモデル上区別する場合は positional モード | §5.0 |
| 4.2 加法モデル | 2 手法を独立評価（v0.2 から継続） | §5.0, §8 |
| 4.3 同等性 | 今回はマージンを設定しない。有意差なしは「明確な差なし」 | §8.2, §8.3 |
| 4.4 尺度の適用可能性 | 「判定不能（評価尺度が加法モデルに定義不能）」を追加。別尺度への置換禁止 | §8.3 |
| 4.5 再現区分 | 7 区分（公式実装 / 最小限修正 / 独自再実装 / 公開予測値の再評価 / 報告値参照 / 実行不能 / 実行したが再現できず）。同一の再現成功として集計しない。ライセンス・アクセス方針（ユーザー決定）を明記 | §6.2 |
| 8.1 部分集合比較 | 全テスト条件の報告値と部分集合の加法モデル値を直接比較して順位逆転を主張しない。不適用条件に恣意的な値を代入しない | §8.3 |
| 5 進め方 | Phase 2/3 は論文ごとに独立進行。Claim Audit は暫定 | §10 |

## B. 共通関数 `scripts/rba_additive.py`
- `mode="set"`（既定）/ `mode="positional"`（guide 位置を (遺伝子, 位置) 特徴量として保持。`A+ctrl` ≠ `ctrl+A`）。`ordered=True` は positional の別名。
  モードは学習済みモデルに保存され、予測・適用判定（`applicability_table`, `estimable`）・リーク検証（`assert_disjoint`）・`pseudobulk` で一貫して使われる。
- 対照: 学習範囲に対照が無い場合、Additive-Single は全条件適用不能（理由 `no_control_in_training`）。`ctrl_reference` で外部参照を明示的に与えた場合のみ使用。
- `assert_disjoint` の既定を `allow_control=False` に変更（対照が test 側にある設計で train の対照を使うとエラー）。
- Regression の CV で推定不能として除外した保持条件数を記録（`cv_skipped_not_estimable`）。
- 出力列名は互換性のため維持（`n_genes`, `n_genes_unseen_in_train` 等）。`control_in_training_scope`, `single_reason` を追加。

## C. テスト
- 既存 9 件 + 追加 4 件（Test 8 位置キーと非統合、Test 9 positional での学習・予測・適用判定・リーク、Test 10 対照なし／外部参照／対照リーク、Test 11 対照なしでも識別可能な場合）= **13 件すべて合格**。
- 修正前後で Phase 1 の GEARS 分割の適用可能数（40 行: seed × 情報範囲 × サブグループ）が完全に一致することを確認。
- `notebooks/00_additive_validation.ipynb` を再実行。

## D. 運用基盤
- `scripts/gpu_run.sh`（GPU 全体キュー）、`scripts/conda_create.sh`（環境作成の逐次化）、`scripts/update_progress.py`（進捗集約）、`docs/subagent_brief.md`（論文別サブエージェントの共通指示）。
- README / CLAUDE.md / literature_audit / audit_registry / registry / resource_plan を 17 論文に対応。台帳に `cohort` 列（initial / added）。

---

# Phase 2/3 実施時の記録（2026-12-10 〜 2026-12-21）

## A. 計画の変更
実験計画は v0.3 のまま変更していない。結果を見た後の判定基準の変更は行っていない。

## B. 運用上の修正（計画の判定基準には影響しない）
| 項目 | 内容 |
|---|---|
| `scripts/gpu_run_heavy.sh` の追加 | `flock` が FIFO でないため、短い計測ジョブより重い学習ジョブが先に GPU を取得しうる。重いジョブは軽量ジョブの待機が無いことを確認してから投入する方式に変更 |
| サブエージェントの待機禁止 | 自前の sleep / watch ループで GPU 完了を待たせると、パターンの誤りで抜けられなくなる事例（05 scFoundation）とトークンの浪費が生じた。GPU 完了は統括エージェントが `/data/rba/logs/gpu_queue.tsv` を監視して通知する運用に統一（`docs/subagent_brief.md` §9） |
| 環境の修正 | `envs/05_scFoundation.yml` に `local-attention==1.4.4`、`envs/10_PertAdapt.yml` に `torchvision==0.24.1+cu130`（原著 `environment.yml` と同版）、`rba-sc-mamba2` に conda-forge `gcc=12`（mamba-ssm の Triton カーネルのビルド用。システム全体の変更はしていない）を追加。いずれも lock も更新 |
| 計測スクリプトの修正 | `profile_both.sh` が最後のコマンドの終了コードを返していたため `set -e` を追加（05 scFoundation で `rc=0` の誤報告が発生） |
| OOM 対応 | 15 scGenePT の評価で `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` を付与。数値を変えない allocator 設定として記録 |

## C. 論文別報告書に記録した「未実施」の決定
GPU 時間を優先して実施しなかった追加実行（いずれも判定方向を変えないことを確認のうえ、理由を各報告書に記録）:
- 07 AIDO.Cell: scFoundation+GEARS 行（≈35 h）、残り 3 ハイパーパラメータ設定（各 ≈35 h）
- 15 scGenePT: 残り 4 変種 20 本（≈46 h）
- 16 SC-MAMBA2: 30 epoch 単一 GPU 再実行（≈27 h）
- 03 AttentionPert: 自分の split での CPA / GEARS 再実行

ユーザー判断により実施しなかったもの（`docs/phase3_report.md` §6 に一覧）:
06 GeneCompass 埋め込みの再生成、11 TxPert の公開 KG 再学習、12 scLAMBDA 条件での GEARS/scGPT 再実行、09 scLong 本学習、10 PertAdapt 本学習。

## D. 実施した切り分け
- 07 AIDO.Cell の GEARS 比較手法で組合せ 3 列が報告値より +29〜75% 高い件について、学習乱数のみを変えた再実行を 1 回実施（≈2.2 GPU h）。4 列とも実行間の変動は 0.30% 以下で、乖離との差は約 2 桁。学習乱数では説明できないことを確認した。原因は未確認のまま（対照細胞割り当ての乱数、著者側の設定・コード版、列対応は未検証）。2 点比較であり変動の分布を推定したものではない。

---

# Phase 6 の訂正記録（2026-12-27）

ユーザー指示（2026-12-27）「Phase 6：最終検証・論文化」§3・§11「不一致が生じた旧報告書について訂正履歴を残す」に従う。

## E. 本研究自身の記載の訂正（旧報告値 → 修正値）

| # | 対象 | 旧記載 | 訂正後 | 判定への影響 | 典拠 |
|---|---|---|---|---|---|
| E1 | `docs/phase5_report.md` §8.1 の 2 | 「`docs/phase3_report.md` §4 の 02 GEARS の正規化 MSE（0.220 / 0.078 / 0.059）を元データから厳密に再現できない」「正規化の規約が報告書にもコードにも記録されていない」「未確認のままとする」 | **旧報告値は正しく、元データから再現できる**（再計算値 0.220115 / 0.078104 / 0.059194、最大相対差 0.33% = 丸めのみ）。**規約も記録されていた**（`scripts/papers/02_GEARS/analyze.py` L99–105・L258–262、`docs/audits/02_GEARS.md` §6.3、機械可読値は `results/02_GEARS/reported_reference_additive.tsv`） | **なし**（逆転のまま。評価遺伝子 3 通り × 生/正規化 × train/train+val × 加法 2 種 = 24 行すべてで 95% t 区間が 0 を含まず、5 split の per-split 差が全て同符号） | `docs/phase6/gears_normalized_mse.md` §3–§6 |
| E2 | 同上（原因） | （原因を「§4 の表を作ったときの規約が未記録」と推定していた） | **実際の原因は Phase 5 側の再計算コードの誤り 2 件**: (a) 分母の候補に原著 Fig. 2f の公式規約（全 combo_seen2 条件の No-Perturb 平均という定数 0.6478）が入っていなかった（入力に適用可能部分集合の値しか使わなかったため作れなかった）、(b) `pivot_table(index=["additive_model","seed"])` が既定 `aggfunc='mean'` により `scope ∈ {train, trainval}` の 2 つの学習情報範囲を黙って平均していた（本来 20 行 → 10 行）。Phase 6 で Phase 5 の 4 値（0.2312 / 0.2283 / 0.0747 / 0.0543）を完全に再現して特定した | なし | 同上 §4 |
| E3 | 同上（横断的な解釈） | 「Phase 4A が指摘した『正規化 MSE の分母の規約が論文間で揃っていない』問題と同型であり、本研究自身の報告書にも同じ曖昧さが混入していた」 | **この解釈は誤り。** Phase 4A の横断的な所見（原著間で規約が揃っていない）自体は有効だが、本件はその例ではない | なし | 同上 §4 末尾 |
| E4 | `results/phase5/t13b_02gears_normalised_mse_variants.tsv` | 「4 通りすべてを計算したが 3 値を同時に再現する組合せは無かった」ことの根拠表 | **12 行すべてが E2(b) の影響下で計算されており、最終報告値として引用してはならない。** ファイルは記録として残す。最終報告値は `results/phase6/02_GEARS/norm_mse_all_combinations.tsv` と `final_values.json` | なし | 同上 §4 |
| E5 | `docs/phase3_report.md` §3 の表、02 GEARS 行「主要評価単位」 | 「Fig.2f 0/2 unseen・正規化 MSE」 | 「Fig.2f 0/2 unseen (combo_seen2) の**適用可能部分集合**・正規化 MSE」。§3.2 に留保 1 項を追加（判定できたのは 3 サブグループのうち combo_seen2 のみ、かつ train 範囲の Additive-Single 適用可能部分集合 90 条件中 64 条件 = 71.1%） | **なし**（判定は初版から combo_seen2 上。機械可読な `results/02_GEARS/claim_audit_provisional.tsv` が正） | 同上 §8.1 |

## F. 評価単位の 3 水準の対応（ユーザー指示 §3.1 後半への回答）

「0/2 unseen と combo_seen2 は通常、両方の摂動遺伝子が既知であるという意味で対応する」というユーザーの指摘を、
実際の分割データで件数により確認した（5 split 合計、`results/phase6/02_GEARS/unit_terminology*.tsv`）。

| 水準 | 定義 | 件数 |
|---|---|---|
| 1 | 原著の分割ラベル上の表記（`combo_seen2` = Fig. 2f の "0/2 unseen"） | 90 条件 |
| 2 | 実際の単独摂動の観測状況（両方の単独摂動が学習範囲にある） | train+val では 90（ラベルと完全一致、90/254/32 が対角）。**train のみでは 90 中 26 条件（28.9%）でラベルより欠損が 1 多い**（combo_seen1 も 254 中 24 条件） |
| 3 | train のみを学習範囲としたときの Additive-Single 適用可能部分集合（対照も train にあること） | train 64 / 90（71.1%）、train+val 90 / 90 |

- **ユーザーの指摘は train+val の水準では厳密に成立する。** train のみでは成立しない。
- 原因は `data_utils.py` L157–163 の第 2 段階分割が train 遺伝子の単独摂動を validation へ移すためである
  （ラベルは第 1 段階の `train_gene_candidates` = train ∪ val に対して定義される。L262–263 / L269–271 / L281–283）。
- **水準 2 と水準 3 が train で同じ 64 になるのは、対照が全 376 条件で train にあるためであり、定義は別物である。**
- 本研究の出力はすべて水準 3 に基づいており、**3 水準の混同は見つからなかった**。

## G. Phase 6 で新たに判明した原著側の所見（訂正ではなく追記）

- **02 GEARS の「正規化 MSE」は `cell-gears` パッケージに存在しない。** 分子 `mse_top20_de_non_dropout` は
  `gears/inference.py` L261 / L352–354 にあるが、正規化は作図側 `GEARS_misc/paper/Fig2f.ipynb` セル 11–13 に
  のみ定義される。すなわち**主要尺度の定義が、公開された評価関数ではなく図の生成コードにしかない**。
  これは Phase 4A の M3（評価関数の実装上の問題）の新しい事例として
  `docs/phase6/metric_validity_taxonomy.md` §4 に追加した。

## H. 低ランク構造の数値の定義の明確化（Phase 6 §3.4、2026-12-27）

ユーザー指示 §3.4「約 13% という数値についても、縮約推定量間の交差評価スコア差なのか、直交分解による厳密な
成分比率なのかを区別し、過剰解釈しない」への対応。**旧報告値は撤回していない。分母が違う別量であったことを明示する。**

| 量 | 値 | 定義（分母） | 出典 |
|---|---|---|---|
| 「約 13%」 | **0.1337 ± 0.0106**（k=10） | **(a) 縮約推定量どうしの交差評価スコア差**。rank10 切断の R²_true 0.6291 − 同じ切断を遺伝子加法空間へ射影したときの 0.4954。分母は ‖ε_true‖² | `notebooks/22_LearningCurve.ipynb` セル 80 `incremental()` L41–51、`results/phase4/learning_curve/eps_crossfit_incremental.tsv`。Phase 6 の独立再計算 0.133696 で一致（`results/phase6/lowrank/lowrank_crossfit_scorediff.tsv`） |
| 厳密な直交分解（**Phase 6 で新規計算**） | **射影 77.70% ± 0.15 / 直交補 22.30% ± 0.15**（ノイズ補正後）、76.62% / 23.38%（観測値） | **(b) 直交分解による厳密な成分比率**。ε を 73 摂動遺伝子の主効果が張る空間 col(M)（rank 71）へ射影した二乗ノルム比。**和は厳密に 100%** | `results/phase6/lowrank/lowrank_orthogonal_decomposition.tsv` |
| Phase 4E / Phase 5 の「約 80%」 | 80.97%（k=10） | **分母が違う**: rank10 縮約推定量 P₁₀ の内部エネルギー比（80.97 + 19.03 = 100%、分母 ‖P₁₀‖²）。厳密分解の 77.70% とは別量 | `eps_crossfit_incremental.tsv` の `energy_frac_in_gene_additive` |

**2 つの量を結ぶ恒等式（Phase 6 で検証）**:
`0.2230`（遺伝子加法では表せない厳密な割合）× `0.5995`（rank10 縮約推定量がその成分を回収できた割合）= `0.1337`。

> **したがって「約 13%」は「遺伝子加法で表せない成分」そのものではない。** それは当該成分のうち
> rank10 の縮約推定量が回収できた約 60% 分であり、**残り 8.93% は回収できていない**。
> 論文本文および今後の報告では、**厳密な成分比率は 22.30%、縮約推定量の交差評価スコア差は 13.37%** と
> 分けて述べ、分母を必ず明記する。

**in-sample と out-of-sample の桁違い（rank 10、Phase 6 で整理）**:
in-sample 分散説明率 0.833（ノイズ補正）/ 0.689（観測）、交差当てはめ 0.629 に対し、
**未観測ペアでの out-of-sample ε R² は +0.00164（約 1/500）**。
全 120 設定（rank × λ）の最大でも全遺伝子 +0.0025 / 上位 20 DE +0.0062（**λ と rank を test で選んでも**）。
出典 `results/phase6/lowrank/lowrank_insample_vs_outofsample.tsv`。

## I. Phase 4E の記載の軽微な訂正（Phase 6 §3.4 の副次的所見、2026-12-27）

いずれも結論を変えないが、数値の出所が読者に追えるように記録する（既存ファイルは書き換えていない）。

| 箇所 | 現行 | 実際 |
|---|---|---|
| `docs/phase4e_learning_curve.md` §14.1 | 「遺伝子加法（同 50%）」 | 0.495（rank10 切断を遺伝子加法空間へ射影したときの R²_true）であり、**素の遺伝子加法最小二乗当てはめの 0.309 ではない** |
| 同 §2.6 | 「全 240 設定」 | **120 設定**（rank × λ）。240 は 2 つの遺伝子集合を掛けた数 |
| 同 §2.6 | 「最大 +0.0025」 | 全遺伝子についての値。**上位 20 DE では +0.0062** |
| `results/phase4/learning_curve/eps_crossfit_incremental.tsv` | 列名 `svd_then_gene_additive` が `r2_true` 系の名前 | 中身は**エネルギー比**であり R² ではない（列名が内容と不一致） |

## J. Phase 6 の追加アブレーション C1–C3 による既存報告書への追記（2026-12-27）

ユーザー指示 §2 により CPU のみの 3 件を実施した。いずれも**判定を変えないが、解釈を変える**。
既存報告書には追記のみを行い、元の記述は削除していない。

| 追記先 | 内容 | 出典 |
|---|---|---|
| `docs/phase4a_metric_audit.md` §8.2（14 GenePert のリーク） | **確定したリークは、本論文の報告値を数値的には変えていない。** 入れ子 CV での再計算との差は**厳密に 0**（対応つき CI [0, 0]）。内側 CV が全 fold・全変種・両埋め込みで ridge α = 0.1 を選び、原著の test fold 選択と完全一致したため（2 位との差 0.034–0.054、λ 格子の端で fold 間安定）。**「リークのおかげで GenePert が過大評価されていた」という読み方は本論文では成り立たない。** ただし同じ表の Train mean 行（RMSE 基準）では**逆向きに効いている**（test 選択 7.009 → 入れ子 6.927、CI [−0.118, −0.047]）。原著手続きと完全修正版の差（RMSE +0.320×10⁻²）は**100% が条件名ずれ**に由来する | `docs/phase6/ablation_c2_genepert.md`、`results/phase6/14_GenePert/factor_contributions_norman.tsv` |
| `docs/phase4b_ablation_audit.md` §2.3（11 TxPert の代替） | 代替の量を全 test 条件で数え直した。**純粋に加法なのは 561 条件中 64 条件（11.4%）のみ**。原著 Fig. 11 の One / None パネルは**加法予測 0 件**。代替を外すと combo_seen2 の Pearson Δ は 0.8673 ± 0.0342 → 0.9176 ± 0.0139（差 −0.0502 [−0.0938, −0.0067]）。**ただし向きは直観と逆で、代替はベースラインを助けている**（+0.0431 [+0.0147, +0.0715]、二重摂動全体）。代替が起きない条件では原著 Additive Baseline と Additive-Single は同一予測（最大差 3.0×10⁻⁸） | `docs/phase6/ablation_c3_txpert.md`、`results/phase6/11_TxPert/subgroup_summary.tsv` |
| `docs/phase4b_ablation_audit.md` §4.1 | C1–C3 を実施済みとして記録。§4.2・§4.3（GPU を要するもの）は未実施 | ユーザー指示 §2 |

**判定への影響（3 件とも）**: なし。
- 14 GenePert: E3 厳格版の yes は維持（完全修正版でも Additive-Regression が逆転、被覆 129/131 = 98%）。
- 11 TxPert: 「判定不能（再現不能）」のまま（TxPert の予測値は 1 件も復元していない）。
- 13 biolord: `docs/phase6/ablation_c1_biolord.md` を参照。

**原著のままでは実行できなかった項目（記録）**:
- 14 GenePert の `interaction=True` は**公開コードのままでは実行不能**（単独摂動に d 次元・二重に 2d 次元を与えるため
  `np.array(X)` が ValueError。さらに `run_experiment_with_conditions` が `interaction` を転送しないため
  公開ドライバから到達不能）。最小修正して実行したところ Norman では悪化（RMSE 3.768 → 3.941）。
- 11 TxPert は学習ループが非公開のため**原著モデル自体のアブレーションは不可能**。C3 が対象にしたのは
  原著の Additive Baseline の定義のアブレーションである。
