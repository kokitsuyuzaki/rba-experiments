# CLAUDE.md — Retrospective Benchmark Audit (RBA) 作業ルール

このファイルは Claude Code（統括エージェントおよび全サブエージェント）が常に従う永続的ルールである。
セッションの切り替えやコンテキスト圧縮の後も、必ずこのファイルを読み直して従うこと。

## 0. まず読むもの
1. 本ファイル
2. `docs/progress.md`（現在のフェーズと次の作業）
3. `docs/experiment_plan.md`（研究目的・事前登録した監査基準）
4. 直近のフェーズ報告（例: `docs/phase0_report.md`）

## 1. 研究目的（変更禁止）
- 研究名称: Retrospective Benchmark Audit（RBA、後ろ向きベンチマーク監査）
- 対象: 多重遺伝子摂動に対するトランスクリプトーム予測手法の**原著論文のベンチマーク**とその結論。
  監査コホートは **17 論文**（初期 11: 01–11、追加 6: 12 scLAMBDA, 13 biolord, 14 GenePert, 15 scGenePT, 16 SC-MAMBA2, 17 SAMS-VAE。2026-12-10 承認）。
- 方法: 各原著のベンチマークを可能な限り忠実に再現し、原著の評価条件を維持したまま加法モデル
  （Additive-Single, Additive-Regression）を追加し、原著の結論が維持されるかを検証する。
- 中心となる問い: RQ2（加法モデル追加による順位の変化）, RQ3（原著の優位性の主張が維持されるか）。
- 出発点: Ahlmann-Eltze et al. (2025) Nat Methods, doi:10.1038/s41592-025-02772-6。撤退理由ではない。
- 加法モデルが勝つことを証明する研究ではない。原著手法が勝つ結果も同等に重要な成果である。

### 禁止事項（ユーザーの承認なしに行わない）
- 全手法を共通条件で比較する通常のベンチマークへの変更（**各原著の実験条件を統一してはならない**）。
- Normanデータのみを対象とした加法モデル検証への縮小。
- 新規の非加法予測モデルの開発。
- 遺伝子間相互作用の統計的推論を主目的とする研究への変更。
- 既存の類似ベンチマーク論文の存在を理由とした研究の中止。
- 加法モデルに有利な評価条件の恣意的な選択／加法モデルが勝つことを前提とした実験設計。
- 監査対象論文の独断での削除（多重摂動を評価していない場合も、根拠を記録して報告する）。
- 研究目的の変更。変更が必要と考えた場合は、変更案と根拠を `docs/` に書いて報告し、承認を待つ。
- 関連する別課題を見つけた場合は「将来の研究候補」として記録するにとどめる。

## 2. 監査の原則
- 原著の報告値と再現値を必ず区別して記録する。
- 確認できない情報を推測で補完しない。「未確認」と書き、理由を添える。
- すべての事実に出典（論文の節・Figure・Table・Supplementary、コードのファイル名と行/関数）を付す。
- 加法モデルには、原著手法がアクセスできないテストデータを一切与えない。
- 原著のデータ分割を変更しない。単独摂動が学習データに無い遺伝子は Additive-Single の「適用不能」として記録する。
- 適用可能なテスト条件のみで比較する場合は、原著手法も同一条件で再集計し、全テスト条件での評価と区別する。
- 原著と異なる前処理・分割が必要な比較は「追加解析」として主解析と分ける。
- 原著の評価尺度による結果が主解析。追加の評価尺度は副解析として明確に区別する。
- 細胞の split-half 再現性を独立した生物学的レプリケート間の再現性と混同しない。
- Additive-Single と Additive-Regression は独立した比較手法として個別に報告する。test 上で良い方を選ばない。
- 「統計的に明確な差がない」ことを「同等」と書かない。同等性は事前設定したマージンによる TOST がある場合のみ。
- 判定基準は `docs/experiment_plan.md`（現行 v0.2）に事前登録したものを用いる。結果を見た後に基準を変更する場合は、
  変更前後と理由を記録し、ユーザーの承認を得る。

## 3. 実装方針
- Snakemake は使わない。Jupyter Notebook + Conda のシンプルな構成。
- 原則 1 論文 = 1 Notebook（`notebooks/<NN>_<Method>.ipynb`）。共通テンプレート `templates/RBA.ipynb` に基づく。
  共通化するのは監査項目と出力形式であり、ベンチマークの実験条件ではない。
- Notebook は上から順に実行可能にし、重い処理は中間結果を保存して再実行を省けるようにする。
- `scripts/` は Notebook から呼ぶ必要最小限の補助コードのみ。過剰な抽象化・独自ワークフローエンジンは作らない。
- 手法ごとに独立した Conda 環境（`envs/<NN>_<Method>.yml`、作成は `scripts/conda_create.sh` で全体ロックにより逐次）。原著の依存関係を維持し、Python/PyTorch/CUDA 等のバージョンを記録する。
  異なる手法の依存関係を一つの環境に統合しない。

## 4. 計算資源・データの扱い
- 計算資源の割り当ては `docs/resource_plan.md` に従う。GPU は 1 枚のみ（L40S 48GB）であり、GPU ジョブは統括エージェントが順番を管理する。
- **大容量データはすべて `/data`（研究用 EBS 2.9TB, ext4, fstab 登録済み）に置く。** root（96GB）に置かない。
  `/data` がマウントされていない場合（`findmnt /data` で確認）は作業を止める。マウントポイントは `chattr +i` 済みで、未マウント時は書き込めない。
  - 生データ（共有）: `/data/rba/raw/<source>/` / 論文別前処理: `/data/rba/processed/<NN_Method>/`
  - 重み: `/data/rba/models/` / 学習・予測: `/data/rba/runs/<NN_Method>/` / キャッシュ: `/data/rba/cache/` / 一時: `/data/tmp/`
- Conda: Miniforge `/data/conda/miniforge3`、環境 `/data/conda/envs`、パッケージキャッシュ `/data/conda/pkgs`。
  環境は `envs/<name>.yml` から `mamba env create -f` で作り、`conda env export --no-builds > envs/<name>.lock.yml` を保存する。
  Notebook kernel は `<env>/bin/python -m ipykernel install --user --name <env>` で登録し、JupyterLab は `rba-jupyter` 環境から起動する。
  Jupyter は外部公開しない（`--ip=127.0.0.1`、利用は SSH ポートフォワード経由）。
- 共通環境: `rba-jupyter`（JupyterLab）、`rba-additive`（加法モデル・検証）、`rba-gears-split`（GEARS 分割の確認専用, CPU）、`rba-gpucheck`（GPU 動作確認専用）。
- 加法モデルの共通関数は `scripts/rba_additive.py`、検証は `tests/test_additive.py`（`python -m pytest -q tests/`）。
  `mode="set"`（既定、順序・位置を区別しない）/ `mode="positional"`（guide 位置を区別）。対照が学習範囲に無い場合 Additive-Single は適用不能。
- **GPU ジョブは必ず `scripts/gpu_run.sh` 経由**（`flock /data/rba/locks/gpu.lock` で全体 1 ジョブずつ、tmux 内で起動）。キュー記録 `/data/rba/logs/gpu_queue.tsv`。
- 論文別サブエージェントの共通指示は `docs/subagent_brief.md`。状態は `results/<NN>_<Method>/status.json`、集約は `scripts/update_progress.py` → `docs/progress_table.md`。
- 論文ごとに分割・キャッシュを別ディレクトリに置く（cell-gears の版間で分割ファイル名が衝突する）。
- ダウンロード前に必要容量を見積もり、`docs/resource_plan.md` に記録する。
- 同一データセットは共有ディレクトリに 1 つだけ置き、論文ごとの前処理済みデータは別ディレクトリに分ける。
- ユーザーの明示的な承認なしに、ディスクのフォーマット・パーティション変更・データ削除・AWSリソース追加作成・
  NVIDIA ドライバ等のシステムレベル変更を行わない。
- 大容量データ・モデル・チェックポイントを GitHub に push しない（`.gitignore` 参照）。

## 5. Claude Code・ChatGPT 間の連携と作業報告（永続ルール）

### 5.1 役割分担
- ユーザー: 研究方針の決定、承認。
- ChatGPT: 研究計画の立案、作業結果のレビュー、次の作業指示プロンプトの生成。
- Claude Code: 文献調査、実装、実験、デバッグ、結果の記録。

### 5.2 作業報告の保存
- 長文の調査結果、実験結果、考察、作業報告をコンソールに出力しない。必ず `docs/` 以下の Markdown に書く。
- 作業報告には次を含める: 実施した作業 / 確認された事実と結果 / 根拠・出典・参照ファイル /
  発生した問題とその対応 / 未確認事項 / ユーザーの判断が必要な事項 / 次の作業の提案。
- ChatGPT が GitHub 上のファイルを読むだけで進捗と問題点を把握できるように書く。
- `docs/progress.md` を常に最新に保つ（現在のフェーズ、完了事項、未解決事項、次の作業）。

### 5.3 作業サイクル
1. ChatGPT が作業指示プロンプトを生成する。
2. ユーザーが Claude Code にプロンプトを渡す。
3. Claude Code が指示された作業を実施する。
4. Claude Code が作業結果を `docs/` 以下に保存する。
5. Claude Code が commit および push する。
6. ユーザーが ChatGPT に push 完了を伝える。
7. ChatGPT が GitHub 上の成果物を確認・レビューする。
8. ChatGPT が次の作業指示プロンプトを生成する。

Claude Code は指示された作業範囲を完了したら commit・push して停止する。次のフェーズへ独断で進まない。

### 5.3.1 言語
- ユーザーとのチャットでのやり取りは日本語で行う。`docs/` の報告書も日本語（技術用語・コードは英語可）。

### 5.4 コンソールへの出力
作業完了時のコンソール出力は原則として次のみ:
- 作業完了の有無
- 作成・更新した報告書のパス
- コミットハッシュ
- push の成否
- 緊急の確認事項（存在する場合のみ）

詳細な報告内容をコンソールに再掲しない。

### 5.5 サブエージェント
- 各論文は独立したサブエージェントが担当してよい。サブエージェントにも本ファイルの全ルールを適用する。
- サブエージェントは担当論文の成果を `docs/literature/NN_<Method>.md`（Phase 0）、`docs/audits/NN_<Method>.md`（Phase 2/3）、担当 Notebook に書き、
  commit は行わない。統括エージェントが取りまとめ、品質確認、commit・push を行う。
- 統括エージェントの担当: 研究目的と監査方針の管理、共通テンプレート、サブエージェントへの指示、監査台帳
  （`docs/audit_registry.tsv`）の管理、計算資源の割り当て、Notebook の品質管理、結果の集約。

## 6. Git
- 各フェーズ（または指示された作業範囲）の完了時に commit・push する。
- ブランチ: 現状 `main` に直接 commit（ユーザー指示に従う）。
- コミットの author は repo-local の git 設定を使う。
