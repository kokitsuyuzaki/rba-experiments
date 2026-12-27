# Phase 6 — 引用文献の実在性検証ノート

Date: 2026-12-27 / 担当: 文献サブエージェント / 対象: `manuscript/references.bib`
機械可読の検証表: `docs/phase6/references_verification.tsv`（1 文献 1 行）

本ノートは、ユーザー指示（2026-12-27）「引用文献の実在性、DOI、論文年、著者名を確認する。架空の引用や
未確認の数値は記載しない」に対する作業記録である。**推測で補完した書誌情報は 1 件も含まない。**

---

## 1. 検証方法

| 検証手段 | 用途 | 備考 |
|---|---|---|
| Crossref REST API `https://api.crossref.org/works/<DOI>` | 査読誌・bioRxiv・NeurIPS proceedings の全件 | 匿名アクセス。タイトル / 全著者 / 発行年 / 誌名 / 巻号頁 / DOI の 5 点以上を照合 |
| Crossref 検索 `works?query.bibliographic=` | DOI を docs に記録していなかった文献の同定 | 同定後に DOI 直接照会で再確認 |
| DataCite REST API `https://api.datacite.org/dois/<DOI>` | arXiv DOI（`10.48550/arXiv.*`）6 件 | arXiv DOI は Crossref には登録されていない（404）ため |
| arXiv API `export.arxiv.org/api/query?id_list=` | 同上（著者名・投稿日の二重確認） | |
| 出版社ページ | `sklearn_pedregosa_2011` の巻号頁（jmlr.org/papers/v12/pedregosa11a.html） | |

- リクエストには **ユーザーの氏名・メールアドレス等の個人情報を一切含めていない**（User-Agent は
  `RBA-reference-checker/1.0 (automated bibliography verification)` という汎用名）。認証を要する取得元は使用していない。
- `.bib` の著者表記は Crossref（arXiv 分は DataCite / arXiv API）が返す正式表記に合わせ、
  非 ASCII 文字は BibTeX のアクセント命令にエスケープした（最終ファイルは 100% ASCII）。
- タイトルは二重波括弧 `{{...}}` で囲み、`scGPT` / `biolord` 等の大小文字を保護した。

## 2. 件数

| 区分 | 件数 |
|---|---|
| `manuscript/references.bib` の収録件数 | **53**（全件 `doi` フィールドあり、キー重複なし、波括弧対応あり） |
| `confirmed` | **53** |
| `mismatch_with_registry` | **0** |
| `unconfirmed`（`.bib` に収録せず、検証表にのみ記録） | **3** |

内訳（`.bib` のセクション構成）:

| セクション | 件数 | 内容 |
|---|---|---|
| (A) 監査対象 17 論文 | 17 | 01–17。査読版があるものは査読版 |
| (A') 個別に引用する preprint | 2 | 01 CPA の preprint、17 SAMS-VAE の arXiv 版 |
| (B) 使用データセットの原著 | 9 | Norman / Replogle×2 / Wessels×2 / Dixit / Adamson / Datlinger / scPerturb |
| (C) 出発点・関連研究 | 11 | Ahlmann-Eltze（査読版＋preprint）、PerturBench、Csendes、GPerturb、scELMo、GenePT（査読版＋preprint）、Cole（GenBio）、CellOracle、Geneformer |
| (D) 実際に使ったソフトウェア | 10 | NumPy / SciPy / pandas / scikit-learn / Matplotlib / Scanpy / anndata / PyTorch / PyTorch Geometric / scvi-tools |
| (E) 統計・方法論 | 4 | ridge 回帰、bootstrap、BH 補正、TOST |

## 3. `docs/audit_registry.tsv` との照合

登録簿の `doi` 列・`preprint_doi` 列に記載された **28 件の DOI をすべて照会した**（`id` 01–17）。

- **不一致は 0 件。** 28 件すべてが実在し、登録簿の `paper_ref`（筆頭著者）・`venue_year`（誌名・年）と整合した。
- `id` 11 TxPert（`10.48550/arXiv.2505.14919`）と `id` 17 SAMS-VAE の `preprint_doi`（`arXiv 2311.02794`）は
  Crossref に登録が無い（arXiv DOI）ため、DataCite と arXiv API で確認した。いずれも `state: findable`。

登録簿の記載は正しいが、本文執筆時に注意すべき点を以下に挙げる（**不一致ではなく補足**）。

| id | 事項 |
|---|---|
| 02 GEARS | Crossref の `issued` は 2023（オンライン公開）、`published-print` は 2024。登録簿の「Nat Biotechnol 2024 (online 2023)」と整合する。`.bib` では誌面の年（**2024**）を採用した（Nat Biotechnol 42(6):927–935） |
| 07 AIDO.Cell | 論文タイトルに手法名が含まれない（"Scaling Dense Representations for Single Cell with Transcriptome-Scale Context"）。本文で "AIDO.Cell" と書く場合は手法名であって題名ではない旨が分かる記述にすること |
| 08 Scouter | Crossref は `published-online` 2025-12-05 のみを持ち、`published-print` が無い。一方で巻号は Nat Comput Sci **6(1):21–28** である（volume 6 の誌面は 2026 年 1 月号と推定されるが、**Crossref に印刷版の日付が無いため推定であり確認していない**）。登録簿どおり **2025** を採用した |
| 09 scLong | 査読版（Nat Commun 17:2380, 2026）の著者は **16 名**で、`docs/literature/09_scLong.md` §1 の著者欄と一致する。preprint 版（bioRxiv 2024）は 17 名で、査読過程で 1 名減っている |
| 06 GeneCompass | 査読版（Cell Res 34(12):830–845）の著者は **141 名**で、37 番目に団体著者 "The X-Compass Consortium" が入る。preprint 版は 49 名。`.bib` には Crossref の 141 名をそのまま収録した（長いため、本文スタイルに応じて `et al.` 短縮は組版側で行うこと） |
| 03 AttentionPert | Crossref の著者 5 名（Bai, Ellington, Mo, Song, Xing）は登録簿の `paper_ref` と完全一致 |

## 4. 査読版 / preprint の扱い

- **原則**: 査読版がある 10 本（01, 02, 03, 04, 05, 06, 08, 09, 10, 13）は査読版のみを収録し、preprint の
  エントリは作らなかった。preprint しか存在しない 6 本（07 AIDO.Cell, 12 scLAMBDA, 14 GenePert,
  15 scGenePT, 16 SC-MAMBA2, および 11 TxPert の arXiv 版）は `journal = {bioRxiv}` または `{arXiv}` と
  `note = {Preprint}` を付けて収録した。
- **例外的に preprint も収録した 3 件**と、その理由:
  1. `cpa_lotfollahi_2021_preprint`（10.1101/2021.04.14.439903）— 登録簿が `preprint_doi` に記載しており、
     かつ **題名が査読版と異なる**（Crossref が返す題名は "Learning interpretable cellular responses to complex
     perturbations in high-throughput screens"、査読版は "Predicting cellular responses to ..."。
     `docs/literature/01_CPA.md` §1 によれば v1 の題名はさらに別の "Compositional perturbation autoencoder ..."）。
     版によって題名が変わるため、preprint を指す場合は別エントリで指す必要がある。
     なお **preprint 本文は取得しておらず、Norman 解析が含まれるかは未確認**（同 §1）。収録したのは書誌のみ。
  2. `ahlmanneltze_2024_preprint`（10.1101/2024.09.16.613342）— 監査対象のうち 09 scLong・12 scLAMBDA・
     14 GenePert が **preprint 版（2024）を引用している**ため、「原著が何を引用したか」を正確に書くには
     preprint 版の書誌が必要（査読版は `ahlmanneltze_2025`、Nat Methods 22:1657–1661, 2025）。
  3. `genept_chen_2023_preprint`（10.1101/2023.10.16.562533）— 14 GenePert / 15 scGenePT 等が使用した
     GenePT 埋め込み（Zenodo 10833191）は preprint 版に対応する配布物であり、査読版
     （Nat Biomed Eng 9(4):483–493、`genept_chen_2024`）とは別に参照する必要があるため。
- 17 SAMS-VAE は査読版（NeurIPS 2023 proceedings, 10.52202/075280-0001）を主とし、登録簿が
  `preprint_doi` に記載している arXiv 版も `samsvae_bereket_2023_preprint` として収録した。両者は同題名。

## 5. 発行年に注意を要する文献

| bibkey | `.bib` の year | 根拠 | 注意点 |
|---|---|---|---|
| `gears_roohani_2024` | 2024 | Crossref `published-print` 2024 | `issued`（オンライン）は 2023 |
| `wessels_2023` | 2023 | Crossref `published-print` 2023 | `issued` は 2022。Nat Methods 20(1):86–94 |
| `scouter_zhu_2025` | 2025 | Crossref `published-online` 2025-12-05 | 印刷版の日付は Crossref に無い（§3 参照） |
| `genept_chen_2024` | 2024 | Crossref `published-online` 2024-12-06 | 巻号は Nat Biomed Eng **9(4):483–493**。印刷版の日付は Crossref に無い |
| `scelmo_liu_2026` | 2026 | Crossref `published-print` 2026-02（Patterns 7(2):101431） | **`docs/literature/candidates/C03_screening_others.md` は「Patterns 2025」と記載しており、Crossref の 2026 と食い違う。** docs 側の記載を 2026 に直すか、「2025 年にオンライン先行、誌面 2026 年 2 月号」と確認できるまで保留するかは統括の判断事項（本検証では Crossref の値を採用した） |

## 6. DOI を持たない／DOI の帰属に注意を要する文献

| bibkey | 状況 |
|---|---|
| `sklearn_pedregosa_2011` | JMLR は DOI を発行しない。`.bib` の `doi` は**同一論文の arXiv レコード**（10.48550/arXiv.1201.0490、DataCite で `findable`）であり、その旨を `note` に明記した。巻号頁（12(85):2825–2830）と著者 16 名は **jmlr.org の論文ページで確認**した（arXiv 版は著者 19 名で、公表版と異なる。公表版の 16 名を採用） |
| `pytorch_paszke_2019` | NeurIPS 2019 proceedings に Crossref DOI が無い。`doi` は arXiv レコード（10.48550/arXiv.1912.01703）。**頁番号は確認できなかったため記載していない**（`note` に明記） |
| `pyg_fey_2019` | 同上（10.48550/arXiv.1903.02428）。arXiv の `journal_ref` は空のため、ワークショップ採択の有無は記載していない |
| `perturbench_wu_2024`, `txpert_wenkel_2025` | arXiv のみ（査読版は確認できず）。`note = {Preprint, arXiv:...}` |

## 7. 未確認（`.bib` に収録しなかった）文献

| 文献 | 理由 |
|---|---|
| Holm, S. (1979) "A simple sequentially rejective multiple test procedure", Scandinavian Journal of Statistics 6(2):65–70 | **DOI を確認できなかった。** Crossref の書誌検索では当該論文のレコードが返らない（JSTOR のみの収録とみられる）。`docs/experiment_plan.md` §7.3 が副次比較に Holm 補正の併記を挙げているため本文で引用する可能性があるが、**DOI を推測で作らない**方針に従い `.bib` から除外した。引用が必要なら、巻号頁のみを本文の References に手書きで加えるか、DOI 無しのエントリを許容するかを統括が判断すること |
| Gaudelet et al. (2024)（"SALT & PEPER"、単独効果の線形結合） | `docs/literature/candidates/C04_GenePert.md` §1 が GenePert の Introduction 引用として言及しているのみで、**docs に題名・掲載先が記録されていない**。Crossref 書誌検索で一致候補なし、arXiv の検索エンドポイントは本作業時に応答しなかった（`id_list` 照会は動作）。同定不能 |
| Märtens et al. (2024)（ICLR MLGenX workshop, LLM 埋め込み） | 同 C04 §関連候補に名前だけが記録されている。題名が記録されておらず同定できない。ワークショップ論文で DOI が無い可能性が高い |

いずれも **RBA の主張の根拠には使っていない**（原著の Introduction の引用関係の記述にしか現れない）。
本文で言及する場合は「原著が引用している」事実として書き、書誌を断定しないこと。

## 8. ソフトウェアの採否根拠（(D) セクション）

「実際に使ったか」は `envs/*.yml` と `scripts/` / `notebooks/` / `tests/` の `import` 文で判定した。

| 収録した | 根拠 |
|---|---|
| NumPy, pandas, SciPy, scikit-learn, Matplotlib, Scanpy, anndata | `scripts/` と `notebooks/` の import 出現数（numpy 90, pandas 52, scipy 34, scanpy 22, anndata 20, matplotlib 19, sklearn 12）。`envs/rba-additive.yml` にも全て含まれる |
| PyTorch | `torch` の import 21 件（原著実装の実行）。各 `envs/<NN>_*.yml` に版を記録 |
| PyTorch Geometric | `envs/02, 03, 04, 05, 06` に `torch-geometric`（GEARS 系の実装が必須とする） |
| scvi-tools | `envs/04, 09, 13, 15, 16` に `scvi-tools`（CPA / biolord 系の実装が依存） |

| 収録しなかった | 理由 |
|---|---|
| **statsmodels** | `envs/*.yml` には現れるが（scanpy 等の依存として解決されたもの）、**RBA 自身のコードでは一度も import していない**。`notebooks/10_PertAdapt.ipynb` の出現箇所は環境一覧の出力行であり、使用ではない。指示に「使っていないものを入れない」とあるため除外した |
| mamba-ssm, flash-attn 等の手法固有ライブラリ | 特定の原著 1 本の実装のみが要求する依存（16 SC-MAMBA2 の mamba-ssm 2.2.2 等）。版は `envs/16_SC-MAMBA2.yml` 等に記録済みで、当該手法の原著論文の引用で足りると判断した。個別引用が必要と統括が判断する場合は追加する |
| h5py, pytest, ipykernel | 定型の引用先が無い |

## 9. 統計・方法論（(E) セクション）の対応

| bibkey | 本研究での使用箇所 |
|---|---|
| `ridge_hoerl_1970` | Additive-Regression の ridge（`scripts/rba_additive.py` `_ridge_solve`、切片は無罰則、`lam == 0` は最小ノルム最小二乗） |
| `bootstrap_efron_1979` | `docs/experiment_plan.md` §7.2-3 の条件単位 bootstrap（10,000 回）および遺伝子クラスター bootstrap |
| `bh_benjamini_1995` | DE 遺伝子選択で用いた `scanpy.tl.rank_genes_groups` の既定の多重検定補正（原著の top-20 DE 定義を踏襲した箇所）。**RBA が独自に FDR 補正を適用した解析は無い**ため、引用の要否は本文の記述次第 |
| `tost_schuirmann_1987` | `docs/experiment_plan.md` §8.2-3。**v0.3 では同等性マージンを設定していないため TOST は実施していない。** 「有意差なし＝同等ではない」ことを述べる文脈で引用する想定であり、実施した解析としては書かないこと |

## 10. 確認済みだが収録を見送った文献

| 文献 | 判断 |
|---|---|
| Hedley, Märtens et al. (2026) "GenePT Revisited: Do Better Text Embeddings Make Better Gene Embeddings?" bioRxiv 10.64898/2026.04.16.718976 | Crossref で実在を確認した（3 著者、2026）。ただし `docs/literature/candidates/C04_GenePert.md` が「未精査」と記録しており、本研究の記述の根拠になっていないため `.bib` に入れていない。引用するなら先に精査が必要 |

なお Cole et al. (2026) "Foundation Models Improve Perturbation Response Prediction"
（bioRxiv 10.64898/2026.02.18.706454、20 著者）は、`docs/candidate_screening.md` で
**監査コホートから除外した候補**として根拠を記録しているため、コホート選定の記述で引用できるよう収録した。
`10.64898` は bioRxiv/medRxiv（openRxiv）の新しい DOI prefix であり、Crossref で解決することを確認済み。

## 11. 未確認事項・統括の判断が必要な事項

1. Holm (1979) に DOI 無しエントリを許容するか（§7）。
2. scELMo の年（Crossref 2026 と docs の 2025 の食い違い、§5）を docs 側で訂正するか。
3. 141 著者の GeneCompass、112 著者の SciPy を `.bib` に全著者で保持したままにするか、投稿規定に合わせて
   短縮するか（現状は全著者を保持）。
4. Scouter の印刷版年（2025 or 2026）は Crossref に情報が無く、出版社ページでの再確認が必要か。
5. 本文がどの文献を実際に引用するかが未確定のため、(C)(E) には「報告書で言及がある」ものを広めに収録した。
   執筆後に未引用エントリを削るのは組版側の作業とする。

## 12. 次の作業の提案

- 本文の初稿で実際に使う bibkey を確定し、未使用エントリを整理する。
- 本文で数値を引用する際は、原著の報告値か RBA の再現値かを `docs/audits/NN_<Method>.md` の記載に合わせて
  区別すること（`.bib` は書誌のみを保証し、数値は保証しない）。
