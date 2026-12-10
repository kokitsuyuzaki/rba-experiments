# Phase 1 Report — 計画改訂・追加候補調査・環境構築・テンプレート・加法モデル検証

Date: 2026-12-10 / Author: Claude Code（統括エージェント）+ 候補調査サブエージェント 7 体
Status: **Phase 1 完了（§10 の未実施事項を除く）。Phase 2 には進んでいない。**

---

## 1. Phase 0 からの修正点

詳細は `docs/revision_notes.md`。要点:
- `docs/experiment_plan.md` を **v0.2** に改訂（ユーザー承認待ち）:
  - 有意差と同等性を区別（「明確な差を確認できない」≠「同等」。同等性は事前設定マージンによる TOST のみ）。順位逆転（点推定）と有意差を別記録。
  - 適用率 20% 閾値を撤廃。全条件数・適用数・適用率・適用条件上の精度・不確かさを報告。0 件のみ比較不能。
  - 再現性は記録項目（報告値・再現値・絶対/相対差・双方の反復間変動・順位・結論・逸脱）＋ 5/10/20% の感度分析（便宜的閾値と明記）。実行不能（非公開／計算資源）と不一致を区別。
  - Additive-Single と Additive-Regression を独立に報告・判定（test 上で良い方を選ばない）。λ は train 内部 5-fold CV（多重摂動条件で fold、全遺伝子 MSE）。
  - Additive-Regression の適用可否はデザイン行列の行空間による推定可能性で判定。
  - 不確かさは split / seed / test 条件 / 遺伝子共有の階層を明示（対応のある差、split 単位、遺伝子クラスター bootstrap）。
  - 論文とコードの不一致の扱い、独自再実装の区別、No-Change / Train Mean 参照モデル、追加候補の 4 採用基準、摂動ラベル順序の扱い。
- `CLAUDE.md` に `/data`・Conda の運用、日本語でのやり取り、v0.2 の要点を追記。

## 2. 追加文献調査の結果

詳細: `docs/candidate_screening.md`、個別監査 `docs/literature/candidates/C01–C07`。正式コホートは変更していない（11 論文のまま）。

| 候補 | 採否案 | 要点 |
|---|---|---|
| scLAMBDA（C01） | 採用推奨 | Norman・GEARS 型分割で GEARS/scGPT/GenePert と比較。加法比較なし。GPU 小 |
| biolord（C02） | 採用推奨（特殊例） | 組合せ予測が出力空間での単独効果の和。0-unseen では Additive-Single と同一式 |
| GenePert（C04） | 採用推奨（注意） | 条件単位 5-fold CV。λ を test fold で選択。GEARS 値は引用のみ。CPU のみ |
| scGenePT（C06） | 採用推奨 | cell-gears 0.0.2 分割、seen 別の表あり。seen 0/2 で mean・random が上回る |
| SC-MAMBA2（C05） | 保留推奨 | 図のみ・公開コードが動かない見込み・数値生成コード特定不能 |
| SAMS-VAE（C07） | 採用推奨（尺度注意） | IWELBO は加法モデルに定義不能、ATE-Pearson は可 |
| scELMo / GeneMamba | 情報不足 | 転用または記載不足 |
| GenBio FM 論文 / GPerturb | 除外 | 単独摂動のみ / 細胞ランダム分割 |

全候補とも原著で加法モデルとの定量比較なし。計算資源は `docs/candidate_screening.md` §2。

## 3. AWS 環境の構築状況

詳細: `docs/resource_plan.md` §0。

| 項目 | 結果 |
|---|---|
| ディスク識別 | `lsblk`/`blkid`/`wipefs -n`/`findmnt`/`/dev/disk/by-id`（EBS volume ID）/IMDS block-device-mapping で、研究用 EBS = vol-0d7e441eb9675f00d、root = vol-0d97d9f85ff5bfd9e、instance store = nvme2n1/3n1 を区別。デバイス名ではなく by-id パスで操作 |
| 研究用 EBS | ユーザー承認後、ext4 でフォーマットし `/data` にマウント。UUID で fstab 登録（`nofail`）、`findmnt --verify` 合格。未マウント時の書き込み防止に `chattr +i /data` |
| NVIDIA ドライバ | ユーザー承認後、Ubuntu 公式 620-server open（620.70.06、ビルド済みモジュール）を導入。**再起動は不要だった**（nouveau が GPU 未バインドのため `modprobe nvidia` で有効化）。`nvidia-smi`: L40S 46,068 MiB, CC 8.9 |
| PyTorch から GPU | `rba-gpucheck` 環境（torch 2.7.1, CUDA runtime 12.6）で認識、4096² 行列積 OK |
| Miniforge | `/data/conda/miniforge3`（26.9.4-2, sha256 検証）、envs/pkgs も `/data/conda` 以下 |
| 共通環境 | `rba-jupyter`, `rba-additive`, `rba-gears-split`, `rba-gpucheck`（`envs/*.yml` と `*.lock.yml`） |
| Jupyter | 外部公開なし。127.0.0.1 で起動し SSH ポートフォワード経由（手順は resource_plan §0） |
| 使用容量 | /data 22 GB、root 3.6 GB |

## 4. Notebook テンプレートの仕様

`templates/RBA.ipynb`（29 セル、kernel `rba-additive` でスモークテスト実行済み）。
- 16 セクション（Paper Information … Summary）＋ §0 Setup。
- §0 で `/data` のマウント確認、`CONFIG`（結果に影響する全設定）、`cached()`（名前・入力・設定・seed のハッシュをキーに pickle 保存、由来 json に入力・seed・git commit・作成時刻・所要時間を記録）、標準出力表 `REPRO`, `APPLIC`, `CLAIMS`, `DEVIATIONS`, `UNCONFIRMED`, `TIMING`。
- §4 で実行環境（Python, 主要ライブラリ, torch/CUDA, GPU, ドライバ）を自動取得。
- §8 `repro_table()` が報告値・再現値・絶対差・相対差・5/10/20% 判定列を作る（便宜的閾値）。
- §11 適用率（原著定義サブグループと実際の train 観測を区別）、§14 判定表の列定義（加法モデル別、有意方向・順位逆転・TOST・判定）。
- §16 `save_outputs()` で `results/<NN>_<Method>/*.tsv`, `environment.json`, `config.json` を保存。
- 前処理・分割・評価は論文ごとに書く（テンプレートは構造のみ）。独自クラス・フレームワークは作っていない。

## 5. 加法モデルの実装

`scripts/rba_additive.py`（関数のみ、NumPy/pandas）。
| 関数 | 内容 |
|---|---|
| `canonical_condition` / `canonicalize_index` | 条件ラベルを正準タプルに（`A+B`=`B+A`, `A+ctrl`=`ctrl+A`=`(A,)`）。`ordered=True` で順序区別。正準化で衝突した場合はエラー |
| `pseudobulk` | 細胞×遺伝子行列から条件平均（スケールは変更しない） |
| `assert_disjoint` | train と test の条件の重複を検出（対照は除く） |
| `fit/predict_additive_single` | 対照 + 単独効果の和。単独が無い条件は NaN・適用不能 |
| `design_matrix`, `estimable` | 切片 + 遺伝子指示変数。予測ベクトルが学習デザインの行空間にあるかで推定可能性を判定 |
| `fit/predict_additive_regression` | リッジ（切片は無罰則、λ=0 は最小ノルム最小二乗）。λ は train 内部 CV（多重摂動条件で fold）。推定不能な条件は NaN。λ・選択方法・CV 損失・ランクを記録 |
| `applicability_table` / `applicability_summary` | 条件ごと・サブグループごとの適用可否と適用率 |

## 6. 合成データによる検証

`tests/test_additive.py`（pytest, 9 件）と `notebooks/00_additive_validation.ipynb`（実行済み出力付き）。
合成データ: 摂動遺伝子 6 × 応答遺伝子 12、単独・二重・三重・四重、既知主効果・既知相互作用、ノイズなし/あり。参照値は NumPy の直接計算。

| Test | 内容 | 結果 |
|---|---|---|
| 1 | 完全加法・ノイズなし: 両モデルが真値を回復 | **合格**（最大誤差 Single 1.8e-15, Regression 1.4e-14; CV が λ=0 を選択） |
| 1b | 細胞ノイズあり（400 細胞/条件）: 標準誤差の 5 倍以内で回復 | **合格** |
| 2 | 非加法: Single の残差が埋め込んだ相互作用と一致（相互作用なしの組は残差 0）。train 組合せに相互作用がある場合の Regression を NumPy lstsq と照合 | **合格**（誤差 < 1e-10） |
| 3 | 未知遺伝子を含む条件を両モデルとも適用不能と判定 | **合格** |
| 4 | 単独 A 欠落でも {B, A+B} から β_A を識別できるケース（Regression のみ適用可・真値回復）と、A・D が常に同時出現で識別不能なケースを区別 | **合格** |
| 5 | test の発現値を乱数に置換しても学習結果・λ・CV 損失・係数・予測が不変。train に test 条件を混ぜると `assert_disjoint` が検出 | **合格** |
| 6 | `A+B`=`B+A`、`A+ctrl`=`ctrl+A`、`ordered=True` で区別、正準化衝突をエラー化 | **合格** |
| 7 | 三重・四重摂動で両モデルが真値を回復 | **合格** |

再実行: `/data/conda/envs/rba-additive/bin/python -m pytest -q tests/`

## 7. GEARS 分割の検証結果

詳細: `docs/gears_split_check.md`、数値: `results/phase1/gears_norman_split/`。
GEARS 版 Norman（Dataverse 6154020, 169 MB zip, md5 記録）を取得し、**cell-gears 0.1.2 の公式コードを無修正で**使って seed 1–5 の simulation split を生成した（学習なし）。

- GO フィルタ後 89,357 細胞・5,045 遺伝子・277 条件（単独ラベル 148、組合せ 128）。47 遺伝子は `A+ctrl` と `ctrl+A` の両ラベルを持つ（常に同じ set）。
- test サブグループ（seen0/seen1/seen2/unseen_single）: seed 1 = 9/43/19/36 … seed 5 = 3/56/18/40。
- **combo_seen2 の加法モデル適用率**: train のみで 47–94%（9–15/16–19 条件）、train+val で 100%。不適用の組合せは、構成遺伝子が第 2 段階で validation に移り **train に全く現れない**。GEARS の「seen2」定義と実際の学習データの観測状況は一致しない。
- combo_seen0/1・unseen_single は全 seed で適用 0 件 → 加法比較不能。
- デザイン行列は全 seed・両情報範囲でフルランク（train: 69 パラメータ、train+val: 77）。本分割では Regression の適用集合は Single と一致。
- 文献との整合: 03 AttentionPert の Split 1（9/52/18）と不一致。一方、scGenePT 公開の cell-gears **0.0.2**（GO フィルタなし）分割は 9/52/18 で AttentionPert と一致 → 版と GO フィルタの違いが原因と推定（未確認）。**分割は論文ごとに原著環境で再生成する必要がある。**

## 8. 監査台帳

- `docs/audit_registry.tsv`: 列を追加（`split_check_phase1`, `applicability_measured`, `reported_values_source`）、状態列を先頭に。
- `docs/registry/`: `paper_dataset.tsv`（論文×データセット）、`paper_figure.tsv`（論文×Figure/Table）、`paper_split_metric.tsv`（論文×図表×分割×尺度×サブグループ。報告値・再現値・加法 2 種の判定を別列）、`README.md`（規則）。

## 9. 発生した問題とその対応

| 問題 | 対応 |
|---|---|
| ディスク名だけでは対象を特定できない | EBS volume ID（by-id）と IMDS、wipefs/blkid で識別し、by-id パスで mkfs |
| nouveau 読み込み中で再起動が必要と予想 | GPU に未バインドだったため modprobe で有効化。再起動なし |
| `PertData.load()` が全細胞の PyG グラフ（大容量）を作る | 分割に不要なため、load の読み込み・GO フィルタ部分のみを同じ順序で実行（分割関数は無修正）。逸脱として記録 |
| GEARS 版 Norman の単独ラベルの向き（`A+ctrl`/`ctrl+A`） | 計画 v0.2 §5.0 に扱いを明記（学習は同一遺伝子として統合、評価は原著の条件リストどおり） |
| GEARS の分割 pkl のファイル名が cell-gears 0.0.2 と 0.1.2 で同一で、既存ファイルが黙って読み込まれる（C05 監査で判明） | Phase 1 の 0.1.2 分割を共有 raw から `/data/rba/processed/phase1_gears_split_cellgears0.1.2/` に退避。今後は版ごとに別ディレクトリ |
| GEARS 分割が論文の記載と一致しない（03） | 原因候補を記録（0.0.2 vs 0.1.2、GO フィルタ）。Phase 2 で原著環境で確認 |
| L40S（sm_89）で古い CUDA（例: CPA の cu102）の PyTorch が動かない可能性 | resource_plan §0 に注意として記載。Phase 2 で判断 |

## 10. 未実施・未確認事項

未実施（Phase 1 の範囲内で残ったもの）:
- なし（指示された成果物はすべて作成。experiment_plan v0.2 はユーザー承認待ち）。

未確認:
- GEARS 原著 Fig. 2f を生成した GEARS バージョン・データ版。GEARS 版 Norman の正規化方法。
- 03 AttentionPert / 04 scGPT / scGenePT の分割を各原著環境（cell-gears 0.0.x）で再生成した場合の一致。
- 古い CUDA の PyTorch が L40S で動くか（論文ごとに Phase 2 で確認）。

## 11. ユーザーの判断が必要な事項

1. **experiment_plan v0.2 の承認**（特に §5.2 λ 選択の損失、§7 不確かさの方法、§8 判定表）。
2. **加法モデルの主解析の情報範囲**: train のみ（現案）か train+val か。GEARS では combo_seen2 の適用率が 47–94% vs 100% と大きく異なる。
3. **追加候補の採否**（§2 の表、`docs/candidate_screening.md`）。
4. **評価尺度が加法モデルに定義できない場合の判定**（例: SAMS-VAE の IWELBO）。現行 v0.2 の判定語彙に無い。案: 「判定不能（尺度が加法モデルに定義不能）」を追加。
5. **同等性マージン**を設定するか（設定しない場合、同等性は一切主張しない）。
6. Phase 0 から継続: ライセンス（TxPert EULA、scFoundation 重み）、有料本文 PDF の提供（scGPT, scFoundation）、著者への問い合わせ。

## 12. Phase 2 の具体的な作業案（承認後）

1. **軽量・基盤となる論文から着手**: 02 GEARS → 03 AttentionPert → 08 Scouter →（承認されれば biolord, scLAMBDA）。GPU 負荷が小さく、GEARS 系の分割・評価コードを確立できる。
2. 各論文で: 原著環境の `envs/<Method>.yml` 作成 → 原著版で分割を再生成し文献値と照合 → 小規模テスト（1 seed・少エポック）→ 本番再現 → `REPRO` 記録。
3. 02 GEARS: cell-gears の原著時バージョン特定、Fig. 2f（normalized top-20 DE MSE）と Supp Table 6 の再現、5 seeds。
4. GPU キュー: 1 枚を逐次使用。09 scLong・10 PertAdapt は最初に VRAM 実測。05 scFoundation は長時間（数 GPU 日）のため後半。
5. 01 CPA: L40S で cu102 系が動かない可能性 → 最小限の環境更新案をユーザーに提示してから実施。
6. 再現が終わった論文から Phase 3（Baseline Audit）に進む許可をもらうかは、ユーザー/ChatGPT の判断に従う。
