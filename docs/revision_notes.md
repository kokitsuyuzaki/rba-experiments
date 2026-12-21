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
