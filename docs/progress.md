# Progress

最終更新: 2026-12-28（Phase 7g）

| Phase | 状態 | 報告書 |
|---|---|---|
| 0 研究計画・文献監査 | 完了（レビュー済み） | `docs/phase0_report.md`, `docs/revision_notes.md` |
| 1 計画改訂・候補調査・環境構築・テンプレート・加法モデル検証・GEARS 分割確認 | 完了（レビュー済み） | `docs/phase1_report.md` |
| 2 原著ベンチマーク再現 | **完了（レビュー待ち）** | `docs/phase2_report.md` |
| 3 Baseline Audit・暫定 Claim Audit | **完了（レビュー待ち）** | `docs/phase3_report.md` |
| 4A Metric Audit | **完了（レビュー待ち）** | `docs/phase4a_metric_audit.md`, `notebooks/18_MetricAudit.ipynb` |
| 4B Ablation Audit | **完了（レビュー待ち）** | `docs/phase4b_ablation_audit.md`, `docs/phase4/ablation_*.md` |
| 4C 非加法的効果の定量 | **完了（レビュー待ち）** | `docs/phase4c_nonadditive_effect.md`, `notebooks/20_NonAdditiveEffect.ipynb` |
| 4D Noise Ceiling Audit | **完了（レビュー待ち）** | `docs/phase4d_noise_ceiling.md`, `notebooks/21_NoiseCeiling.ipynb` |
| 4E Learning Curve・シミュレーション | **完了（レビュー待ち）** | `docs/phase4e_learning_curve.md`, `notebooks/22_LearningCurve.ipynb`, `notebooks/23_Simulation.ipynb` |
| 5 統合解析 | **完了（レビュー済み）** | `docs/phase5_report.md`, `notebooks/24_IntegratedAnalysis.ipynb` |
| 6 最終検証・論文化 | 完了（レビュー済み） | `docs/phase6_final_report.md`, `docs/phase6/*.md`, `manuscript/` |
| 7 投稿前最終修正 | 完了（レビュー済み） | `docs/phase7_final_report.md`, `docs/phase7/*`, `docs/journal_candidates.md` |
| 7g 可読性・組版・用語の全面改稿 | **完了。** 題名から「モデルの複雑さを超えて」を削除、Abstract を平易な文章に全面書き直し（250 語）、背景を「背景→問題→本研究」の順に再構成、監査設計とコホート構成を Results から Methods へ移動、数式をすべて LaTeX 化して組版崩れと文字サイズの乱れを解消、表外の長い太字を 83 → 28 箇所に削減、`combo_seen2`・M1–M5・ファイル名・コード片を本文から全廃。**日英両版で実施。数値・判定は不変** | `docs/phase7/manuscript_readability_report.md` |
| 7f Genome Biology 投稿規定への準拠 | **完了。** Abstract を Background/Results/Conclusions に構造化（248 語）、Keywords・Conclusions・Abbreviations・Supplementary information を新設、Declarations を BMC の 8 項目に改稿、生成 AI 開示をモデル名・確認範囲つきで Methods と Declarations に、引用を Vancouver へ、曖昧な記述 2 件を修正 | `docs/phase7/manuscript_final_report.md` |
| 7e 著者情報・レイアウト・引用監査 | **完了。** 著者/ORCID/Funding/謝辞/利益相反を記載、Caveat を Discussion の Limitations に統合、Figure 1–6 を本文内へ、Table 4 の重ね刷りを修正、被引用 45 件を全件監査（ハルシネーション 0、訂正 7 件適用） | `docs/phase7/manuscript_layout_report.md`, `docs/phase7/reference_audit.tsv` |
| 7d 研究用 EBS 移行（3000→1000 GiB） | **移行完了・全数検証 PASS・`/data` 切替済み。旧 EBS は無傷で保持（削除は未承認・未実施）** | `docs/phase7/ebs_migration_report.md`, `docs/phase7/ebs_new_volume_question.md` |
| 7c 最終訂正・成果物バックアップ | **原稿訂正は完了（レビュー待ち）／バックアップは未完了（IAM ロール待ち）** | `docs/phase7/final_correction.md`, `docs/phase7/backup_report.md`, `docs/phase7/data_preservation.md` |
| 7b 残存査読コメント対応・投稿前検証 | 完了（レビュー待ち） | `docs/phase7_final_revision_report.md`, `docs/phase7/final_response_to_reviewers.md`, `docs/phase7/verdict_robustness.md`, `docs/phase7/denominator_recompute.md`, `docs/phase7/notebook_rerun_2.md`, `docs/phase7/data_preservation.md` |

## 現在の状況
- 実験計画 **v0.4.1**（Phase 4 の事前登録を §9.1–§9.6 に追加済み）。17 論文すべてで Phase 2–7 を完了。
- **Phase 7g 完了（2026-12-28）**。ユーザーの指摘（「人間が読む文章になっていない」）に基づき、
  原稿の文章・組版・用語を日英両版で全面改稿した。**研究結果・数値・科学的結論は一切変更していない**
  （英日の数値トークンの差分 0、`pytest` 141 passed）。英語版 33 ページ、日本語版 36 ページ。
  - **語数はほとんど減っていない**（15,401 → 15,389 語）。短縮分と、符丁を平易な表現に置き換えた分が
    相殺したためである。これ以上の短縮には、どの数値を補足資料へ移すかの著者判断が必要。
  - **Genome Biology の投稿規定を再確認できなかった。** 2026-12-28 時点で biomedcentral.com と
    link.springer.com は HTTP 503、Internet Archive 自体も "Temporarily Offline" であった。
    本文語数の上限は依然「確認できず」であり、**「上限なし」とは扱っていない**。
- **Phase 7b 完了（2026-12-27）**。模擬査読報告 `docs/phase7/referee_review.md` の全 **37 件**
  （Major 10 / Moderate 11 / Minor 16）を実ファイルと照合し、**35 件に対応、2 件はユーザー判断待ち**。
  対応表は `docs/phase7/final_response_to_reviewers.md`、改訂報告は `docs/phase7_final_revision_report.md`、
  訂正履歴は `docs/revision_notes.md` §N。**ChatGPT のレビュー待ち。**
- **前回報告の訂正**: `docs/phase7_final_report.md` §7 は「Major 4 件」と記載していたが、
  実ファイルの Major は **10 件**であり、前回対応したのは M-1〜M-4 の 4 件だけだった（§N.0）。
- **主要結論は変わっていない。** E1 7/17・10/17、E2 9/17・10/17、E3 厳格 0/16・1/16 はいずれも
  事前登録した判定規則の下での値のまま。新たに追加したのは判定確定後の**感度解析**であり、
  事前登録基準は変更していない。
- **新たに開示した感度解析**: 主要判定を遺伝子クラスター bootstrap で再推定すると（17 本中 12 本で計算可能）
  区間は中央値 1.76 倍に広がり、05 scFoundation・13 biolord・14 GenePert で 0 をまたぐ。
  これを判定規則に用いた場合の参考値は E1 ≤6/17・≤7/17、E3 厳格 0/16。
  **変化の向きは 1 件を除きすべて加法モデルの優位を弱める側である。**
- **Phase 7b でも新規の大規模計算・モデル開発を行っていない。** 追加 GPU 時間 0。
  通し実行したのは `notebooks/24_IntegratedAnalysis.ipynb` のみ（29/29 セル）。
  18 と 20〜23 は静的検査のみ（再実行していない）。
- **Phase 7c（2026-12-27）**: ChatGPT の最終確認で見つかった帰無分布の解釈の矛盾を訂正した。
  Phase 7b で「neither count exceeds chance」と書いたが、**変種数 13/14 は条件スワップ帰無の
  200 回すべて（最大 11）を上回っている**。帰無を上回らないのは組合せ数 23/113 だけである。
  4 つの評価量を個別に書き分け、Supplementary Methods に帰無の定義を TSV・コードと一致する形で追記した
  （`docs/phase7/final_correction.md`）。**主解析の結果・図表番号・タイトルは変更していない。**
- **Phase 7c のバックアップは未完了。** 棚卸し・マニフェスト（22,478 ファイル / 260.0 GB の SHA-256）・
  全 22 conda 環境の explicit 仕様・転送/検証/復元スクリプト・費用見積もりまで完了したが、
  **このインスタンスには IAM インスタンスプロファイルが無く、AWS CLI も boto3 も無いため S3 に転送できない。**
  ユーザーによる IAM ロールのアタッチ待ち（`docs/phase7/backup_report.md` §4）。
  **研究用 EBS は保持している。インスタンスの停止・終了、EBS の削除・縮小は行っていない。**
- **Phase 7d（2026-12-27）**: ユーザー指示により、S3 バックアップより先に研究用 EBS を
  3000 GiB → 1000 GiB へ移行した。**移行は完了し、全数検証を通過して `/data` を切り替えた。**
  新 EBS `vol05510f0c23797ccf6`（1000 GiB gp3、`ap-northeast-1c`、ext4、
  UUID `c98c150f-36ef-43c4-b26a-dec3603d9d5d`、LABEL `rba-data`）が現在の `/data`（984G 中 363G 使用、37%）。
  - 初期化直前の確認で**新 EBS の約 1000 GiB 全域が圧縮できない一様データで埋まっていた**ためいったん中断したが、
    AWS 公式 *Data protection in Amazon EBS* の「新規 EBS はゼロまたは暗号学的疑似乱数で初期化される」という
    仕様（ユーザーからの指摘）と整合することを確認し、**ユーザーの明示承認を得てフォーマットした**
    （`docs/phase7/ebs_migration_report.md` §3・§3.1）。
  - コピー: `rsync -aHAX --numeric-ids --one-file-system`、386,129,585,026 B、`to-chk=0/1961894`、エラー 0 件。
  - 検証 3 パスすべて PASS: `rsync --checksum` dry-run の**差分 0 行** / 件数・バイト数・リンクが
    **両側完全一致**（files 1,721,022、dirs 194,986、symlinks 45,885、bytes 423,140,693,013） /
    Phase 7c マニフェスト **22,478 ファイルの SHA-256 で不一致・欠落 0**。
  - 切替後の動作確認: Conda 22 環境健在、`torch.load` で 205 MB の重み読み込み成功、`.npz`/`.h5ad`/`.pkl` 読み込み成功、
    壊れたリンクは移行前と同じ 2 件、**`pytest -q tests/` 141 passed**。
    fstab は `/data` の 1 行の UUID のみ書き換え（root・`/boot`・`/boot/efi` は無変更）、`chattr +i` の維持も実測確認。
    再起動・GPU 計算・Conda 再構築・EC2 停止は行っていない。
  - **旧 EBS `vol0d7e441eb9675f00d` はデータを保持したままアタッチされており無傷**（アンマウントのみ）。
    `bash scripts/phase7d/05_rollback.sh` で `/data` を旧 EBS に戻せる。
    **切り離し・削除は行っておらず、上記の検証結果を示して別途明示承認を得るまで行わない。
    切り離しだけでは容量料金は減らない（削除して初めて減る）。これは別の判断である。**
    S3 への独立バックアップは依然として未完了のため、旧 EBS を削除すると研究データのコピーは新 EBS 1 本だけになる。
- **Phase 7e（2026-12-27）**: ユーザーの指摘にもとづく投稿前の最終修正。研究結果・タイトル・主要結論は変更していない。
  - **著者情報**: 単著・両所属・ORCID 0000-0003-3797-2148・連絡先を表題ページに記載。
    原稿に無かった **Declarations**（Funding: JSPS KAKENHI 23K11312/24K02011/24K21269, JST A-STEP JPMJTR25UJ、
    謝辞、利益相反なし、著者貢献、倫理）をユーザー提供の情報で新設した。**残存プレースホルダー 0 件。**
  - **Discussion の再構成**: 冒頭に主な発見と解釈の 2 段落を新設し、7 つの説明を文章で導入してから Table 3 を配置。
    `What this does not show` を廃し **`Limitations`**（8 項目）に統合した。Table 3・4・5 の数字と番号は不変。
    なお「Caveat」という見出しは原稿に元から存在しなかった。
  - **Figure 1–6 を本文内へ**（各 Results 節の直後、p4/8/14/18/20/22）。末尾の図一覧を削除。
    Caption を panel・軸・n・不確実性に絞って書き直し、**移した解釈は 1 文も捨てずに
    Supplementary Methods S14 に全文を保存**した。6 図すべてが Caption ごと 1 ページに収まる。
  - **Table 4 は見切れではなく重ね刷りだった**（項目 9–15 が同一行に重複印字）。原因は Typst の
    `figure` ブロックが既定で改ページ不可なこと。生成系に Typst プリアンブルを足して breakable にし、
    ヘッダーを再掲、`Table 4 (continued)` に分割、列幅指定、インラインコードの折り返しを導入。
    **全 15 項目が読める。**
  - **引用文献の全件監査**: 被引用 **45 件**を 4 グループに分けて一次情報で確認。
    **ハルシネーション 0 件**、書誌 42 confirmed / 3 corrected / 0 unverified、
    主張 41 supported / 4 partially_supported / 0 not_supported。**訂正 7 件をすべて適用**
    （scouter の誌面年 2026 とキー改名、ebrahim の頁範囲、pyg の venue、sklearn の url、
    wang2026reliable の限定句、Introduction の "thousands" → "tens to hundreds"）。
    記録は `docs/phase7/reference_audit.tsv`（45 行）とグループ別 notes。
  - **PDF 全 32 ページを画像化して目視確認**（修正前 31 ページ）。Word 版も XML を直接検査し、
    画像 6 点・表 6 個・全 15 項目を確認。
  - **新規**: `supplementary_methods.pdf`（15 ページ）。同ファイルの 15 件の引用はこれまで一度も
    組版されておらず生の `[@key]` のままだった。
  - `pytest -q tests/` **141 passed**（テスト 2 件を修正。理由は報告書 §8）。
- **日本語版 `manuscript/manuscript_jp.pdf`（35 ページ、2026-12-27）**: ユーザー依頼により作成。
  本文・Table 1–5・Figure 1–6 の Caption を日本語化し、図の画像・参考文献の書誌・手法名・
  コード識別子・記号は英語のまま。**数値 304 種・引用キー・表の列幅指定が英語版と完全一致**
  することを機械照合し、全 35 ページを目視確認した。正本は英語版である。
  生成は `scripts/phase7/build_manuscript_jp.sh`。日本語フォント（Noto Sans JP Regular）は
  `/data/rba/fonts/` に置き Git に入れていない。**Bold ウェイトがディスク上に無く、
  太字は細い輪郭線で代用している**（入手すれば差し替え可能）。詳細は
  `docs/phase7/manuscript_layout_report.md` §11。
- **Phase 7f（2026-12-27）**: Genome Biology への投稿を想定した最終整形。
  研究結果・主要結論・タイトルは変更していない。
  - **投稿規定の確認**: 作業時点で **Springer Nature のサイト全体が HTTP 503 で停止**していたため、
    Internet Archive の保存版を一次情報とした。**記事タイプ別規定の保存日は 2025-10-31（約 14 か月前）**で、
    現行版である保証はない。**投稿前に公式サイトで再確認が必要。**
  - **構成の変更**: Abstract を Background / Results / Conclusions に構造化（**248 語**、上限 250）、
    Keywords（8 個）、`Introduction` → `Background`、**Conclusions** を独立節として新設、
    Methods を Conclusions の後に、**Supplementary information**（Additional file 1–3）、
    **Abbreviations** を新設。
  - **Declarations** を BMC の必須 8 項目（Ethics approval / Consent for publication /
    Availability of data and materials / Competing interests / Funding / Authors' contributions /
    Acknowledgements）に所定の順序で改稿し、`Data and code availability` をここに統合した。
  - **生成 AI の開示**: ユーザー提供の情報にもとづき、ChatGPT（モデル 6.2 Sol）と
    Claude Code（Claude Opus 5 を含む複数の Claude モデル）のモデル名・用途・
    **著者の確認範囲（全文通読／方針とコホートの承認／数値と図表の出力ファイルとの照合／コードの検証）**・
    責任の所在を Methods と Declarations の両方に明記。AI レビューが査読でも独立した人間による検証でも
    ないことを明示。規定は**モデル名の記載までは要求していない**（未確認）ことも報告書に記録した。
  - **引用形式を Vancouver（番号・角括弧）に変更**。同誌の公式 CSL を `manuscript/csl/` に置いた。
    30 件すべてが本文から引用され、欠番なし。
  - **曖昧な記述 2 件を修正**（数値は不変）。GenePert の「7.009 → 6.927」は出力ファイルで
    7.009 = test フォールド選択・6.927 = 入れ子選択と確認し、矢印の向きと差の符号を明示。
    「Three reference models」は名称 4 つ・予測 2 つであることを明記。
  - **末尾の空白ページは存在しなかった。** Phase 7e 報告書の記述が誤りで、
    目視に使ったコンタクトシートの余白マスを PDF の空白ページと取り違えていた。訂正済み。
  - ページ数: 英語版 32 → **34**、日本語版 35 → **37**。全ページを目視確認。`pytest` **141 passed**。
  - **著者確認事項**: 投稿規定の再確認、記事タイプ（Research / Methodology / Software）の選択、
    BMC Minimum Standards of Reporting Checklist（未対応）、図の個別ファイルでのアップロード、
    Table 4 の配置、ChatGPT のモデル名表記。詳細は報告書 §6。
- **投稿は実行していない。投稿先も確定していない。**
- 論文別の状態は `docs/progress_table.md`（`scripts/update_progress.py` が `results/*/status.json` から自動生成）。全 17 本が「Baseline Audit 完了」以上、実行中ジョブ 0。
- GPU ジョブは全完了。最終ジョブは 2026-12-21T08:40:07Z の `15_scGenePT/full_scgenept_ncbi+uniprot_gpt_s12`（rc=0）。
- GPU 占有時間の実績: 65 ジョブ・**259.9 時間**（内訳は `docs/phase2_report.md` §2）。

## 完了事項
- 再現（RQ1）: 公式実装による再現 7 本、最小限の修正による再現 3 本、独自再実装 2 本、実行したが再現できなかった 1 本、実行不能 4 本（`docs/phase2_report.md` §3）。
- Baseline Audit（RQ2）: 全 17 本で Additive-Single / Additive-Regression を算出。全テスト条件に適用できたのは 01 CPA と 17 SAMS-VAE のみ（`docs/phase3_report.md` §2）。
- 暫定 Claim Audit（RQ3）: Single は 逆転 7・明確な差なし 2・評価尺度によって異なる 3・判定不能 5。Regression は 逆転 10・明確な差なし 1・評価尺度によって異なる 1・判定不能 5（`docs/phase3_report.md` §3.1）。
- Phase 4A–4E: 評価尺度・ablation・非加法的効果・ノイズ上限・学習曲線の監査を完了。5 仮説のうち **H4（複雑なモデルが非加法的効果を学習できていない）と H5（評価設計が性能を反映していない）を支持**、H2・H3 を部分的に支持（`docs/phase5_report.md` §6.4）。
- Phase 5（統合解析）: 3 事象を分けて集計。**E1 原著手法より加法モデルが良い = Single 7/17・Regression 10/17、E2 = 9/17・10/17、E3 原著の主張が覆った（厳格）= 0/16・1/16**（広義では 6/16・9/16）。原著の主張の範囲を加法比較が覆えたのは **3/17 本**のみ（`docs/phase5_report.md` §4.8–§4.9）。
  **【Phase 6 で修正】E2 は「全比較手法中で最良」ではなく「本研究が再現・評価できた比較手法群の中で最良」である。原著の比較手法を全件再実行したのは 4/17 のみ**（`docs/phase6/e2_scope.md`）。
- Phase 6（最終検証・論文化）: **追加実験 C1–C3 を実施。3 件とも Claim Audit の判定を変えなかった。**
  **C1 は本研究で唯一、原著の設計を支持した**（13 biolord の GO 特徴は効いている。乱数化は除去より悪い。
  非線形性の除去では明確な劣化が確認できず、これは Phase 4B 項目 07 の実測 1 件目）。
  **C2 は 14 GenePert のモデル選択リーケージが報告値を数値的に変えていなかったことを示した**（対応つき CI [0,0]）。
  **C3 は 11 TxPert の代替がベースラインをむしろ助けていたことを示した**（事前の想定と逆向き）。

## 未解決事項
- `docs/phase2_report.md` §6 の未確認事項 6 件（07 の GEARS 組合せ列の乖離、15 の公開 scGPT checkpoint、02 の Fig.2f コード版、06 の評価集合、16 の再現失敗の原因、03 の補助ファイルの同一性）。
- 判定不能 5 本（06, 09, 10, 11, 16）は再現が成立していないことによる。分母 17 から除外していない。
- ~~Phase 5 で見つかった本研究自身の記載の食い違い 2 件~~ → **Phase 6 §3.1 で解決。②「02 GEARS の正規化 MSE を再現できない」は本研究の再計算の誤りであり、旧報告値 0.220115 / 0.078104 / 0.059194 は正しかった。この主張は撤回した**（`docs/revision_notes.md` §E、`docs/phase6/gears_normalized_mse.md`）。
- U10（遺伝子加法では表せない成分）→ **Phase 6 §3.4 で定量を確定。「約 13%」は縮約推定量間の交差評価スコア差であり、厳密な直交分解は 77.70% / 22.30% である**。両者は恒等式 0.2230 × 0.5995 = 0.1337 で結ばれる。**新規モデルの開発には着手していない**（CLAUDE.md §1）。
- **Phase 4C の CI が狭すぎた**（Phase 6 §3.3）: 組合せをクラスタとすると CI 幅が最大 2.2 倍になる。主要所見（14/14 変種で CI 上限 < 0）は保たれる。
- **Phase 7b で新たに訂正した原稿側の誤り 13 件**（`docs/revision_notes.md` §N.1）。とくに
  (i) NaN→0 置換は GEARS Fig. 2f の正規化 MSE を**動かさない**（`m != 'mse'` 分岐内のみ。差は厳密に 0）、
  (ii) 事後探索の「113 組合せ中 22」は実測 23 であり条件スワップ帰無の期待値 27.59 ± 3.32 を**上回らない**
  （ただし変種数 13/14・集中度・陽性遺伝子数は帰無を上回る。Phase 7c で分離。`docs/phase7/final_correction.md`）、
  (iii) バッチ変動「≤ 0.006」はどの集計範囲とも一致せず実測の上限は 0.011 である、の 3 件は
  本文の主張の強さに影響する。
- **05 scFoundation の遺伝子クラスター区間が 0 をまたぐことが未開示だった**
  （`results/05_scFoundation/paired_differences.tsv` に既計算）。Phase 7b で本文に明記した。
- **「≤ 0.006」の元の出所は未確認**（候補 2 つ。`docs/phase7/denominator_recompute.md` T7）。
- **NaN→0 置換が実際に動かした公表値は特定できていない。**
- **subgroup 定義の同一性**は、ラベル表記の一致しか機械的に確認できていない。
  同じ `combo_seen2` が論文間で同一の条件集合を指すかは cell-gears の版・GO フィルタの有無で異なる。
- **S3 への独立バックアップは未完了**（IAM インスタンスプロファイルが無い。`docs/phase7/backup_report.md` §4.1）。
  **EBS スナップショットの有無も未確認**（AWS API を呼べない）。
  **旧 EBS の IOPS・スループット設定と新 EBS の設定の比較も未確認**（同じ理由。コピー時の実測は 124〜130 MB/s で gp3 既定の 125 MiB/s と整合）。
- **GPU を要する Notebook の通し再実行は依然として未実施**（指示により実施しない範囲）。
  静的検査は実施済み: 24 本すべてでコードセルが構文上有効、実行順が上から下、kernel が記録されている。
  ~~`notebooks/18_MetricAudit.ipynb` の DE 軸セル 3 件が未実行~~
  → **Phase 7 で CPU 再実行して解決**（`docs/phase7/notebook_rerun.md`）。
  ~~`notebooks/24_IntegratedAnalysis.ipynb` の最終セルがエラーで止まる~~
  → **Phase 7b で解消**（`docs/phase7/notebook_rerun_2.md`）。29/29 セル通し実行、`results/phase5` はバイト一致。
  再実行前後で `rank_changes.tsv.gz` ほかの**非圧縮内容のハッシュが一致**し、原稿の数値
  （231,678 行・16 論文・12.14%・11.32%）は変わらなかった。
- ~~`docs/literature_audit.md` §7 の書誌 2 件（Systema・scELMo の出版年）が Crossref と不一致~~
  → **Phase 7 で照合・修正**（`docs/phase7/references_fixes.md`）。

## 次に必要な判断
`docs/phase7_final_revision_report.md` §5–§6。要点:

1. **投稿可否**: 科学的内容の側で投稿を妨げる未解決の誤りは、Phase 7b の照合の範囲では残っていない。
   残るのは著者情報・Abstract の体裁・タイトルという、いずれもユーザーの判断を要する 3 点である。
2. **著者名・所属・連絡先・謝辞・利益相反・Funding はプレースホルダーのまま。** 記入が必要。
3. **Abstract は 249 語**（307 → 314 → 249）。Genome Biology の 250 語以内は満たすが、
   同誌が求める**構造化（Background / Results / Conclusions）にはしていない**。
   投稿先確定時の整形作業として残す。
4. **タイトルの扱い。** 模擬査読は "Beyond Model Complexity" がスコープに対して広すぎるとして
   `A retrospective benchmark audit of 17 combinatorial perturbation-prediction studies` を代案に挙げている。
   Phase 7 の作業指示が維持を明示しているため変更していない。**ユーザー判断待ち。**
5. **投稿先の決定。** `docs/journal_candidates.md` に 6 誌（+ 参考 1 誌）。Genome Biology を第一候補と想定した。
   出版社サイトの自動取得が広く拒否されたため（nature.com・biomedcentral.com は 503、cell.com・plos.org は 403）、
   Nature 系・BMC 系の情報は Wayback のスナップショットに依拠している。**投稿前に一次確認が必要。**
6. **追加計算を行うか。** 実施しなかったもののうち、判定に関わるのは
   (a) 17 SAMS-VAE の条件単位 ATE 再推論、(b) 02/03/04/08/13/15/16 の `combo_seen2` における
   「モデル自身の単独予測」基準（GPU 24〜26 時間）。いずれも限界として本文に明記済み。
7. AWS 費用の後始末（EBS 縮小 → S3 退避 → インスタンス終了）。
   **各操作は実施時に改めて承認が必要**（memory: rba-aws-cost-exit-plan）。
   成果物の保全状況は `docs/phase7/data_preservation.md`。
   - **EBS 縮小は Phase 7d で完了**（3000 GiB → 1000 GiB、全数検証 PASS、`/data` 切替済み）。
   - **次に必要な判断: 旧 EBS `vol0d7e441eb9675f00d`（3000 GiB）を削除してよいか。**
     削除は不可逆である。削除するとデータのコピーは新 EBS `vol05510f0c23797ccf6` の 1 本だけになる
     （**S3 への独立バックアップは未完了、EBS スナップショットの有無も未確認**）。
     切り離しただけでは容量料金は減らず、削除して初めて減る。これは別の判断である。
     保険としてスナップショットを 1 本取る選択肢があるが、費用が発生するため未作成。
   - S3 退避は IAM インスタンスプロファイルが無いため未着手（`docs/phase7/backup_report.md` §4.1）。
   - インスタンス終了は未着手。

### Phase 6 からの持ち越しで Phase 7 中に解決したもの
- 題名は候補 2 を採用（Phase 7 指示で維持が確認された）。
- RBA という名称は維持（Phase 7 指示で確認）。**研究形式そのものの新規性は主張しない**ことを本文に反映した。
- 書誌 2 件（Systema・scELMo）は Phase 7 で照合・修正した。

## 論文別状況
`docs/progress_table.md`、`docs/audits/NN_<Method>.md`、`results/NN_<Method>/status.json`。

## GPU キュー
なし（`/data/rba/logs/gpu_queue.tsv` の最終行は 2026-12-21T08:40:07Z の END rc=0）。

## データ配置
| パス | 内容 |
|---|---|
| `/data/rba/raw/` | 共有の生データ（GEARS 版 Norman ほか各論文の配布データ） |
| `/data/rba/processed/<NN_Method>/` | 論文別の前処理済みデータ・分割 |
| `/data/rba/models/` | 公開重み |
| `/data/rba/runs/<NN_Method>/` | 学習・予測結果 |
| `/data/rba/logs/` | GPU キュー記録とジョブログ |

使用量: `/data` 363 GB / 984 GB（37%、2026-12-27 の Phase 7d 移行後）。
