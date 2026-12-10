# Phase 0 Report — 研究計画と文献監査

Date: 2026-12-10 / Author: Claude Code（統括エージェント）+ 論文別サブエージェント 11 体
Status: **Phase 0 完了。Phase 1 には進んでいない（ユーザー/ChatGPT のレビュー待ち）。**

---

## 1. 実施した作業

1. AWS 環境の確認（読み取りのみ）→ `docs/resource_plan.md`
2. 11 論文の原著特定と文献監査（論文ごとに独立したサブエージェント。Web 上の論文・SI・GitHub を調査し、
   公式リポジトリを scratch に shallow clone してコードを読んだ。コード実行・データ/重みのダウンロードは行っていない）
   → `docs/literature/NN_<Method>.md`（共通テンプレート `docs/literature/_TEMPLATE.md`、全 20 項目）
3. 横断まとめ → `docs/literature_audit.md`
4. 監査台帳 → `docs/audit_registry.tsv`（1 行 1 論文、29 列）
5. 研究計画書（加法モデルの仕様、再現判定・Claim Audit 判定基準の事前登録）→ `docs/experiment_plan.md`
6. 永続作業ルール → `CLAUDE.md`（ChatGPT 連携・報告ルールを含む）
7. `README.md`, `.gitignore`, `docs/progress.md`

## 2. 作成・更新したファイル

| ファイル | 内容 |
|---|---|
| `README.md` | プロジェクト概要、コホート、文書一覧 |
| `CLAUDE.md` | 研究目的・禁止事項・監査原則・報告ルール（永続） |
| `.gitignore` | 大容量データ・モデルの除外 |
| `docs/experiment_plan.md` | RQ、監査項目、加法モデル仕様、判定基準（事前登録 v0.1） |
| `docs/literature_audit.md` | 11 論文の横断まとめ |
| `docs/literature/_TEMPLATE.md` | 論文別文献監査テンプレート |
| `docs/literature/01_CPA.md` … `11_TxPert.md` | 論文別文献監査（出典付き） |
| `docs/audit_registry.tsv` | 監査台帳 |
| `docs/resource_plan.md` | 計算環境、容量見積もり、並列実行計画 |
| `docs/phase0_report.md` | 本報告 |
| `docs/progress.md` | 進捗の現況 |

## 3. 確認された事実（要点）

詳細と出典は `docs/literature_audit.md` と論文別ファイル。

- **原著特定**: 11 本すべて特定済み。PertAdapt も一意に特定（Bioinformatics 2026, btag307）。AIDO.Cell と TxPert は査読付き版を確認できず（bioRxiv / arXiv）。
- **多重摂動の定量評価**: yes 8 本、partial 3 本（04 scGPT: 単独+組合せの合算値のみ、06 GeneCompass: 数値表なし・GEARS のみ比較、07 AIDO.Cell: 1 表のみ）。評価が皆無の論文はない。
- **データ**: 11 本すべてが Norman 2019 を使用（版・前処理は論文ごとに異なる）。
- **分割**: 9 本が GEARS simulation split 系。01 CPA は組合せ hold-out、08 Scouter は独自分割（比較手法と test 集合が異なる）。
- **加法モデルとの比較（原著）**: 明示 2/11（09 scLong, 11 TxPert）、部分的 3/11（01 CPA は単独の平均、02 GEARS は補足図のみ、08 Scouter は biolord が暗黙に加法）、なし 6/11。
- **非加法成分のアブレーション**: 03 AttentionPert のみ（差は報告 SD 程度）。
- **加法モデルの適用範囲**: GEARS 系分割では seen2（両遺伝子既知）サブグループに限定。多くの原著は未見遺伝子を含むサブグループで優位性を主張しており、そこは「判定不能（加法適用不能）」となる見込み。
- **原著自体の結論の注記**: 01 CPA は Norman 組合せで優位性を主張していない（「baseline は CPA と同程度」）。11 TxPert の加法 baseline との差は目視で約 0.01（数値非公開）。
- **計算環境**: g6e.8xlarge（16C/32T, 248 GiB RAM, L40S×1 48 GB）。**NVIDIA ドライバ・Conda・Jupyter 未導入**。2.9 TB EBS と 2×419 GB instance store は未フォーマット・未マウント。
- **容量**: 全体で約 0.4–0.7 TB と見積もり。root（空き 94 GB）では不足。

## 4. 発生した問題とその対応

| 問題 | 対応 |
|---|---|
| 04 scGPT・05 scFoundation の本文が有料で読めない | SI、bioRxiv、Peer Review File、コードで補完。本文依存の項目は「未確認」として残した |
| 論文とコードの不一致（多数：分割、DEG 定義、エポック数、学習率、埋め込み等） | 各論文ファイルに両方を記録。どちらを再現対象とするかはユーザー判断事項として列挙 |
| 一部の補助ファイル・重みが SharePoint/OneDrive/Google Drive 上（失効あり: 03） | 記録のみ。Phase 1 で取得可否を確認 |
| 10 PertAdapt・09 scLong は単一 L40S で原著条件を満たせない可能性 | resource_plan §4.3 に VRAM 実測計画を記載 |
| GPU ドライバ未導入、大容量ディスク未マウント | 変更せず、承認事項として列挙（§6） |

## 5. 未確認事項（主なもの）

- 各論文のサブグループ別 test 件数、seed の意味（split を変えるか）。
- 04 scGPT の LR baseline の定義と Fig. 3 の数値、05 scFoundation の Methods 本文。
- 07 AIDO.Cell Table 4 の列とサブグループの対応、分割、DEG 定義。
- 09 scLong 原著の ALM が未見遺伝子カテゴリで値を出せている理由。
- 10 PertAdapt の Linear model の二重摂動の扱い、出版版 Supplementary。
- 11 TxPert Fig. 3B/11 の数値。
- 各重み・データの正確なサイズ（SharePoint/ScienceDB 等で取得できず）。
- 2.9 TB EBS に既存データがないこと（ファイルシステム署名はないが、ユーザー確認が望ましい）。

## 6. ユーザーの判断が必要な事項

### A. システム変更（Phase 1 開始前に必要）
1. NVIDIA ドライバの導入を許可するか。
2. nvme1n1（2.9 TB EBS）をフォーマットして `/data` にマウントしてよいか。instance store を `/scratch` にしてよいか。
3. Miniforge（conda/mamba）と Jupyter の導入先（推奨: `/data/conda`）。

### B. 監査方針（`docs/experiment_plan.md` v0.1 の承認）
4. 加法モデルの「学習データ」の範囲: GEARS 系分割で validation に入った単独摂動を使うか。
   **推奨: 主解析は train のみ、train+val を感度解析**（plan §5.0）。02/04/05/09/10 で該当。
5. 再現判定（plan §6）と Claim Audit 判定基準（plan §7）の承認。特に「優位性縮小」の定義、20% の適用率閾値、不確かさの算出法。
6. 参照用ベースライン（no-change / train mean）を Metric Audit に含めるか（plan §5.3）。推奨: 副解析としてのみ含める。
7. 論文とコードが食い違う場合の再現対象。**推奨: 原著の数値を生んだ実体（公開コード・公開分割）を優先し、論文記述との差異は記録**。
   該当: 06 GeneCompass（分割）、08 Scouter（分割・埋め込み）、10 PertAdapt（学習率）、05 scFoundation（エポック数）等。
8. 非公開部分の再実装を「再現」と扱うか: 07 AIDO.Cell（統合コード非公開）、06 GeneCompass（埋め込み生成）、11 TxPert（学習ループ・Norman 設定なし、最良モデルは非公開 KG）。
   **推奨: 再実装は「再実装再現」として区別記録し、11 は公開 KG（STRING+GO）版での監査を「逸脱あり」として実施**。
9. 08 Scouter: 原著の比較（異なる test 集合）をそのまま再現するか、同一 test 集合での比較も追加解析として行うか。推奨: 原著どおりを主、同一 test 集合を追加解析。

### C. ライセンス・アクセス
10. 11 TxPert（Recursion 非商用 EULA）、05 scFoundation 重み（非商用・中国法準拠）の利用可否。
11. 04 scGPT・05 scFoundation の本文 PDF をユーザーから提供できるか（所属機関アクセス）。
12. 著者への問い合わせ（例: 11 TxPert の Fig. 3B/11 数値、09 scLong の ALM 計算法）を行うか（ユーザーが実施）。

### D. コホート
13. 追加候補（scLAMBDA, biolord, GenePert 等; `docs/literature_audit.md` §7）を加えるか。現状は記録のみ。

## 7. 研究目的の変更提案

**なし。** 研究目的・RQ・コホートは指示書どおり維持した。
注記: 多くの原著の主張が加法モデル適用範囲外（未見遺伝子）に置かれていることが判明したが、これは指示書 §5.3 の
「適用不能条件として記録」で扱える範囲であり、目的変更は不要と判断する。

## 8. 次のフェーズ（Phase 1）の作業案 — 承認後に実施

1. 承認されたシステム変更（ドライバ、`/data`、Miniforge、Jupyter）。
2. `templates/RBA.ipynb`（16 セクション）作成。
3. 監査台帳の列定義を確定（現行 29 列をベースに Phase 2 以降の状態列を追加）。
4. Conda 管理方式の確定（`envs/<Method>.yml`、原著のピン留めを優先、`conda env export` を保存）。
5. 合成データで Additive-Single / Additive-Regression を検証、test 混入がないことの自動チェック。
6. GEARS simulation split を実際に生成し、各論文の seed での seen0/1/2 件数と、validation に入る単独摂動を確認（ダウンロードは 169 MB の Norman のみ）。
