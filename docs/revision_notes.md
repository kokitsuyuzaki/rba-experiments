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

## K. 非加法的効果の予測性能の集計単位と感度解析（Phase 6 §3.3、2026-12-27）

ユーザー指示 §3.3 への対応。**主要所見（14 変種すべてで CI 上限 < 0）は保たれたが、分母と CI 幅が変わる。**

### K.1 「14/14」の分母を数え分けた（`results/phase6/nonadditive/t3_unit_hierarchy.tsv`）

| 単位 | 数 |
|---|---|
| 手法・モデル変種 | **14** |
| 背後のアルゴリズム | 7（GEARS は 02 と 04 環境の 2 変種、scGPT は 04 と 15 公開 ckpt の 2 変種で重複） |
| **独立した論文** | **7 / 17**（02, 03, 04, 08, 13, 15, 16） |
| 独立したデータセット | 1（Norman2019） |
| 前処理版 | 1（GEARS 版 5,045 遺伝子空間） |
| ユニークな摂動組合せ | 113 / 131（86.3%） |
| 組合せに現れる遺伝子 | 69 |
| 手法 × 条件の行数 | **968（独立標本数ではない。1 組合せあたり平均 8.6 行）** |
| 実行（分割 × 学習 seed / ckpt） | 70 |
| 分割 | 23 |

**これらを一つの割合にまとめない。** 「14/14」は**変種**の数であり、論文の数ではない。

### K.2 CI は Phase 4C の値より最大 2.2 倍広い（訂正にあたる）

| 感度解析 | 結果 |
|---|---|
| 組合せをクラスタとしたブートストラップ | **14/14 変種で CI 上限 < 0**（主要所見は保たれる）。ただし **CI 幅は最大 2.2 倍**。**Phase 4C §6.2 の CI はその分狭すぎた** |
| 組合せを 1 票とした集計 | ε R² > 0 は変種の 7.9% [4.5, 11.8] |
| 影響度上位 10 組合せの除外 | 14/14 不変 |
| 遺伝子をクラスタとしたブートストラップ | **14/14 で CI 上限 < 0**（全変種プール −1.259 [−1.415, −1.119]） |
| ε 寄与上位の遺伝子の除外 | **逆に悪化**（上位 360 除外で −4.42）。負値は ε ≈ 0 の多数遺伝子への過剰変動に由来。top20 DEG に入る 347 遺伝子では −0.496、入らない 4,698 では −2.676 |

### K.3 モデル自身の単独予測を基準にした評価（(b)）を 4 論文 23 変種で追加

Phase 4C §6.3/§6.4 と合わせ **17 本中 12 本**で (b) を計算できた。計算不能は 01/06/09/10/11（予測値なし）と、
02/03/04/08/13/15/16 の combo_seen2 条件（train 側単独の予測が未保存。**GPU 再推論 24–26 h が必要なため未実施**）。

**12 scLAMBDA は全 234 条件の予測があり、(a) と (b) を同一条件集合で比較できた唯一の例**
（`results/phase6/nonadditive/o4_sclambda_a_vs_b.tsv`）:

| 条件 | (a) 実測単独基準 | (b) モデル自身の単独基準 |
|---|---|---|
| 単独が train に 0 本 | −2.42 [−3.01, −1.87] | −0.22 [−0.34, −0.11] |
| 単独が train に 1 本 | −1.24 [−1.57, −0.95] | −0.22 [−0.32, −0.13] |
| **単独が train に 2 本**（Phase 4C 主判定と同型） | **−0.166 [−0.318, −0.028]** | **−0.197 [−0.334, −0.068]** |

> **主判定の条件集合では (a) と (b) が一致する。** すなわち Phase 4C の主要所見は基準の取り方の
> アーティファクトではない。一方、単独が train に無い条件での (a) の大きな負値は、
> **その大半がモデル自身の単独摂動予測の誤差に由来する**。
> **04 scGPT だけは (b) のクラスタ CI が [−0.839, +0.080] となり、判定が「明確な差なし」に変わる。**
> 13 biolord の (b) ≈ 0 は ε̂⁽ᵇ⁾ ≡ 0 の構造的帰結であり、能力の指標ではない。

### K.4 表現の是正（論文本文に反映済み）

「ε R² < 0」は「二重摂動の予測誤差が Additive-Single より大きい」ことを意味するのであって、
**「モデルが遺伝子間相互作用を一切学習していない」ことを意味しない。**
`docs/phase5_report.md` §6.1、`docs/phase4c_nonadditive_effect.md` §6.2/§9 の該当箇所について、
`docs/phase6/nonadditive_units_sensitivity.md` §5.4 に改訂文案 4 件を用意した。

### K.5 ε R² が正になる条件の探索（見つかった）

- 14 変種中 **13 変種**が少なくとも 1 条件で正（例外は 04 環境の GEARS）。
- 113 組合せ中 **22 件**で少なくとも 1 変種が正。**CEBPE / CEBPB を含む組合せに集中**
  （CEBPE+ZC3HAV1 は 10 変種中 8 変種が正）。
- 遺伝子単位では **76 / 5,045 遺伝子（ε 二乗和の 23.6%）でプール R² が正**、多くが 9–14 変種で一貫
  （LST1 +0.40、AIF1 +0.48、MSN +0.45、LMO4 +0.39）。
- **探索して見つからなかったのは**「クラスタ CI・遺伝子 CI・組合せ除外のいずれでも 0 を上回る原著変種」で、
  **0 / 14 件**である。

## L. Phase 6 C1（13 biolord のアブレーション）— 原著の設計を支持する結果（2026-12-27）

**本研究で唯一、原著の設計を明確に支持したアブレーションである。CLAUDE.md §1（原著手法が勝つ結果も
同等に重要な成果である）に従い、目立つ形で記録する。**

- 整合性: 対照 run（ablation=none, seed42）は Phase 2 の `cpu_lr0.1_seed42` を**予測値の最大差 0.0** で再現
  （`results/phase6/13_biolord/control_run_identity.tsv`）。Phase 3 の `claims.tsv` の値も完全再現。
- 本番 11 run（各 5 split、200 epoch）すべて rc=0。CPU のみ、1 run あたり 9:20–12:05、RSS 4.8 GB。

| 構成 | combo_seen0 | combo_seen1 | combo_seen2 | unseen_single |
|---|---|---|---|---|
| ABL0 原著構成 | 0.576 | 0.374 | 0.165 | 0.723 |
| ABL1 GO 除去 | 0.837 | 0.445 | 0.166 | 0.860 |
| ABL2 GO 乱数化 | **0.901** | **0.484** | 0.189 | **0.939** |
| ABL3 線形デコーダ | 0.652 | 0.393 | 0.193 | 0.751 |
| ABL3b 全線形 | 0.619 | 0.410 | 0.213 | 0.745 |
| 参考: GEARS | 0.486 | 0.392 | 0.251 | 0.682 |
| 参考: 無変化予測 | 1.000 | 1.000 | 1.000 | 1.000 |

1. **GO 特徴は効いている（原著の設計を支持）。** デコーダを使う 3 サブグループで 12–81% 悪化、
   条件単位ペア差の 95% CI は 6/6 run で 0 を除外。split 単位（n=5）の厳密基準では「寄与あり」3/12 セル、
   残りは「弱い証拠」。
2. **乱数化は除去より一貫して悪い。** 誤った対応は無情報より有害であり、seen0・unseen_single は
   無変化予測に接近する。
3. **デコーダの非線形性は明確な劣化が確認できない**（unseen_single で 3/3 run「明確な差なし」、
   変化幅は model seed 変動と同程度）。**「同等」とは書いていない**（TOST のマージン未設定）。
   これは **Phase 4B §2.1 の項目 07（実施 0/17）に対する実測の 1 件目**である。
4. **Phase 3 の Claim Audit は 4 アブレーションすべてで完全に不変。** 主解析の適用集合
   （combo_seen2 の 64 条件-split）では biolord の予測が観測単独平均の和であり、4 アブレーションとも
   予測が ABL0 と**ビット一致**（0.0964）。Additive-Single 0.0906 / Additive-Regression 0.0674 /
   GEARS 0.2387 との関係は不変。
   > **アブレーションが判定を変えなかったのは、アブレーションした成分が採点対象の条件に
   > そもそも関与しないためである。** これは「サブグループごとにどの予測経路を通るかを報告すべき」
   > という推奨の直接の論拠になる。
5. 副次所見: デコーダを使う combo_seen2 の 26 条件では**原著 biolord 0.485 が GEARS 0.389 より悪く**、
   GO 除去でむしろ点推定が改善する（0.462）。

**逸脱 1 件（数値を見る前に記録、報告書 §6.1）**: GO 乱数化を行単位の置換から、遺伝子名単位・
向き多重度グループ内の置換に変更した（行の多重集合を厳密に保存するため）。

**未確認**: アブレーション側ハイパーパラメータの再最適化は未実施（範囲外と事前に宣言）、GPU 実行での値、
ABL3b の seed 間変動。one-hot 版は未観測摂動を表現できないため適用不能。

---

## M. Phase 7（投稿前最終修正、2026-12-27）— 主張・数値・分母の訂正履歴

ChatGPT によるコミット `17bc1fc` のレビュー指摘（Phase 7 指示 §2）への対応。
本節は **修正前 → 修正後** を一行ずつ残すためのもので、各項目の根拠ファイルを併記する。
図は生成コード（`scripts/phase6/make_figures.py`）を変更して作り直した。画像の手作業加工は行っていない。

### M.1 Abstract の E3 件数が逆（指示 §2.1）

| | 修正前 | 修正後 | 根拠 |
|---|---|---|---|
| E3 厳格 Additive-Single | 1 / 16 | **0 / 16** | `results/phase6/t10_three_events_final.tsv` |
| E3 厳格 Additive-Regression | 0 / 16 | **1 / 16** | 同上 |

Abstract は「Single, Regression」の順で "1 of 16 and 0 of 16" と書いており、モデルと件数の対応が
入れ替わっていた。`t10_three_events_final.tsv` を直接読んで両方向を確認した。
E3 広義（6/16, 9/16）、E1（7/17, 10/17）、E2（9/17, 10/17）、E2_all_rerun（4/17, 4/17）は変更なし。

あわせて、Abstract・Results・Discussion・Figure 2d・Table 2 で、次の 4 つを別の量として書き分けた
（以前は E3 の数が (c)(d) の意味で読まれうる書き方だった）:

- (a) 加法モデルが原著手法より優れていた件数 → E1
- (b) 評価できた比較手法群の中で加法モデルが最良だった件数 → E2（および全比較手法を再実行できた部分集合 E2_all_rerun）
- (c) 原著の主張をカバーできた件数 → Figure 2c の適用率、および判定不能 5 件
- (d) 原著の特定の主張が支持されなくなった件数 → E3 厳格

### M.2 「原著手法が有意に優れていた事例は無い」は不正確（指示 §2.2）

修正前: "In no study was the original method significantly better than either additive baseline."

これは **論文単位の総合判定** としては正しい（`results/phase5/t06_significance_direction.tsv`:
原著手法が有意に良い = 0 / 17、両モデルとも）が、**個別の評価尺度では誤り**。
全 `results/*/claims.tsv` を走査した結果（13 論文が `sig_direction` 列を持つ。01_CPA と 05_scFoundation は
別スキーマで、原著手法が良い行は無い）:

| sig_direction | 行数 |
|---|---|
| additive_better | 167 |
| no_clear_difference | 24 |
| **original_better** | **17** |
| no_applicable | 16 |
| （判定不能） | 8 |
| 合計 | 232 |

`original_better` の 17 行は **2 論文** に集中する:

- **12 scLAMBDA**: w2_hvg ×4, w2_deg ×2, rmse_magnitude ×4, rmse_model_fit ×2, rmse_similarity ×2。
  w2_hvg で 13.2589 対 Additive-Single 16.8876、差 3.6286、95% CI [3.5119, 3.7454]。
  → 判定を「明確な差なし」から **「評価尺度によって異なる」** に変更した。
- **14 GenePert**: rmse ×2, corr ×1。Norman の rmse（二重摂動）で 3.7296 対 Additive-Single 4.1646、
  差 0.4350、CI [0.0491, 0.7937]。他の 2 行は Wessels で「判定不能（再現不能）」。

新規に Results 3 に小節 "Where the original methods do win" を追加し、
「claim 単位の表を作れた 13 論文のうち 2 論文、232 行中 17 行」という分母つきで報告した。
**03 AttentionPert は原著手法の勝ちではない**（`sig_direction` の内訳は no_applicable 16,
additive_better 6, no_clear_difference 2）。これは「逆転」と「明確な差なし」の間であり、
加法モデルが負けた事例として数えてはならない。この区別も本文に明記した。

### M.3 Metric Audit の分母が 16 / 17 で混在（指示 §2.3）

`results/phase4/metric_audit/rank_changes.tsv.gz` の `paper_id` は {1–10, 12–17} = **16 論文**。
**11 TxPert は実行できなかったため不在。** 修正前の本文・キャプションは「all 17 studies」と書いていた。

| 集計 | 行数 | 逆転 | 率 |
|---|---|---|---|
| ファイル全体（フィルタ無し） | 231,678 | 28,136 | **12.14%** |
| Figure 3d が使う部分（`agg_stat=="mean"` かつ `subgroup=="__pooled__"`） | 48,567 | 5,497 | **11.32%** |

修正前は 2 つの分母を混ぜて「12.1%」だけを示していた。修正後は Abstract・Results（M1 段落）・
Discussion の仮説表・Table 2 項目 8・Figure 3d キャプションのすべてで
**両方の分母を明示し、「all 16 studies for which it is defined」** と書いた。
判定不能の理由（TxPert は公式実装を動かせなかった）も併記した。

### M.4 「3 つの細胞株」は誤り（指示 §2.4）

| | 修正前 | 修正後 |
|---|---|---|
| 学習曲線で使った 3 データセット | three cell lines | **three experiments, two cell lines (K562 and THP-1) and three perturbation modalities (CRISPRa, CRISPRi and Cas13d)** |

Norman2019 = K562 CRISPRa、Replogle2020 = **K562** CRISPRi、Wessels2023 = THP-1 Cas13d。
細胞株は 2 つしかない。本文 1 箇所（旧 547 行）を修正。
Figure 6a の表は元から細胞株と摂動方式を正しく並べていたため変更不要。
**監査対象 17 本がすべて Norman2019 を使うという記述は維持した**（Figure 1c, Abstract, Discussion の限界）。

### M.5 加法ベースラインの定義を 6 区分に分解（指示 §2.5）

修正前は `results/phase5/t03b_additive_baseline_definition.tsv` の
「うち定義が加法でない（取り違え）= 5」をそのまま「mis-defined 5 件」と書いていた。
この 5 件は性質の異なる 3 種類を混ぜている。Phase 7 で次のように数え直した
（分母は「何らかの『加法的』基準を持つ」10 / 17 論文）:

| 区分 | 件数 | 論文 | 根拠 |
|---|---|---|---|
| (1) 正しく定義されている（対照＋単独効果の和） | 3 | 02 GEARS, 08 Scouter, 15 scGenePT | `t03b` |
| (2) 単独の**平均** | 1 | 01 CPA | `docs/audits/01_CPA.md` |
| (4) **埋め込み空間**での加法 | 1 | 14 GenePert | `docs/audits/14_GenePert.md` |
| (5) 観測値の**集約の仕方が違う**（片方の guide 向きのみ） | 1 | 13 biolord | `docs/phase4b_ablation_audit.md` §2.3 |
| (3) 加法だが**未観測条件を補完して拡張** | 1 | 11 TxPert | `results/phase6/11_TxPert/` |
| (6) **定義・実装を確認できない** | 3 | 04 scGPT (LR), 09 scLong (ALM), 17 SAMS-VAE (naive linear) | `docs/audits/09_scLong.md` ほか |

主な訂正:

- **09 scLong の ALM を「誤った加法モデル」と断定しない。** ALM の定義は本文・Supplementary・
  公開コードのいずれにも無い（`docs/audits/09_scLong.md`）。「確認できない」に移した。
  報告値 MSE 0.135 と我々の Additive-Single 0.069 の差は記録するが、
  この差を「定義が間違っているから」と帰属させない。
- **11 TxPert を「不当に弱いベースライン」と結論づけない。** global mean Δ による補完は、
  同一条件でゼロ代替と比較すると **ベースラインを改善する**（+0.0431, CI [+0.0147, +0.0715]）。
- **0.8673 → 0.9176 は評価条件集合の違いを伴う**ので、補完処理の純粋な効果として解釈してはならない。
  補完規則だけを切り分けるのは上記の対応のある +0.0431 の比較である。この但し書きを本文に明記した。
- 「mis-defined」の数え直し: **5 → 3**（確認できない 2 件を除外し、TxPert を別区分に移した）。

Figure 3a も 4 区分から **5 区分**に描き直した（`make_figures.py` の `segs`、
`EXTENDED` / `UNDETERMINED_EXTRA` による再分類。`assert len(mis)==3 and len(ext)==1 and len(unk)==3` で固定）。

### M.6 非加法的効果と測定ノイズの表現を弱めた（指示 §2.6）

| 修正前 | 修正後 |
|---|---|
| "Non-additive effects are not noise" | "not accounted for by cell-sampling error alone" |
| "Measurement noise does not explain the result" | "Cell-sampling error does not account for the residual" |
| "All remaining signal is in principle predictable" | 削除。代わりに 2 つの留保を明記 |

明記した留保:

1. ここで推定したノイズは主として **同一実験における細胞のサンプリング誤差**である。
   Norman2019 は単一のプール型スクリーンであり、**独立した生物学的レプリケートが無い。**
   バッチ・コンストラクト由来の変動は検出限界以下（≤ 0.006）だったが、細胞サンプリング誤差と
   分離できていない（`results/phase4/noise_ceiling/fig2_batch_and_construct.png`）。
   したがって本研究の信頼性の値とノイズ床は**楽観的**である。
2. ノイズ補正後の ‖ε‖² が 131 / 131 で正であることは**点推定の記述**であり、
   **全 131 組で統計的有意性を確認したことではない。**
3. **ノイズ床を超える信号があることは、未観測条件からそれを予測できることを保証しない。**
   ノイズ床は技術的変動・バッチ変動を含んでいない。

Figure 5 の軸ラベルも "reliability between two **independent** half-samples" →
"reliability between **cell** half-samples" に変更した（「independent」は独立レプリケートと誤読される）。

### M.7 遺伝子加法空間と低ランク構造（指示 §2.7）

Phase 6 の値を採用: 直交分解で **77.70% / 22.30%**、cross-fit スコア差 **0.1337**。

**数式と文章の不一致を修正した。** `scripts/phase6/lowrank_orthogonal_decomposition.py`
（38–44 行、85–89 行）を読んで確認した実際の定義は次のとおり:

- `M` は **131 × 73** の二値デザイン行列（組み合わせ × 摂動された遺伝子）
- `Q = Um[:, :71]` は col(M) の正規直交基底、`rank_of_design_M = 71`
- `Π = QQᵀ` は **組み合わせ軸**に作用する。**発現軸ではない。**
- 等方性ノイズ下の帰無値は 71 / 131 = **0.5420**（`lowrank_verification.json`）

修正前の本文は部分空間を「発現ベクトル空間における主効果の部分空間」と読める書き方をしていた。
修正後は E が 131 × 5,045、X が 131 × 73 であることと、部分空間が **col(X)（組み合わせ空間、ランク 71）**
であることを数式で明示した。あわせて、低ランク近似 / 観測済み条件への縮約 / 未観測条件への予測 を
区別して書いた（in-sample・cross-fit・held-out を別の量として報告）。**新規モデルの開発は行っていない。**

### M.8 事前登録に関する表現（指示 §2.8）

本計画は **外部の事前登録サービスに登録していない。** したがって "pre-registered" は使わない。

| 修正前 | 修正後 | 件数 |
|---|---|---|
| pre-registered | pre-specified analysis plan / pre-specified evaluation criteria / documented before the corresponding analyses | manuscript.md 12 件、supplementary_methods.md 4 件、figure_legends.md 1 件、Figure 3b の図中ラベル 1 件 |

**1 件のみ残した**: `@shoeibi2026prereg` という**他研究**の "pre-registered replication categories" を
指す箇所。これは当該研究の正しい記述である。

本文に「外部サービスへの登録は行っていない」ことを明記し、計画の改訂履歴（v0.2 で判定基準、
v0.4.1 で後続の解析を追加）を示して、**追加解析を当初の計画と区別**した。

### M.9 その他の過剰な主張の削除（指示 §2.9）

削除・修正した主張:

- 「すべての原著ベンチマークを完全に再現した」→ 実際は Axis A（実装の出所）と Axis B（結論が再現したか）の
  2 軸で、両軸とも clean なのは 6 / 17（Figure 2a, 2b）。
- 「原著と完全に同一条件で比較した」→ 維持できた条件と、できなかった条件を区別して記述。
- 「加法モデルが原理的にすべての未知遺伝子に適用できない」→ これは**分割の性質**であって、
  加法モデル一般の性質ではない。その旨を明記。
- 「既存モデルは遺伝子間相互作用を一切学習していない」→ 削除。
- 「データを拡充すれば複雑なモデルが必ず勝つ」→ 削除（シミュレーションで勝つのは 111 設定中 24、
  うち相互作用の学習に相当するのは 1 設定のみ）。
- 「現在の全ベンチマークで学習曲線が飽和していない」→ 測定した 3 データセットの測定範囲内での記述に限定。
  範囲外への外挿は行っていないと明記。
- 「RBA という研究形式自体が新規である」→ 削除。研究形式そのものの新規性は主張しない。

**Additive-Single の適用条件と Additive-Regression の識別可能性を別々に記述した**:

- Additive-Single: 両方の単独摂動**と対照**が学習範囲にあることが必要（実質 `combo_seen2`）。
- Additive-Regression: 学習デザイン行列において対象行が **OLS 推定可能**であることが必要。

`results/phase5/t04b_applicability_per_paper.tsv` によれば、両者の適用率は **17 論文中 16 論文で一致**する。
唯一の例外は **08 Scouter**（Single 71/71・0/48・0/6 に対し Regression 71/71・44/48・4/6）。
初稿では「Regression の方が適用範囲が広く、より多くの判定を覆す」と書いていたが、**これは誤り**。
Regression がより多くの判定を覆すのは適用範囲が広いからではなく、
**両方が適用できる条件において、より精度の高い推定量だから**である。この点を訂正した。

---

## N. Phase 7 追加改訂（残存査読コメントへの対応、2026-12-27）

対象: `docs/phase7/referee_review.md` の全 37 件（Major 10 / Moderate 11 / Minor 16）。
対応表は `docs/phase7/final_response_to_reviewers.md`。改訂前のコミットは `9175964`。

### N.0 件数の訂正（本報告自身の訂正）

**前回の報告 `docs/phase7_final_report.md` §7 は「Major 4 件 + Moderate 11 件」と記載していたが、
これは誤りである。** 実ファイル `docs/phase7/referee_review.md` §1 には M-1 から M-10 までの 10 件が
Major として記載されている。前回対応したのは M-1〜M-4 の 4 件のみで、M-5〜M-10 は未対応のまま
「Major は対応済み」と書かれていた。本フェーズで残り 6 件を含む全件を照合した。

### N.1 本フェーズで訂正した原稿側の誤り

| # | 修正前 | 修正後 | 根拠 |
|---|---|---|---|
| N.1.1 | 「提案手法を含む 13 pack の順位逆転率は 4.0%–29.2%、プール 12.2%」 | 「**14 packs from the 13 studies**、3.98%–29.20%、プール 12.21%」 | `results/phase4/metric_audit/rank_changes.tsv.gz`（14 GenePert が 2 pack） |
| N.1.2 | 「06 GeneCompass の pack は加法ベースラインと参照モデルのみを含む」 | 「06 の pack は**比較手法 GEARS を含む**。参照モデルのみなのは 09 scLong と 10 PertAdapt」 | 同上（pack 別の手法集合） |
| N.1.3 | 「置換は比較の床を『相関 0』に固定する（置換しなければ負の値になるはず）」 | 「対象条件は全件未定義（107/107 等）であり、置換しなければ**値が存在しない**。置換はスコアを下げるのではなく**作り出す**」 | `nan_to_zero_affected_methods.tsv` の `mean_excluding_nan` が 15/15 行で未定義 |
| N.1.4 | 「GEARS's own Figure 2f normalises by the No-Perturb model, so the model supplying the denominator is the sole target of the substitution.」 | **当該文を削除。** 置換は `m != 'mse'` 分岐内のみで、Fig. 2f（正規化 MSE）への影響は**厳密に 0**。動いた公表値は 1 つも特定できていない | `gears/inference.py` の 18 箇所を 1 箇所ずつ確認、`results/phase7/nan_to_zero_impact.tsv` |
| N.1.5 | 「in our 15 evaluation packs」 | 「the **14** evaluation packs that carry a top-20 DE gene list」 | `results/phase7/evaluation_pack_inventory.tsv`（15 は 15 *行* の取り違え） |
| N.1.6 | 「22 of the 113 combinations have at least one variant positive」（条件特異的な予測能力の証拠として提示） | 「**23** of the 113 … 帰無期待値は **27.59 ± 3.32** で、これを**上回らない**」 | `results/phase7/posthoc_positive_null_expectation.tsv`（200 回の条件スワップ帰無） |
| N.1.6 の訂正（§O.1） | 上記の修正時に「neither count exceeds chance」と書いたが、**変種数 13/14 は帰無を超えている**（帰無 5.68 ± 1.44、最大 11、0/200） | 「変種数は帰無を超え、組合せ数は超えない」と分離 | 同上。詳細は `docs/phase7/final_correction.md` |
| N.1.7 | 「Batch- and construct-level variation was below the detection limit (≤ 0.006)」 | 「バッチ ≤ **0.011**、構築物 ≤ **0.002**（相関差）。相対 L2 では対照平均で **1.97 倍**のバッチ成分が見える」 | `results/phase7/batch_construct_variation_definition.tsv`。0.006 の出所は**未確認** |
| N.1.8 | 「原著の主要尺度の識別比 0.11–0.66」 | 「主要尺度が本表に現れる 9 pack で **0.07–0.77**（pooled・mean では 0.18–0.55）」 | `nochange_discrimination.tsv.gz` × `primary_metric_mapping.tsv` |
| N.1.9 | 「8,624 中 2,267（26.3%）が非識別基準を満たす」 | 同左に加え「解釈可能な **6,700 行**に限ると **33.8%**」 | 同上（`ratio_interpretable` 列） |
| N.1.10 | 「加法ベースラインは相関天井の 91–97% に達する」（分母なし） | 「この範囲は加法値を天井と突き合わせられた **2 本（03 AttentionPert, 04 scGPT）**。16 SC-MAMBA2 は自手法のみで 0.63–0.74」 | `ceiling_vs_methods_summary.tsv` |
| N.1.11 | 「so no rate in this paper is computed over "the studies that worked"」 | 制限分母を使う箇所があることを認め、「制限分母を与えるときは分母・論文名を明示し、監査全体の率としては提示しない」という規則として述べ直した | 査読 M-2 / M-3 |
| N.1.12 | 05 scFoundation の遺伝子クラスター区間が 0 をまたぐことが未開示 | Results 3 の感度解析段落に明記 | `results/05_scFoundation/paired_differences.tsv`（既計算） |
| N.1.13 | Supplementary Methods 見出し「S6.5 Pre-registered operationalisations」 | 「S6.5 Operationalisations specified in advance」 | 外部の事前登録サービスには登録していない（Phase 7 §2.8） |
| N.1.14 | Fig 2c 凡例「04 scGPT reaches 12%」 | 「04 scGPT reaches 12.1% (14 of 116 conditions)」 | 本文と桁を統一（Minor 14） |
| N.1.15 | Fig 4a 凡例「73% of combinations are negative」 | 「72.5%」 | 本文と統一（Minor 4） |
| N.1.16 | Fig 5c 凡例「92% over all genes」 | 「91–92% over all genes」 | 実測 0.9132–0.9242（Minor 5） |
| N.1.17 | Fig 4d 凡例「77.70% of ε … a decomposition of the **observed** matrix」 | 「77.70% ± 0.15 of the ***noise-corrected*** ‖ε‖²（76.62% / 23.38% uncorrected）」 | 査読 M-6(d)。凡例と本文で量が入れ替わっていた |
| N.1.18 | 「+0.320 × 10⁻² RMSE; unpaired interval [−0.090, +0.750]」 | 「+0.0032 RMSE; unpaired interval [−0.0009, +0.0075]」（同じ節の 3.73/4.16 と同一スケール） | Minor 6 |
| N.1.19 | 「(90/254/32 on the diagonal)」（説明なし） | 「90 `combo_seen2`, 254 `combo_seen1`, 32 `combo_seen0`」 | Minor 7 |
| N.1.20 | 「187 cells」（適用対象の内訳なし） | 「187 cells … 39 not applicable, 148 applicable, of which 2 undetermined」 | `results/phase4/ablation_audit/ablation_inventory_all.tsv` を 11 列 × 17 行で集計（Minor 9） |
| N.1.21 | ε=0 帰無が 0.56 / 0.58 / 0.583 / 0.533 と混在 | 2 つの別々の null として書き分け（シミュレーショングリッド単一実行 0.533/0.56、合成対照 21 反復の平均 0.415・最大 0.583） | Minor 10。Supplementary Methods S11.5 も同じ書き分けに統一 |
| N.1.22 | Data availability に Wessels2023 の識別子なし | 「Wessels2023 (GEO GSE213957, obtained through scPerturb v1.4, Zenodo 13350497)」 | `results/phase4/learning_curve/dataset_inventory.tsv` 18 行（Minor 12） |
| N.1.23 | 無番号の表 4 つ + 単独の「Table 2」 | Table 1〜5 に番号を振り直し（1 = 三事象、2 = 加法ベースライン分類、3 = 7 つの説明、4 = 推奨報告、5 = 6 デザイン比較） | Minor 2。`tests/test_phase6.py::test46` も更新 |
| N.1.24 | Supplementary Table / Figure への本文参照が 0 件 | 本文 24 箇所に S1/S1b/S1c/S2a/S2b/S2c/S3/S4a/S4d/S5/S5b/S5c/S5d/S6/S6b/S7a/S7b/S7c/S7d/S8/S9/S10 と Supplementary Figure 8 の参照を付した | Minor 1 |

### N.2 新たに追加した解析（新規 GPU 計算なし、CPU のみ）

| 追加 | 内容 | 出力 |
|---|---|---|
| 主要判定のクラスター化再推定 | 全 17 本（計算できたのは 12 本）の主要比較を、組合せ bootstrap と遺伝子クラスター bootstrap で再推定 | `results/phase7/verdict_robustness.tsv`, `scripts/phase7/verdict_robustness.py`, Supplementary Table S4d |
| 識別比のスライス別再集計 | 指標 × subgroup × gene set × 集計の 1,286 スライス | `results/phase7/nochange_discrimination_by_slice.tsv`, Supplementary Table S6b |
| evaluation pack の棚卸し | 18 pack の定義・所属・手法集合 | `results/phase7/evaluation_pack_inventory.tsv`, Supplementary Table S6c |
| NaN→0 置換の定量 | 置換あり/なしの正規化 MSE | `results/phase7/nan_to_zero_impact.tsv` |
| 事後探索の帰無期待値 | 条件スワップ帰無 200 回 | `results/phase7/posthoc_positive_null_expectation.tsv`, Supplementary Table S7d |
| ベンチマーク設計のクロス表 | 論文 × 前処理 × 分割生成 × subgroup × 主要尺度 × 評価関数 | `results/phase7/benchmark_design_crosstab.tsv`, Supplementary Table S1c |
| 低ランク解析の未記載値の確定 | 負固有値 3.16%、± の定義、R²_∥/R²_⊥ | `results/phase7/lowrank_reported_values_check.tsv` |
| バッチ変動の定義の確定 | 推定量と実測の上限 | `results/phase7/batch_construct_variation_definition.tsv` |
| ノイズ天井の estimand の確定 | 分散分解による減衰上限であることの確認 | `results/phase7/noise_ceiling_estimand.tsv` |

### N.3 Abstract の改訂履歴

307 語（`9175964` 時点） → スコープ語を 4 点挿入して 314 語 → 圧縮して **249 語**。
Genome Biology の「Abstract は 250 語以内・構造化」のうち語数は満たす。構造化見出しは付けていない
（投稿先を確定しない方針のため、投稿時の整形作業として残す）。

---

## O. Phase 7c 訂正（帰無分布の解釈、2026-12-27）

### O.1 Phase 7b の訂正そのものの誤り

Phase 7b（§N.1.6）で、事後探索の結果を条件スワップ帰無と突き合わせて本文を書き換えた際、
**「so neither count exceeds chance」と書いたが、これは誤りである。**

`results/phase7/posthoc_positive_null_expectation.tsv` の 6 つの評価量のうち、
**帰無を上回らないのは組合せ数（`n_cond_pos`）だけ**である。

| 評価量 | 観測 | 帰無 平均 ± SD | 帰無 最大 | 帰無 ≥ 観測 | 帰無を超えるか |
|---|---:|---:|---:|---:|---|
| 少なくとも 1 条件で正の変種数（/14） | 13 | 5.68 ± 1.44 | 11 | 0/200 | **超える** |
| 少なくとも 1 変種が正の組合せ数（/113） | 23 | 27.59 ± 3.32 | 38 | 187/200 | **超えない** |
| 正の 手法 × 条件 行数（/968） | 120 | 38.79 ± 5.06 | 55 | 0/200 | **超える** |
| 陽性組合せあたりの陽性行数（集中度） | 5.217 | 1.410 ± 0.128 | 1.840 | 0/200 | **超える** |
| pooled ε R² > 0 の遺伝子数（/5,045） | 76 | 0.00 ± 0.00 | 0 | 0/200 | **超える** |

誤りの出所は `docs/phase7/denominator_recompute.md` の解釈項目 3 で、観測の 13 が帰無分布の外に
あることを書いていなかった。TSV の `frac_null_ge_observed` 列は当時も 0.0 であり、照合すれば分かる誤りだった。

### O.2 訂正内容

| ファイル | 修正 |
|---|---|
| `manuscript/manuscript.md` Results 5 | 「which two of its three results do not clear」→「which one of its two counts does not clear」。「so neither count exceeds chance」→「The variant count clears the null — 13 exceeds every one of the 200 draws, whose largest value is 11 — while the combination count does not」。「The gene-level result is the one that clears the null decisively」→「clears it by the widest margin」 |
| `manuscript/supplementary_methods.md` S9.3 | 条件スワップ帰無の定義を TSV の `null_definition` / `scan_set` 列と `scripts/phase7/posthoc_null_expectation.py` に一致させて追記。**968 行と 113 組合せが別の単位であること**、derangement であること、seed、走査集合の出所、**「0/200」を p 値 0 と書かないこと**を明記 |
| `docs/phase7_final_revision_report.md`, `docs/phase7/final_response_to_reviewers.md`, `docs/phase7/denominator_recompute.md`, `docs/claim_evidence_matrix.tsv`（C84）, `docs/progress.md` | 同じ誤解を含む記述を訂正 |

図凡例には当該帰無の記述が無いため変更していない。**実測値・集計ファイル（`results/`）は変更していない。**

### O.3 主要結論への影響

**無い。** 変わったのは事後探索の読み方だけで、E1 7/17・10/17、E2 9/17・10/17、E3 厳格 0/16・1/16、
**14 変種すべての ε 予測スキルが負であること**、低ランク性、学習曲線、ノイズ天井はいずれも変更していない。
訂正の向きは事後探索の結果をやや強く読むものであり、加法モデルに有利な向きではない。
詳細は `docs/phase7/final_correction.md`。
