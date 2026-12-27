# Phase 7 最終報告 — 投稿前最終修正

作業日: 2026-12-27 / 起点コミット: `17bc1fc` / 方針: **新たな大規模計算・モデル開発は行わない**

本報告は Phase 7 指示（§1–§11）への対応を、指示の節番号に沿って記録する。
数値の訂正履歴は `docs/revision_notes.md` §M に、主張と根拠の対応は `docs/claim_evidence_matrix.tsv`
（C69–C77 を追加、計 77 件）に、投稿先候補は `docs/journal_candidates.md` にある。

研究名称「Retrospective Benchmark Audit（RBA）」と表題
"Beyond Model Complexity: A Retrospective Benchmark Audit of Combinatorial Genetic Perturbation
Prediction" は指示どおり維持した。

---

## 0. 完了状況（指示 §11 の完了条件 8 項目）

| # | 完了条件 | 状態 | 主な成果物 |
|---|---|---|---|
| ① | ChatGPT 指摘（§2.1–§2.9）の修正 | 完了 | `docs/revision_notes.md` §M.1–M.9 |
| ② | 原稿のブラッシュアップ | 完了 | `manuscript/manuscript.md` |
| ③ | 図表の目視確認と最終修正 | 完了 | 本報告 §6 |
| ④ | 軽量な再実行による Notebook 確認 | 完了 | `docs/phase7/notebook_rerun.md` |
| ⑤ | 書誌情報の修正 | 完了 | `docs/phase7/references_fixes.md`, `references_verification.tsv` |
| ⑥ | 投稿先候補の整理 | 完了 | `docs/journal_candidates.md` |
| ⑦ | 投稿用ファイルの作成 | 完了 | 本報告 §9 |
| ⑧ | GitHub への commit・push | 完了 | 本報告末尾 |

**投稿は実行していない。** 投稿先も確定していない（指示 §8 のとおり）。

---

## 1. ChatGPT 指摘への対応（指示 §2）

各項目の **修正前 → 修正後** と根拠ファイルは `docs/revision_notes.md` §M に一行ずつ記録した。
ここでは要点のみを挙げる。

| 指示 | 内容 | 対応 | revision_notes |
|---|---|---|---|
| §2.1 | Abstract の E3 の数値とモデルが逆 | Additive-Single **0/16**、Additive-Regression **1/16** に訂正。(a) 加法が優れた件数 / (b) 比較手法群で最良の件数 / (c) 主張をカバーできた件数 / (d) 主張が支持されなくなった件数 を書き分け | §M.1 |
| §2.2 | 「原著手法が優れた事例は無い」は不正確 | **scLAMBDA が Wasserstein-2 で加法モデルを有意に上回る**ことを Results 3 の新小節で報告（2 論文・232 行中 17 行）。論文単位 / 尺度単位 / 条件単位を区別 | §M.2 |
| §2.3 | Metric Audit の分母が 16/17 で混在 | **16 論文**（TxPert は実行不能で不在）。12.14%（231,678 全体）と 11.32%（48,567、Fig 3d の集計範囲）の両方を明示 | §M.3 |
| §2.4 | 「3 細胞株」は誤り | **3 実験・2 細胞株（K562, THP-1）・3 摂動方式（CRISPRa, CRISPRi, Cas13d）** に訂正 | §M.4 |
| §2.5 | 加法ベースライン定義の 6 区分 | 正 3 / 和でない 3 / 補完で拡張 1 / 確認不能 3 に数え直し。**scLong ALM を「誤り」と断定しない。TxPert の補完はベースラインを改善する。0.8673→0.9176 は条件集合が違うと明記** | §M.5 |
| §2.6 | 非加法的効果とノイズの表現 | 「ノイズではない」「原理的に予測可能」を削除。**細胞サンプリング誤差のみ / 生物学的レプリケート無し / 131/131 は点推定であって有意性検定ではない / ノイズ床超えは予測可能性を保証しない** を明記 | §M.6 |
| §2.7 | 遺伝子加法空間と低ランク | 77.70% / 22.30% / cross-fit 差 0.1337 を採用。**部分空間は組み合わせ軸（col(X), 131×73, rank 71）であって発現軸ではない**ことを数式で明示。新規モデル開発なし | §M.7 |
| §2.8 | 事前登録の表現 | 「外部サービスに登録していない」と明記し、全 18 箇所を pre-specified 系に置換（他研究を指す 1 件のみ維持）。計画の改訂履歴を提示 | §M.8 |
| §2.9 | その他の過剰な主張 | 7 種類の過剰主張を削除・限定。**Additive-Single の適用条件と Additive-Regression の識別可能性を別々に記述**し、初稿の「Regression の方が適用範囲が広い」を訂正 | §M.9 |

---

## 5. 原稿のブラッシュアップ（指示 §5）

| 項目 | 修正前 | 修正後 |
|---|---|---|
| Abstract 語数 | 401 語 | **295 語**（目安 250 語に対しやや超過。§7 の未確認事項を参照） |
| 本文語数（Abstract 以降） | — | 約 10,280 語 |
| 太字 | 247 箇所 | **152 箇所**。run-in heading として機能する 63 箇所を残し、文中の強調 90 箇所超を削除 |
| ファイルパス・検証ログ | 本文に散在 | 本文から削除。Supplementary Methods と GitHub に移した |
| エージェントへの指示履歴・作業報告 | 本文に残存 | 削除 |
| 著者情報 | 無し | `[AUTHORS — to be completed]` ほか**プレースホルダー**（所属・連絡先・謝辞・利益相反・Funding） |

実施した具体的な編集:

- **Results に混ざっていた規範的な文 3 件**を Recommendations の導入に移した。
- **他の研究者を非難するように読める表現 8 箇所**を客観的な記述に置き換えた。例:
  "TxPert: the mis-defined additive baseline, quantified" → "TxPert: how far its additive baseline
  departs from a sum"、"M3 — implementation and specification problems break comparability" →
  "differences in implementation and specification limit comparability"。
- **セクション間の重複**を機械的に検査した（文を正規化し、5 文字以上の語の多重集合で近似重複を判定）。
  **異なるセクションにまたがる近似重複は 0 件。**
- **Figure 引用の網羅性**: Fig 1b, 2b, 4c, 5b, 6a が本文から引用されていなかったため追加した。
  `tests/test_phase6.py::test48` が全パネルの引用を強制する。
- **生成 AI 利用の開示を実態に合わせて書き直した。** 修正前は "Every quantitative statement produced by
  the agent was checked against the corresponding output file" と書いており、人間による独立検証と
  読まれうる表現だった。修正後は、照合が claim-evidence 表と自動テストによるものであること、
  **それが人間による独立した再計算ではないこと**を明記した。
  Language editing では数値と主張の範囲を変更していない。

---

## 6. Figure・Table の最終確認（指示 §6）

Main Figure 1–6 を PNG にレンダリングして**すべて目視確認した**。
修正はすべて生成コード（`scripts/phase6/make_figures.py`）の変更で行い、画像の手作業加工は行っていない。
PNG / SVG / PDF の 3 形式を維持している。

| 図 | 目視で見つかった問題 | 対応 |
|---|---|---|
| Fig 1 | 無し（パネル b の「metric 16 / 17」は §2.3 の訂正と整合） | — |
| Fig 2 | パネル c の NA 注記がパネル d のタイトルに重なっていた | 注記をパネル c のタイトルに短縮して統合 |
| Fig 3 | パネル a が §2.5 の旧 4 区分のままだった／パネル b に "pre-registered threshold" | **5 区分に描き直し**（`assert len(mis)==3 and len(ext)==1 and len(unk)==3` で固定）／"threshold 0.90, set in advance" に変更。凡例・注記・パネル c ラベルの重なりも解消 |
| Fig 4 | 無し（Phase 6 で 3 回の目視反復を経て確定） | — |
| Fig 5 | 軸ラベル "two **independent** half-samples" が独立レプリケートと誤読される | "reliability between **cell** half-samples" に変更（パネル a, b 両方） |
| Fig 6 | パネル d の注記が "red label" だが実際の色は橙 | "orange label" に変更 |

**図中の数値と元 TSV の照合**: `manuscript/tables/figure_source_data/` の 24 ファイルに全パネルの
元データを出力しており、`tests/test_phase6.py` の test40–test43, test47 が
Figure 2a の再現件数（7 と 4）、Figure 4b の区間の広がり（2.1–2.3 倍）、
122 倍が原著手法に帰属されていないこと、などを元データから再検査する。
Figure 3a は再分類後も assert で件数が固定されている。
色覚多様性: 配色は Okabe–Ito 系（`make_figures.py` の `C`）で、系列はハッチパターンでも区別している。

**Supplementary Figures**: `results/` 以下の 87 枚の PNG のうち解析レベルの 45 枚から、
**Main Figure と重複しない 18 枚**を選定し、番号・掲載順・キャプションを整備した。
Main Figure と内容が重なる低ランク図・CI 幅図・信頼性図は除外した。

- 生成: `scripts/phase7/build_supplementary_figures.py` → `manuscript/supplementary_figures.pdf`
  （1 図 1 ページ、キャプションと**元ファイルのパス**を各ページに記載）
- キャプション本文: `manuscript/supplementary_figure_legends.md`
- **個別の PNG / SVG は削除していない。** PDF は便宜的な束ねである。

| # | 内容 | 出典 |
|---|---|---|
| S1 | 合成データでの 8 尺度の挙動（M2 の合成側） | `phase4/metric_audit/figures/fig1_*` |
| S2 | 尺度ごとの No-Change 判別能 | `fig2_nochange_ratio_by_metric` |
| S3 | 加法モデルが負ける尺度と条件 | `fig3_additive_loses_by_metric` |
| S4 | Wasserstein-2 対 平均 MSE（scLAMBDA の反例の背景） | `fig4_w2_vs_mean_mse` |
| S5 | 加法成分と ε の幾何（cos < 0） | `phase4/nonadditive/figures/fig05_*` |
| S6 | ε のスペクトルと実効ランク | `fig08_spectrum_effective_rank` |
| S7 | ε R² の ε=0 帰無分布との校正 | `fig12_eps_r2_vs_eps0_null` |
| S8 | ε に含まれるサンプリングノイズ | `phase4/noise_ceiling/fig5_epsilon_noise` |
| S9 | バッチ・コンストラクト変動（レプリケート不在の根拠） | `fig2_batch_and_construct` |
| S10–S12 | Norman / Replogle / Wessels の学習曲線 | `phase4/learning_curve/` |
| S13 | 被覆の形（hub / random / spread） | `coverage_shape` |
| S14 | 生成構造別シミュレーション | `simulation_structures` |
| S15 | biolord アブレーション（C1） | `phase6/13_biolord/figures/` |
| S16 | GenePert の要因分解（C2） | `phase6/14_GenePert/` |
| S17 | TxPert の加法ベースライン乖離（C3） | `phase6/11_TxPert/` |
| S18 | 論文ごとの加法モデル適用率 | `phase5/figures/fig2_applicability` |

---

## 9. 投稿用ファイルの整備（指示 §9）

`manuscript/` の構成:

| ファイル | 生成方法 | 備考 |
|---|---|---|
| `manuscript.md` | 手書き（**マスターコピー**） | 以下 2 つはここから生成する |
| `manuscript.docx` | `scripts/phase7/build_manuscript.sh`（pandoc 3.15） | 目次つき。**Main Figures を末尾に挿入** |
| `manuscript.pdf` | 同上（PDF エンジンは **typst 0.15.1**） | 28 ページ。本文 → References（p.20）→ Figures（p.21–28） |
| `references.bib` | 書誌確認サブエージェントが更新 | §3 参照 |
| `figure_legends.md` | 手書き | 図 → 生成スクリプト → 元データ の対応表つき |
| `supplementary_methods.md` | 手書き | |
| `supplementary_figure_legends.md` | `build_supplementary_figures.py` が生成 | |
| `supplementary_figures.pdf` | 同上 | 18 図、1.6 MB |
| `supplementary_tables.xlsx` | `scripts/phase7/build_supplementary_tables_xlsx.py` | **22 シート**（Index + Table ごとに 1 シート） |
| `figures/` | `scripts/phase6/make_figures.py` | fig1–6 × PNG/SVG/PDF = 18 ファイル |
| `tables/` | `scripts/phase7/sync_supplementary_tables.py` | 21 の TSV + 索引 + 図の元データ 24 ファイル |

**PDF エンジンについて**: conda の `texlive-core` は `pdflatex.fmt` を生成できず
（`fmtutil` が `mktexlsr.pl` を見つけられない）、pdflatex では PDF を作れなかった。
パッケージのダウンロードを必要としない **typst** に切り替えた。
システムレベルの変更は行っていない（conda 環境 `rba-doc` の追加のみ）。

**個別の画像ファイルと TSV はすべて保持している。** PDF や Excel に統合したことを理由に削除していない。

---

## 10. 最終品質管理（指示 §10）

- **テスト**: `python -m pytest -q tests/` → 全件パス（§7 に実行時点の件数を記す）。
- **主要数値の元データからの再照合**: Notebook 18 の再実行後に
  `rank_changes.tsv.gz` を読み直し、231,678 行・16 論文・12.14%・11.32%・per-paper 2.2–29.2%・
  16/16 が 0 より大、をすべて確認した（再実行前後で**非圧縮内容のハッシュが一致**）。
- **claim-evidence 表**: C69–C77 を追加し、Phase 7 で訂正した 9 項目それぞれに根拠ファイルを対応させた。
  `test04` が全ての根拠ファイルの実在を検査する。
- **引用**: pandoc + citeproc で PDF を生成し、未解決の引用マーカー（`[@key]`、`[?]`）が
  **0 件**であることを PDF のテキスト抽出で確認した。
- **PDF / Word のレイアウト確認**: PDF を開いて 28 ページ、表題・著者プレースホルダー・Abstract・
  References（p.20）・Figures（p.21–28）の並びを確認した。図キャプションの重複
  （"Figure 6: Figure 6 | ..."）を生成スクリプト側で解消した。
- **独立したサブエージェントによる査読**: 実施した（§4 と `docs/phase7/referee_review.md`）。

---

## 3. 書誌情報の修正（指示 §3）

独立したサブエージェントが全 65 件（修正後 **68 件**）を照合した。
詳細は `docs/phase7/references_fixes.md`（旧値 → 新値を全件記載）と
`docs/phase7/references_verification.tsv`（11 列 × 68 行）。

**指示が名指しした 3 件**:

| 文献 | 結果 |
|---|---|
| **Systema** | Crossref で確定: *Nat Biotechnol* **44(6):1050–1059, 2026**, doi `10.1038/s41587-025-02777-8`（online 2025-08-25 / print 2026-06）。`docs/literature_audit.md` §7 の「2025」は**オンライン年**だった。§7 を表に書き換え、`.bib` に `systema_vinas_2026` を追加（本文では未引用） |
| **scELMo** | **`.bib` の 2026 が正しい**（Crossref print 2026-02、PubMed PMID 41726097: epub 2026-01-30 / print 2026-02-13）。誤記は §7 ではなく `docs/literature/candidates/C03_screening_others.md` の「Patterns 2025」にあり、そちらを修正 |
| **Holm 1979** | `holm_1979` を追加。zbMATH Open（Zbl 0402.62058）と OpenAlex（W2121044470）の 2 系統で *Scandinavian Journal of Statistics* **6:65–70 (1979)**, Sture Holm を確認。**DOI は実在しない**（Crossref に ISSN 0303-6898 の 1979 年コンテンツ 0 件。二次情報が示す `10.2307/4615733` は doi.org・Crossref とも 404）。したがって `.bib` に DOI を書かない |

**プレプリント年と正式出版年の混同を解消した 3 件**:

- **TxPert が Nature Biotechnology に出版されていた**（doi `10.1038/s41587-026-03113-4`、online **2026-05-01**、
  題名と著者順がプレプリントから変更）。Phase 0 の文献監査（2026-12-10）はこれを見落としていた。
  **対応**: arXiv 版（監査対象）と査読版の両方を `.bib` に収録し、互いを note で参照させた。
  **本文は arXiv 版を引用したままとする**（監査したのはそちらだから）。
  Supplementary Methods S1 に「査読版が存在するが、その主張文言は未照合であり、
  本監査の判定を査読版に移さない」と明記した。
- **PerturBench** も NeurIPS 2025 会議録として出版済み（doi `10.52202/085713-3225`, pp.106937–106977）。
  キーを `perturbench_wu_2024` → `perturbench_wu_2025` に改名（本文未引用のため影響なし）。
- **Pineau et al.** を JMLR 22(164):1–20, 2021 に差し替え（Phase 6 で「ページ番号未確認」だった点が解消）。

他 11 件のプレプリントは bioRxiv / arXiv API で**査読版が存在しないことを確認**した。

**全件照合の結果**: Crossref 59 件 / DataCite+arXiv 8 件 / zbMATH+OpenAlex 1 件。
題名・全著者（姓の順序まで機械比較）・年・誌名・巻号頁の**実質的な不一致は 0 件**。
キー重複 0、未定義キー 0、波括弧 732/732 で釣り合い。

**本文引用の追加**（Phase 7 で統括が実施）: 本文・Supplementary Methods が手法名を挙げながら
引用キーを付けていなかった箇所に引用を追加した —
ridge [@ridge_hoerl_1970]、bootstrap [@bootstrap_efron_1979]、TOST [@tost_schuirmann_1987]、
および NumPy / SciPy / pandas / scikit-learn / Matplotlib / Scanpy / AnnData / PyTorch /
PyTorch Geometric / scvi-tools（Supplementary Methods S12）。

**RBA 関連の先行研究との相違点**は Discussion に記載済みで、**研究形式そのものの新規性は主張していない**
（Phase 6 で Ferrari Dacrema et al. 2019 など実質同一設計の先例を特定済み）。

### 3.1 未確認（理由つき）

- Holm 1979 の**号数**と **JSTOR stable URL**。JSTOR は匿名クライアントに bot チャレンジを返し、
  Wayback スナップショットも同様。機関契約が必要。
- Scouter / GenePT 査読版の**誌面年**（Crossref に print 日付が無い。Phase 6 から未解決）。
- PyTorch の頁番号、shoeibi の SAC '27 採択（arXiv コメントのみが根拠）。

---

## 4. Notebook の最終確認（指示 §4）

独立したサブエージェントが実行した。詳細は `docs/phase7/notebook_rerun.md`、
ファイル単位の照合は `docs/phase7/notebook18_{before,after,final}.tsv`。
**GPU は一切使用していない。GPU を必要とする Notebook の通し再実行は行っていない**（指示どおり）。

### 4.1 実際に実行したもの（6 本、すべて CPU）

| Notebook | 所要 | 結果 | 既存結果との一致 |
|---|---|---|---|
| `18_MetricAudit` | 377 s | 完走（50/50 セル、実行番号 1–50 の連番、未実行 0） | 50 件中 46 一致 |
| `20_NonAdditiveEffect` | 42 s | 完走 | 58 件中 41 一致、残りは表記・SVG ID のみ |
| `21_NoiseCeiling` | 29 s | 完走 | 45 件中 39 一致、差は SVG ID のみ |
| `22_LearningCurve` | 45 s | 完走 | 70 件中 65 一致、差は SVG ID のみ |
| `23_Simulation` | 4 s | 完走 | 70 件中 69 一致、差は SVG ID のみ |
| `24_IntegratedAnalysis` | 3 s | 最終セルのみ失敗 | TSV・PNG 30 件すべて一致 |

**20–23 はキャッシュ（`RECOMPUTE=0`）を読む経路の検証であり、重い計算の再現ではない。**
`00_additive_validation` と論文別 01–17 は実行せず、**静的検査のみ**（24 本すべてで
コードセルが構文上有効、実行順が上から下、kernel が記録されている）。

### 4.2 依頼の対象だった DE 軸セル 3 件

**実行して出力を保存した。** `primary_axis_{index,reaggregation,winner_comparison}.tsv` と
`de_axis/*.npz` は**内容の md5 まで既存結果と完全一致**（724 行、96 組中 0 件が軸入替で勝敗変化、
`n_degenerate=0` が 6 pack）。本文の「19,264 空間で 15 → 0、5,045 空間で 8 → 0」も再現した。
`tests/test_phase6.py::test50` を「未実行セルが 0 件かつ実行番号が 1..N の連番」に書き換えた
（逆戻り検出に転用）。

### 4.3 再実行で判明した 3 件

1. **3 セルは「記録が無い」だけでなく、保存時の状態では通し実行できなかった。**
   セル 74 のローカル変数 `prop` が上流セル 35 の DataFrame `prop` を上書きし、図 2 のセルが
   `TypeError` で停止していた。通し実行のため 1 箇所だけ `prop_methods` に改名した
   （計算値は不変。出力表の一致で確認済み）。
   `docs/phase4a_metric_audit.md` 冒頭の「上から順に実行可能」はこの修正で初めて成立する。
2. **コミット済みの `fig2_nochange_ratio_by_metric` と `fig3_additive_loses_by_metric` が古かった。**
   mtime が図 03:13 < 表 03:44/03:46 で、「提案手法判定のバグ修正」後に図だけ再生成されていなかった
   （当時も同じ `TypeError` で止まったと見られる）。**再生成した図に差し替えた。**
   この 2 枚は Supplementary Figure 2・3 の出典なので、統括が補足図を作り直した
   （§6 参照。キャプションの数値も元データから取り直した）。
3. **並行作業との競合が 1 件発生した。** Notebook 18 が `metric_inventory.tsv` を途中状態にしている間に
   `manuscript/tables/table_S6.tsv` が列の足りない版で再生成された。`git checkout HEAD --` で復旧し、
   その後 `scripts/phase7/sync_supplementary_tables.py` で正しい版に同期した。
   **教訓**: 重い再実行と原稿ビルドを同時に走らせない。

### 4.4 2 回目の実行（ラベル修正後）

指示 §2.8 に合わせ、`18_MetricAudit` の図中ラベル
"pre-registered threshold 0.90" → "threshold 0.90, set in advance" に変更して再実行した。
同じ理由で `notebooks/22_LearningCurve.ipynb`（"pre-registered threshold +0.05"）と
`scripts/papers/` の 3 ファイルのコメントも書き換えた。
**コード・Notebook 中の "pre-registered" は 0 件になった。**

---

## 7. 独立した査読（指示 §10）

独立したサブエージェントに査読者の立場でのレビューを依頼した。
報告は `docs/phase7/referee_review.md`。**総合判定は Major revision。**

指摘された Major 4 件のうち **4 件すべてを本フェーズで修正した**（いずれも追加計算は不要だった）。
検証はすべて統括が元データから再計算して行った。

| # | 指摘 | 検証結果 | 対応 |
|---|---|---|---|
| M-1 | 「退化条件で No-Change が提案手法より良いのは 8 pack 中 7」の **34 倍は GeneCompass 本体ではなく比較手法 GEARS との比**。GeneCompass は実行できておらず提案手法の予測が存在しない | **指摘は正しい。** `degenerate_de_nochange_evidence.tsv` で `is_proposed=True` の行を持つのは 7 pack（06 GeneCompass と 10 PertAdapt は持たない）。その 7 pack で No-Change が勝つのは **6**、最大比は **11.3×（AIDO.Cell）**、次が 8.8×（scFoundation） | 「9 pack のうち提案手法の予測が存在する 7 pack で 6 勝」に書き換え、34× は「比較手法 GEARS に対する比であり別の主張」と明記して分離した |
| M-2 | ノイズ床の数値（10–42×、44.6–51.7×、2.4–9.5%、53×/121×）は **3 本のみが分母**なのに、本文・凡例・Abstract のどこにも書かれていない | **指摘は正しい。** `ceiling_vs_methods_summary.tsv` で `metric=mse_de` を持つのは 03 AttentionPert・05 scFoundation・07 AIDO.Cell の 3 本のみ（相関側は 03・04・16 の 3 本） | 本文・Figure 5c 凡例・Abstract のすべてに「3 本（論文名つき）」と分母を明記し、"the papers' own methods" を "those three studies' own methods" に変更した |
| M-3 | Fig 3d の論文別逆転率のうち一部の pack は**その論文自身の手法を含まない**。範囲の下端 2.2%（PertAdapt）がまさにそれ | **指摘はおおむね正しい**（ただし 02 GEARS は GEARS 自身が提案手法なので該当しない）。提案手法を含まないのは **06 GeneCompass・09 scLong・10 PertAdapt の 3 pack**。提案手法を含む 13 pack では 4.0–29.2%・プール 12.2%（5,374/44,025）、参照モデルのみの 3 pack では 2.2–3.0%・プール 2.7% | 本文と Figure 3d 凡例で 13 pack と 3 pack に分けて報告し、「M1 の主張は 13 本に依拠する」と明記した |
| M-4 | 唯一の E3 厳格陽性（GenePert）が、**著者自身の gene-cluster 感度解析では 0 をまたぐ**のに「unchanged」と提示されている | **指摘は正しい。** `results/14_GenePert/claims.tsv`: 主要推定量 [−0.579, −0.090] に対し `genecluster_ci` は **[−0.989, +0.041] no_clear_difference** | 本文に段落を追加し、「主要推定量では陽性、事前指定の感度解析では明確でない。1/16 はより厳しい従属性仮定の下では 0/16 になる数である」と明記。Abstract にも「その 1 件はより厳しい従属性仮定には耐えない」と書いた。**判定規則は事後に変更していない**（Supplementary Methods S4.2 が paired bootstrap を推定量、gene-cluster を感度解析と事前に定めている） |

あわせて、査読で指摘された次の 2 点も修正した:

- 「sparse / unstructured surrogate の参加比は **two orders of magnitude** 高い」→ 124 ÷ 5.24 = **約 24 倍**。
  「約 24 倍」に修正した。
- 「zero-ε baseline」という呼称が Additive-Regression にも及ぶと読まれうる点。
  スコアの原点が ε̂ = 0（= Additive-Single）であり、**Additive-Regression は相互作用項を持たないが
  原点ではない**（主効果を再推定するので ε̂ は恒等的に 0 ではない）ことを明記した。

**未対応として残した指摘**（Moderate 11 件・Minor。`docs/phase7/referee_review.md` §2–§3）:
「evaluation pack」の用語定義、M4（NaN→0 置換）の影響量の定量、事後探索した陽性遺伝子・組合せへの
帰無期待値、Results と Discussion の役割分担のさらなる整理、同一留保の反復の削減など。
**いずれも計算を追加せずに対応できる**と査読者も評価している（同報告 §6）。次のサイクルで扱う。

---

## 8. ユーザーの判断が必要な事項

1. **投稿先の決定**（`docs/journal_candidates.md`）。本段階では確定していない。
   最大の障害は語数: 本文約 10,300 語に対し Nature Methods の Analysis は 3,000 語（裁量 5,000 語）。
   語数制限の無い Genome Biology / PLOS Computational Biology / eLife なら圧縮不要。
2. **出版社サイトの自動取得が広く拒否された**（nature.com・biomedcentral.com は 503、
   cell.com・plos.org は 403）ため、Nature 系・BMC 系の投稿規程は Wayback Machine の
   スナップショット（出版社自身のページ、日付併記）に依拠している。**投稿前に本人による一次確認が必要。**
3. **著者名・所属・連絡先・謝辞・利益相反・Funding はプレースホルダーのまま。**
4. **Abstract が 307 語**で、指示の目安 250 語を超えている。
   M-2・M-4 の分母と留保を書き加えた結果であり、これ以上削ると査読で指摘された不正確さに戻る。
   目安に合わせるか、語数制限の緩い誌を選ぶかの判断。
5. **TxPert の引用版**。本文は監査対象である arXiv 版を引用したままにした。
   査読版（Nat Biotechnol 2026-05-01）の主張文言は未照合である。
6. **査読サブエージェントの Moderate 11 件**を次サイクルで扱うか。
7. AWS 費用の後始末（EBS 縮小 → S3 退避 → インスタンス終了）。各操作は実施時に改めて承認が必要。

---

## 9. 本フェーズで実施していないこと

- **新たな大規模計算・GPU 計算**: 実施していない（追加 GPU 時間 0）。
- **新規モデルの開発**: 実施していない。
- **投稿**: 実施していない。投稿先も確定していない。
- **AWS リソースの変更・EBS の削除・S3 への退避・インスタンスの終了**: 実施していない。
- **特定誌に合わせた原稿の大幅な変更**: 実施していない。
- **GPU を要する Notebook の通し再実行**: 実施していない。
