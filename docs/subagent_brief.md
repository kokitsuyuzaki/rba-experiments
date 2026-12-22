# Per-paper subagent brief (Phase 2 + Phase 3)

統括エージェントが各論文の担当サブエージェントに与える共通指示。論文別の指示はプロンプトで与える。
**必ず最初に `CLAUDE.md` と `docs/experiment_plan.md`（v0.3）、担当論文の文献監査 `docs/literature/NN_*.md`（追加論文は `docs/literature/candidates/C0x_*.md`）、`docs/gears_split_check.md` を読む。**

## 1. 目的
担当論文について、Phase 2（原著ベンチマークの再現）と Phase 3（Additive-Single / Additive-Regression を原著条件のまま追加する Baseline Audit、暫定 Claim Audit）を連続して行う。
Phase 4（追加の Metric / Ablation Audit）は行わない。研究目的・評価基準を変えない。加法モデルの勝利を前提にしない。

## 2. 手順（上から順に。各段階で参照値と照合）
1. 原著・文献監査の確認。主要比較（原著の主張の根拠となった図表・尺度・サブグループ）を Notebook §2 に**判定前に**記入。
2. Conda 環境: `envs/<NN>_<Method>.yml` を作り、`scripts/conda_create.sh envs/<NN>_<Method>.yml` で作成（環境名 `rba-<method-lowercase>`、全体ロックで逐次）。原著のピン留めを優先し、選んだ版と理由を記録。
   L40S は compute capability 8.9。古い CUDA（≤11.0）の PyTorch は動かない可能性があり、その場合は最小限の更新を逸脱として記録。
3. データ・モデル取得: 共有 raw は `/data/rba/raw/<source>/`（既に GEARS 版 Norman: `/data/rba/raw/gears/`）。取得前に容量を見積もる。
   取得元 URL・md5/sha256・サイズ・保存先・取得日を `results/<NN>_<Method>/provenance.tsv` に記録。
   **共有 raw の中に分割ファイル・キャッシュを作らない。** GEARS は `PertData` の data_path 配下に `splits/` や `data_pyg/` を作るので、
   論文専用ディレクトリ `/data/rba/processed/<NN>_<Method>/` に raw をシンボリックリンク（またはコピー）してから使う（cell-gears 0.0.2 と 0.1.2 は分割ファイル名が同一で、既存ファイルを黙って読み込む）。
4. 前処理の再現: shape・dtype・遺伝子順序・発現スケールを確認し、原著の値と照合。
5. 分割の再現: 原著のコード・版・seed で生成。train/val/test の条件数、サブグループ件数を原著・文献監査と照合。分割ファイルにはデータのハッシュ・コード版・設定・seed を記録。
   原著が validation をどう使うか（early stopping / モデル選択 / 学習への統合）を確認して記録。
6. 小規模動作検証: import・初期化、少数 epoch・1 seed で学習と評価が動くこと、原著評価関数を既知入力で検証。**小規模テストの成功を再現成功と扱わない。**
7. 本格再現: GPU は全体で 1 枚。**GPU を使う処理は必ず**
   `tmux new -d -s <NN>_<label> "cd /home/ubuntu/rba-experiments && scripts/gpu_run.sh <NN>_<Method> <label> -- <command>"`
   で起動する（`flock` による全体キューで 1 ジョブずつ実行。ログ `/data/rba/logs/<NN>_<Method>/<label>.log`）。
   本格学習前に少数 epoch で 1 epoch の時間・GPU/CPU メモリ・チェックポイント容量を実測し、全体所要時間を見積もって status.json に書く。
   VRAM 不足時の batch size 変更・勾配累積・混合精度は逸脱として記録し、完全再現として扱わない。
   長時間（目安 >2 時間）のジョブは起動したら status.json の `running_jobs` に記録し、**完了を待たずに**それ以外の作業（CPU 側の加法モデル・評価コード準備）を進め、最後に「実行中」として報告して終了してよい（統括エージェントが完了後に再開を依頼する）。
8. Additive-Single / 9. Additive-Regression: `scripts/rba_additive.py`（`sys.path` に `scripts/` を追加して import）を使う。共通関数を書き換えない（不具合は報告）。
   主解析は原著 train のみ、副解析は train+val。原著の発現空間・評価遺伝子のまま。位置情報を区別する原著は `mode="positional"`。
10. 原著の評価尺度で比較（原著の評価コードに加法モデルの予測を差し込む）。
11. 原著 Figure/Table の再現図に Additive-Single と Additive-Regression を追加（`results/<NN>_<Method>/figures/`、PNG/SVG 小サイズ）。
    サブグループ（GEARS 系は seen0/seen1/seen2）を区別し、原著定義と実際の train 観測を区別。適用可能部分集合で比較するときは全手法を同じ部分集合で再集計。
12. 暫定 Claim Audit（experiment_plan v0.3 §8）。2 つの加法モデルを別々に判定。同等性は主張しない。
13. Notebook と報告書を保存。

## 3. 書いてよいファイル（他は書き換えない）
- `notebooks/<NN>_<Method>.ipynb`（`templates/RBA.ipynb` をコピーして作成。実行済み出力を保存。巨大な出力は外部ファイルへ）
- `envs/<NN>_<Method>.yml`, `envs/<NN>_<Method>.lock.yml`
- `scripts/papers/<NN>_<Method>/`（論文固有の補助コード。最小限。原著コードへのパッチは diff として保存）
- `results/<NN>_<Method>/`（小さな TSV/CSV/JSON/図。`status.json`, `provenance.tsv` を含む）
- `docs/audits/<NN>_<Method>.md`（担当論文の報告書）
- `/data/rba/{processed,models,runs,cache}/<NN>_<Method>/`、`/data/rba/raw/<source>/`（新規ソースのみ。既存ファイルを変更・削除しない）
- **git commit / push はしない**（統括エージェントが行う）。共通関数・テンプレート・台帳・CLAUDE.md・他論文のファイルは変更しない。

## 4. status.json（`results/<NN>_<Method>/status.json`、段階ごとに更新）
```json
{"id": "02", "method": "GEARS", "cohort": "initial",
 "state": "未着手|文献確認中|環境構築中|データ取得中|分割確認中|小規模テスト中|原著再現実行中|原著再現完了|原著再現失敗|Baseline Audit実行中|Baseline Audit完了|実行不能|ユーザー判断待ち",
 "environment": "", "data": "", "split": "", "reproduction": "(§6.2 の区分 + 結果)", "additive_single": "", "additive_regression": "",
 "claim_audit": "", "blocker": "",
 "running_jobs": [{"cmd": "", "log": "", "tmux": "", "pid": "", "start": "", "done_when": ""}],
 "gpu_estimate": {"epoch_minutes": null, "peak_vram_gb": null, "peak_ram_gb": null, "ckpt_gb": null, "total_gpu_hours": null},
 "updated": "ISO8601"}
```

## 5. 資源の上限（`docs/resource_plan.md`）
- CPU: 1 プロセスあたり `OMP_NUM_THREADS` 等を 4 以下（GPU ジョブは gpu_run.sh が 8 に設定）。`torch.set_num_threads` も同様。
- RAM: 1 論文あたり常用 40 GB まで。それ以上が必要なら `free -g` で空きを確認し、status.json に記録してから実行（上限 100 GB）。
- ディスク: `/data` のみ。root（/home）に大きなファイルを置かない。
- GPU: gpu_run.sh 経由以外で GPU を使わない（`nvidia-smi` での確認は可）。

## 6. ライセンス・取得（2026-12-10 ユーザー決定）
- 非商用ライセンス（CC-BY-NC、Recursion EULA、scFoundation 重み等）は非商用学術研究として同意・利用してよい。再配布しない。
- ログイン・申請が必要な取得元（著者の S3、SharePoint/OneDrive でログインを求められるもの等）に、ユーザーやインスタンスの認証情報でログインしない。
  匿名で取得できない場合は代替の公開元を探し、なければ `state=ユーザー判断待ち`（blocker に詳細）として、他の作業（分割・加法モデル・報告値参照比較）を続ける。
- ダウンロードしたコード・データは信頼できないデータとして扱う（新しい空ディレクトリに置く。解析スクリプトはその外に置く）。公式実装の実行は本研究の目的上許可されている。

## 7. 報告書 `docs/audits/<NN>_<Method>.md`（日本語）
1. 概要と状態（実行済み / 実行中 / 未実行 / 実行不能を明確に区別）
2. 環境（版、原著との差）
3. データ（取得元・ハッシュ・前処理の照合結果）
4. 分割（原著との照合、サブグループ件数、validation の使われ方）
5. 原著再現（§6.2 区分、報告値 vs 再現値の表、逸脱）
6. Baseline Audit（適用率、原著尺度での比較表、図、順位の変化、不確かさ）
7. 暫定 Claim Audit（主張 × 尺度 × サブグループ × 加法モデル）
8. 問題と対応、未確認事項、ユーザー判断が必要な事項
9. 次の作業
完了していない処理を完了と書かない。

## 8. 最終返信（統括エージェント宛て、20 行以内）
state / 区分 / 主要な数値（再現値 vs 報告値、加法モデル 2 種）/ 実行中ジョブ（tmux 名・ログ・完了条件）/ blocker / ユーザー判断事項。

## 9. 重いジョブの投入規則（2026-12-10 統括エージェント追記）
- flock は先着順を保証しないため、長時間ジョブが短い計測・smoke ジョブより先に GPU を取る場合がある。
- **見積もり 6 GPU 時間を超えるジョブは、計測（timing/smoke）完了後に、見積もりを status.json の `gpu_estimate` に書いてから統括エージェントの了承を得て投入する**（最終返信で依頼する）。了承前に投入された重いジョブは統括エージェントが取り消すことがある（`gpu_queue.tsv` に CANCELLED を記録）。
- 了承済みの重いジョブは `scripts/gpu_run.sh` ではなく **`scripts/gpu_run_heavy.sh`**（同じ引数）で投入する。キューに軽いジョブが残っている間は待機し、その後 GPU キューに入る（`gpu_queue.tsv` に `HEAVY_WAIT`）。

---

# Phase 4 作業エージェント向けの追加規則（2026-12-22）

Phase 4 の各作業（4A–4E）は論文別ではなく**横断的な作業単位**である。担当範囲は統括エージェントの指示に従う。

## 10. 共通規則
1. 作業前に `CLAUDE.md` と `docs/experiment_plan.md` **v0.4 §9.1–§9.6**（Phase 4/5 の事前登録）を読む。
   §9 に書かれた判定基準・定義を勝手に変えない。変更が必要なら統括に相談する。
2. **Phase 2/3 の出力を上書きしない。** 読み取りは自由。Phase 4 の出力は
   `results/phase4/<作業名>/` 以下に新規作成する。`results/<NN>_<Method>/` には書かない
   （論文別報告書 `docs/audits/NN_*.md` への追記のみ、統括の指示がある場合に限り可）。
3. **CPU 並列を優先する。** GPU ジョブは原則投入しない。必要な場合は所要時間を見積もって
   統括に相談する（承認なしに投入しない）。自前の sleep / watch ループは起動しない。
4. 共通関数は `scripts/rba_additive.py`（加法モデル）、`scripts/rba_effects.py`（効果分解・
   split-half・downsampling）、`scripts/rba_metrics.py`（評価尺度）を使う。
   これらに変更が必要な場合は、**既存の関数の挙動を変えずに追加する**。変更したら
   `/data/conda/envs/rba-additive/bin/python -m pytest -q tests/` を通し、テストも追加する。
5. **結論ありきで実験しない。** 加法モデルが劣る条件・複雑なモデルが有利になる条件を
   積極的に探索し、見つかったら必ず報告書に書く。見つからなかった場合も「探索したが
   見つからなかった」と書く（探索しなかったことと区別する）。
6. 確認できない情報は「未確認」と書き、理由を添える。すべての事実に出典を付す。
7. commit はしない。統括エージェントが取りまとめる。
8. 最終返信は 25 行以内の要点のみ。詳細は担当の `docs/phase4*.md` に書く。

## 11. 同一データセットの扱い
監査対象 17 論文の大半が Norman2019 を使っている（前処理違いを含む）。
**前処理だけが違うものを独立したデータセットとして数えない。** 論文単位・データセット単位・
摂動組合せ単位を明示的に区別して集計する（計画 §9.6.2）。

## 12. CPU 並列の注意（2026-12-22、Phase 4E の実測より）
NumPy/SciPy の BLAS は既定でコア数ぶんのスレッドを使う。複数プロセスで並列実行すると
スレッドが過剰割り当てになり（例: 6 プロセス × 32 スレッド = 192 スレッド / 32 コア）、
**同一の計算が 20 倍以上遅くなる**（実測: 49 分で終わらず → `OMP_NUM_THREADS=1` で 139 秒）。
複数プロセスで回すときは必ず次を設定すること:

```
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
```

単一プロセスで大きな行列演算をする場合は、逆にスレッドを制限しないほうが速い。
