# Phase 7e 引用文献監査 — グループ D（監査対象の手法論文 18 件）

- 実施日: 2026-12-27
- 担当: Claude Code サブエージェント（グループ D）
- 対象 bib: `/tmp/claude-1000/s/183012991968/scratchpad/phase7e/refaudit/D_methods.bib`（18 エントリ）
- 結果表: `docs/phase7/reference_audit_D.tsv`
- 方針: CLAUDE.md §2 に従い、確認できない情報は「未確認」と記載した。すべての事実に一次情報の取得 URL を付した。commit は行っていない。

---

## 0. 結論の要約

| 項目 | 結果 |
|---|---|
| 現行 `manuscript/references.bib` との一致 | **18/18 が一字一句一致**（下記 §1） |
| 書誌 confirmed | 17/18 |
| 書誌 corrected（要訂正・要ユーザー判断） | **1/18（`scouter_zhu_2025` の year）** |
| 書誌 unverified | 0/18 |
| 主張 1（後から追加した 6 件が多重遺伝子摂動を明示的に評価しているか） | **6/6 supported**（一次資料で Figure/Table を直接確認） |
| 主張 1（初期 11 件が摂動応答予測手法の論文か） | **11/11 supported**（留保 1 件: scGPT。§4.2） |
| 主張 2（TxPert の査読版: 2026-05-01, Nat Biotechnol, 題名・著者順が異なる） | **supported**（§5 に新旧対照） |
| preprint → 査読版への移行が新たに見つかった文献 | **なし**（bioRxiv 5 件は 2026-12-27 時点で全て preprint のまま。§3） |

---

## 1. 現行 `manuscript/references.bib` との照合

`D_methods.bib` の 18 エントリを `manuscript/references.bib`（68 エントリ）から同一キーで抜き出し、
空白正規化した上で文字列比較した。**18 件すべてが完全一致**（`samsvae_bereket_2023` のみ、
`references.bib` 側でエントリ直後に続く区切りコメント `% (A') Preprint versions cited separately ...` が
差分として検出されたが、これは次のセクション見出しであり、エントリ本体は一致）。

したがって以下の確認結果はすべて現行 `manuscript/references.bib` にそのまま適用できる。

## 2. 確認に用いた一次情報と確認 URL

### 2.1 一括照合（機械的）

題名と著者（氏名・順序）は、bib の値と一次情報を Unicode 正規化（NFKD, 分音記号除去, ハイフン類の統一,
大小文字・記号の無視）した上で機械比較した。

| key | 題名一致 | 著者数（bib / 一次情報） | 著者順一致 |
|---|---|---|---|
| cpa_lotfollahi_2023 | ○ | 19 / 19 | ○ |
| gears_roohani_2024 | ○ | 3 / 3 | ○ |
| attentionpert_bai_2024 | ○ | 5 / 5 | ○ |
| scgpt_cui_2024 | ○ | 7 / 7 | ○ |
| scfoundation_hao_2024 | ○ | 10 / 10 | ○ |
| genecompass_yang_2024 | ○ | 141 / 141 | ○（下記注 1） |
| aidocell_ho_2024 | ○ | 12 / 12 | ○ |
| scouter_zhu_2025 | ○ | 2 / 2 | ○ |
| sclong_bai_2026 | ○ | 16 / 16 | ○ |
| pertadapt_bai_2026 | ○ | 3 / 3 | ○ |
| txpert_wenkel_2025 | ○ | 15 / 15 | ○（下記注 2） |
| txpert_wenkel_2026 | ○ | 15 / 15 | ○ |
| sclambda_wang_2024 | ○ | 5 / 5 | ○ |
| biolord_piran_2024 | ○ | 4 / 4 | ○ |
| genepert_chen_2024 | ○ | 2 / 2 | ○ |
| scgenept_istrate_2024 | ○ | 3 / 3 | ○ |
| scmamba2_zhao_2024 | ○ | 6 / 6 | ○ |
| samsvae_bereket_2023 | ○ | 2 / 2 | ○ |

- 注 1（genecompass_yang_2024）: Crossref の著者 141 名と bib の 141 名が**順序まで完全一致**した。
  37 番目の `{The X-Compass Consortium}` は Crossref 側では団体著者（`name` フィールド）で、
  bib では波括弧で保護されており、比較スクリプトの姓名分割の差で「不一致」と出るだけの見かけ上の差異である。
  bib に見える氏名の重複（Feng Guihai, Liu Wenhao, Yang Xiaodong など）も Crossref 預託データと同一であり、誤りではない。
- 注 2（txpert_wenkel_2025）: 10 番目の著者について bib は `El Mesbahi, Yassir`（姓 = El Mesbahi）、
  DataCite は `givenName = "Yassir El", familyName = "Mesbahi"` と分割している。
  査読版 Crossref は `given = "Yassir", family = "El Mesbahi"` で bib と一致するため、bib の表記が正しい。
  arXiv API の表示名も "Yassir El Mesbahi"。

### 2.2 各文献の確認 URL とプレプリント／出版版の別

| key | 版の別 | 確認した一次情報 URL |
|---|---|---|
| cpa_lotfollahi_2023 | 出版版（Mol Syst Biol 19(6):e11517, 2023） | `api.crossref.org/works/10.15252/msb.202211517`; `www.ebi.ac.uk/europepmc/webservices/rest/search?query=DOI:"10.15252/msb.202211517"&resultType=core`（PMID 37154091, pageInfo=e11517, printPublicationDate 2023-06-01） |
| gears_roohani_2024 | 出版版（Nat Biotechnol 42(6):927-935） | `api.crossref.org/works/10.1038/s41587-023-01905-6`（online 2023-08-17 / print 2024-06） |
| attentionpert_bai_2024 | 出版版（Bioinformatics 40(Suppl_1):i453-i461） | `api.crossref.org/works/10.1093/bioinformatics/btae244` |
| scgpt_cui_2024 | 出版版（Nat Methods 21(8):1470-1480） | `api.crossref.org/works/10.1038/s41592-024-02201-0` |
| scfoundation_hao_2024 | 出版版（Nat Methods 21(8):1481-1491） | `api.crossref.org/works/10.1038/s41592-024-02305-7` |
| genecompass_yang_2024 | 出版版（Cell Res 34(12):830-845） | `api.crossref.org/works/10.1038/s41422-024-01034-y`; Europe PMC（PMID 39375485, print 2024-12-01） |
| aidocell_ho_2024 | **preprint（bioRxiv v1, 2024-12-03）** | `api.crossref.org/works/10.1101/2024.11.28.625303`; `api.biorxiv.org/details/biorxiv/10.1101/2024.11.28.625303`; `api.biorxiv.org/pubs/biorxiv/...`; Crossref `query.bibliographic` 題名検索; Europe PMC `"AIDO.Cell"` 検索 |
| scouter_zhu_2025 | 出版版（Nat Comput Sci 6(1):21-28） | `api.crossref.org/works/10.1038/s43588-025-00912-8`; Europe PMC（PMID 41350457, dateOfPublication=2026 Jan, printPublicationDate=2026-01-01, pubYear=2026） |
| sclong_bai_2026 | 出版版（Nat Commun 17(1):2380） | `api.crossref.org/works/10.1038/s41467-026-69102-y`; Europe PMC（PMID 41639087） |
| pertadapt_bai_2026 | 出版版（Bioinformatics 42(Suppl_1):btag307） | `api.crossref.org/works/10.1093/bioinformatics/btag307`; Europe PMC（PMID 42412811） |
| txpert_wenkel_2025 | **preprint（arXiv:2505.14919 v1）** | `api.datacite.org/dois/10.48550/arXiv.2505.14919`（version=1, Submitted 2025-05-20T21:13:23Z）; `export.arxiv.org/api/query?id_list=2505.14919`（published = updated = 2025-05-20、v2 は存在しない） |
| txpert_wenkel_2026 | 出版版（Nat Biotechnol, online-first, 巻号頁未付与） | `api.crossref.org/works/10.1038/s41587-026-03113-4`; Europe PMC（PMID 42067667） |
| sclambda_wang_2024 | **preprint（bioRxiv v1, 2024-12-08）** | `api.crossref.org/works/10.1101/2024.12.04.626878`; bioRxiv API details/pubs; Europe PMC PPR951493; 本文 PDF `www.biorxiv.org/content/10.1101/2024.12.04.626878v1.full.pdf` |
| biolord_piran_2024 | 出版版（Nat Biotechnol 42(11):1678-1683） | `api.crossref.org/works/10.1038/s41587-023-02079-x`; 全文 `eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id=PMC11554562&rettype=full&retmode=xml` |
| genepert_chen_2024 | **preprint（bioRxiv v1, 2024-10-29）** | `api.crossref.org/works/10.1101/2024.10.27.620513`; bioRxiv API details/pubs; Europe PMC PPR932187; 本文 PDF `.../10.1101/2024.10.27.620513v1.full.pdf` |
| scgenept_istrate_2024 | **preprint（bioRxiv v1, 2024-10-28）** | `api.crossref.org/works/10.1101/2024.10.23.619972`; bioRxiv API details/pubs; Europe PMC PPR931562; 本文 PDF `.../10.1101/2024.10.23.619972v1.full.pdf` |
| scmamba2_zhao_2024 | **preprint（bioRxiv v1 2024-10-01 / v2 2024-10-26）** | `api.crossref.org/works/10.1101/2024.09.30.615775`; bioRxiv API details/pubs; Europe PMC PPR918417; 本文 PDF `.../10.1101/2024.09.30.615775v2.full.pdf` |
| samsvae_bereket_2023 | 出版版（NeurIPS 2023 proceedings, pp. 1-12） | `api.crossref.org/works/10.52202/075280-0001`; `api.crossref.org/members/29733`; DOI resolve 先 `www.proceedings.com/075280-0001.html`; 公式 BibTeX `proceedings.neurips.cc/paper_files/paper/2023/file/0001ca33ba34ce0351e4612b744b3936-Bibtex-Conference.bib`; 内容確認は `arxiv.org/pdf/2311.02794v2` |

**取得できなかったもの（未確認として記録）**
- Europe PMC の `PMC11554562/fullTextXML` は HTTP 500 を返した（biolord）。代替として NCBI E-utilities の
  `efetch db=pmc` で同じ JATS 全文を取得し、確認に用いた。
- `www.proceedings.com/075280-0001.html` の PDF 本体は有料のため未取得。SAMS-VAE の内容確認は arXiv v2 PDF で行った
  （proceedings 版と内容が同一である保証は取れていないため、「内容確認は arXiv 版」と明記した）。
- arXiv API への `http://` アクセスは 301 を返したため、`https://export.arxiv.org/api/query` を用いた。

---

## 3. プレプリント／出版版の区別（Phase 6 → 7 の間の移行の有無）

グループ D には preprint が 6 件ある（bioRxiv 5 件 + arXiv 1 件）。**Phase 7 以降に新たに査読版が出た文献は
TxPert のみで、それは既に `txpert_wenkel_2026` として収録済みである。**

bioRxiv 5 件について、3 系統の独立な確認をすべて実施した（2026-12-27）:

| key | bioRxiv API `details` の `published` | bioRxiv API `pubs` | Europe PMC 名称検索 | Crossref `query.bibliographic` 題名検索 | 判定 |
|---|---|---|---|---|---|
| aidocell_ho_2024 | v1 のみ, `NA` | "no articles found for published version" | `"AIDO.Cell"`: preprint のみ | 1 位が当該 preprint、査読版なし | preprint のまま |
| sclambda_wang_2024 | v1 のみ, `NA` | 同上 | `"scLAMBDA"`: preprint のみ | 同上 | preprint のまま |
| genepert_chen_2024 | v1 のみ, `NA` | 同上 | `"GenePert"`: preprint のみ | 同上 | preprint のまま |
| scgenept_istrate_2024 | v1 のみ, `NA` | 同上 | `"scGenePT"`: preprint のみ | 同上 | preprint のまま |
| scmamba2_zhao_2024 | v1 (2024-10-01), v2 (2024-10-26), いずれも `NA` | 同上 | `"SC-MAMBA2"`: preprint のみ | 同上 | preprint のまま |

- 題名検索は、TxPert の事例（査読時に題名が変わる）を踏まえ、**題名が変わっていても拾えるように**
  Europe PMC では手法名（`"scLAMBDA"` 等）で検索した。いずれも preprint 以外に該当なし。
- `txpert_wenkel_2025`（arXiv v1）については、査読版が出た後も arXiv に v2 は投稿されていない
  （arXiv API の `published` と `updated` がともに 2025-05-20T21:13:23Z、DataCite の `version` = 1）。
  したがって「本研究が監査した版 = arXiv v1」という bib の note は現在も正確である。

---

## 4. 主張 1 の検証

### 4.1 後から追加した 6 件（追加基準: studies that explicitly evaluate multi-gene perturbations）

**6/6 が多重遺伝子（2 遺伝子以上の同時）摂動を原著自身が明示的に定量評価している。**
以下はすべて原著の本文・Figure 凡例・Table キャプションを一次資料（PDF または JATS 全文）から
直接読んで確認したものである。

| # | 文献 | 該当箇所 | 原著の記述（引用） |
|---|---|---|---|
| 12 | scLAMBDA | **Fig. 5（主対象）**, Fig. 5a の分類, Supp. Fig. 5, Fig. 6a | 抄録: "including single-gene and **combinatorial multi-gene perturbations**"。Fig. 5 キャプション: "Comparison of methods for predicting **multi-gene perturbation outcomes**. ... single-gene test perturbations (c), and **two-gene test perturbations with zero (d), one (e)**, [two (f)] [of the target genes seen in training]"。本文 L229–230: "bations into four categories, including 0/1 seen, 0/2 seen, 1/2 seen, and 2/2 seen"。本文 L199: "single-gene perturbations and **130 two-gene perturbations**" |
| 13 | biolord | **Extended Data Fig. 2b（主対象）**, Results 第 4 段落, Methods "Perturb-seq (two-gene)" | Results: "a dataset suggested in ref. 20 that includes **131 two-gene perturbations** and 105 one-gene perturbations"; "biolord outperforms GEARS in the prediction of unseen one-gene perturbation ... **and two-gene perturbations** (normalized mean squared error, two of two genes unseen; GEARS: 0.53; biolord: 0.50, one of one gene unseen; GEARS: 0.39; biolord: 0.35, zero of two genes unseen; GEARS: 0.28; biolord: 0.20; ... **Extended Data Fig. 2**)"。Extended Data Fig. 2 凡例 b: "The MSE in the prediction of **two-gene perturbations** in the Perturb-seq (two-gene) dataset by Norman et al. evaluated over perturbations for which: 2, 1 or 0 of the independent two-gene perturbations are unseen" |
| 14 | GenePert | **Table 3（主対象）** | Table 3 キャプション: "GenePert provides best results for gene expression prediction in **double gene perturbations**. We report aggregated test-fold RMSE and correlation ... on the **subset of double gene perturbations** from two Perturb-seq datasets"。本文: "In predicting **double gene perturbations**, we want GenePert to effectively leverage information from the observed or learned single gene perturbation data ..."。seen 0/1/2 の層別は無い（5-fold CV のみ） |
| 15 | scGenePT | **Table 5 / Table 17（主対象）**, Table 3 / Table 16 | 定義: "K = 2: **two-gene perturbations**: two genes are perturbed"; "two, seen 0/2 - two-gene perturbation, none of the genes has been seen perturbed"（同様に 1/2, 2/2）。Table 5 ヘッダー: "Pearson Correlation **ΔTop20** Norman Dataset ... single gene | two-gene, seen 0/2 | two-gene, seen 1/2 | two-gene, seen 2/2"。データ表: "Norman two-gene 131 [conditions] 36/16/69 [split] 35445 [cells]"。サブグループ別に報告されるのは Pearson ΔTop20 のみ |
| 16 | SC-MAMBA2 | **§2.3 + Fig. 4a（主対象）** | §2.3: "the Norman dataset, which includes **105 single-gene perturbations and 131 two-gene perturbations**"; "Given the involvement of **two-gene perturbations**, we evaluated the models under four experimental conditions: 'single unseen' ... and '**seen 0**,' '**seen 1**,' and '**seen 2**' representing the number of observed genes in two-gene perturbations"。Fig. 4 凡例 a: "Seen0 (two-genes perturbed and both genes were not in the fine-tune training dataset), Seen1 ..., Seen2 ..."。数値は図のみ（本文に表なし） |
| 17 | SAMS-VAE | **§4.2 norman-ood + Figure 4 左（主対象）**, Fig. 9 (A.6) | §4.2: "to assess how effectively SAMS-VAE and baselines model the effect of **perturbation combinations**. This screen was specifically designed with perturbations that have **non-additive effects in combination**"; "105 unique targeting guides applied both on their own and in **131 combinations**"; "The first, **norman-ood**, assesses the ability of each model to predict gene expression profiles for **held-out cells that have received perturbation combinations that are not included in the training set**"。Figure 4 のパネル見出し: "Out-of-Distribution Combinations / Test combinations not [in training]"。指標は relative test IWELBO と ATE-Pearson。数値は図のみ |

**本研究の Phase 0 スクリーニング記録との整合**: `docs/literature/candidates/C03_screening_others.md` §0 の基準 C4
（「原著論文自身が、実データ上で多重摂動予測を定量評価している」）、および C01/C02/C04–C07 の §0・§4 に記録された
Figure/Table 指定と、今回の一次資料での独立確認は**すべて一致した**。
`docs/audit_registry.tsv` の `multi_gene_quantitative` も 12–17 の全件で `yes`。

**留保（biolord）**: biolord は 2 遺伝子摂動を**評価している**が、Methods "Perturb-seq (two-gene)" は
「To obtain predictions over the two-gene perturbations, we approximate the difference in expression as the
**sum of the difference in prediction of each one-gene perturbation**」と述べており、学習は単独摂動のみ、
2 遺伝子予測は単独予測の外部加算である（Supplementary Note 3 にも「we do not offer a specific module to model
multi-gene perturbations」とある旨が `docs/literature/candidates/C02_biolord.md` に記録されている）。
原稿の追加基準は「explicitly **evaluate** multi-gene perturbations」であり、評価の有無を問うものなので
**主張は支持される**。ただし「多重遺伝子摂動の手法を提案する 6 件」と読まれると不正確になるため、
Supplementary Methods S1.2 の "studies that evaluate multi-gene perturbations" という現行の表現
（"propose" ではない）を維持することを推奨する。

### 4.2 初期 11 件（摂動応答予測手法を提案する論文か）

Crossref から取得した題名と `docs/audit_registry.tsv`（id 01–11）の `multi_gene_quantitative` /
`target_figures_tables` により、**11 件すべてが Supplementary Methods S1.1 の基準
（(i) 多重遺伝子摂動に対するトランスクリプトーム全体の応答予測、(ii) 多重摂動データセット上の定量ベンチマーク、
(iii) 自手法についての比較主張）を満たす**ことを確認した。`multi_gene_quantitative` は 01–03, 05, 08–11 が `yes`、
04（scGPT）, 06（GeneCompass）, 07（AIDO.Cell）が `partial`。

`partial` の内訳（`docs/audit_registry.tsv` の `notes` 列）:
- **06 GeneCompass**: 2 遺伝子摂動を SuppFig S9b/e/f/g で**分けて報告している**。`partial` の理由は
  「embedding generation script (768→64) missing」= 再現性の問題であり、多重摂動評価の有無ではない。
- **07 AIDO.Cell**: Table 4 に Norman の `1 Unseen, 0/2, 1/2, 2/2` が**層別で**ある。`partial` の理由は
  「AIDO.Cell row requires reimplementation」= 再現性の問題。
- **04 scGPT**: notes は「main text paywalled; **combo results not reported separately**」。すなわち
  Supp Table 6 は Norman の単独と 2 遺伝子を**合算**した値である。
  S1.1 の基準 (ii) は「多重摂動**データセット**上の定量ベンチマーク」を要求する文言なので基準は満たすが、
  **2 遺伝子を分けた報告は無い**。→ **ユーザー／統括エージェントの判断が必要な点**（§7）。

**なお、初期 11 件のうち scGPT, scFoundation, GeneCompass, AIDO.Cell, scLong は汎用の single-cell foundation model
の論文で、摂動応答予測は複数ある下流タスクの一つである**（原稿本文はこれらを "studies" と呼んでおり、
「摂動予測専用手法を提案する論文」とは書いていない。現行の表現で矛盾は生じない）。

---

## 5. 主張 2 の検証 — TxPert の preprint と査読版の対照

Supplementary Methods S1.2 の記述:
> One study has since appeared in a peer-reviewed journal: TxPert was published in Nature Biotechnology on
> 2026-05-01 [@txpert_wenkel_2026], with a different title and author order from the preprint we audited
> [@txpert_wenkel_2025].

**→ 3 つの主張（出版日・誌名、題名が異なること、著者順が異なること）すべてが支持される。**

### 5.1 出版日・誌名

| 情報源 | 値 |
|---|---|
| Crossref `issued` / `published-online` / `published` | いずれも **2026-05-01** |
| Crossref `container-title` | **Nature Biotechnology** |
| Crossref `volume` / `issue` / `page` / `article-number` | すべて `null`（**online-first, 巻号頁未付与**） |
| Europe PMC (PMID **42067667**) | `dateOfPublication` = 2026 May, `printPublicationDate` = 2026-05-01, `firstPublicationDate` = 2026-05-01, vol/issue/pages なし |

→ `txpert_wenkel_2026` の `note`「Published online 1 May 2026; no volume/issue/page numbers assigned as of
2026-12-27 (Crossref, PubMed PMID 42067667)」は 2026-12-27 時点で正確。

### 5.2 題名の新旧対照

| | 題名 |
|---|---|
| preprint（arXiv:2505.14919 v1, DataCite + arXiv API） | *TxPert: **Leveraging Biochemical Relationships for Out-of-Distribution Transcriptomic Perturbation Prediction*** |
| 査読版（Nat Biotechnol, Crossref + Europe PMC） | *TxPert: **using multiple knowledge graphs for prediction of transcriptomic perturbation effects*** |

→ **題名は異なる**（共通するのは "TxPert:" のみ）。両者とも bib の値と完全一致。

### 5.3 著者順の新旧対照

両版とも**著者は同じ 15 名**で、**5〜9 番目の順序のみが入れ替わっている**。

| 位置 | preprint（arXiv v1） | 査読版（Nat Biotechnol） | 一致 |
|---|---|---|---|
| 1 | Frederik Wenkel | Frederik Wenkel | ○ |
| 2 | Wilson Tu | Wilson Tu | ○ |
| 3 | Cassandra Masschelein | Cassandra Masschelein | ○ |
| 4 | Hamed Shirzad | Hamed Shirzad | ○ |
| **5** | **Cian Eastwood** | **Liam Hodgson** | **×** |
| **6** | **Shawn T. Whitfield** | **Ihab Bendidi** | **×** |
| **7** | **Ihab Bendidi** | **Cian Eastwood** | **×** |
| **8** | **Craig Russell** | **Shawn T. Whitfield** | **×** |
| **9** | **Liam Hodgson** | **Craig Russell** | **×** |
| 10 | Yassir El Mesbahi | Yassir El Mesbahi | ○ |
| 11 | Jiarui Ding | Jiarui Ding | ○ |
| 12 | Marta M. Fay | Marta M. Fay | ○ |
| 13 | Berton Earnshaw | Berton Earnshaw | ○ |
| 14 | Emmanuel Noutahi | Emmanuel Noutahi | ○ |
| 15 | Alisandra K. Denton | Alisandra K. Denton | ○ |

- preprint 側の出典: `api.datacite.org/dois/10.48550/arXiv.2505.14919` の `creators`（15 名）と
  `export.arxiv.org/api/query?id_list=2505.14919` の `<author><name>`（15 名）。両者は同一順序。
- 査読版側の出典: `api.crossref.org/works/10.1038/s41587-026-03113-4` の `author`（15 名）。
- **bib の両エントリはそれぞれの一次情報と順序まで完全一致**しており、原稿の主張をそのまま裏付ける。
- 著者**集合**は同一（増減なし）。原稿は "author order" とのみ書いており、これも正確。

---

## 6. 訂正が必要な書誌の新旧対照

### 6.1 `scouter_zhu_2025` — year（**要ユーザー判断**）

| | 現行 bib | 一次情報（2026-12-27 取得） |
|---|---|---|
| journal | Nature Computational Science | Nature Computational Science（一致） |
| volume / number / pages | 6 / 1 / 21–28 | 6 / 1 / 21–28（Crossref, Europe PMC とも一致） |
| **year** | **2025** | Crossref: `published-online` = `issued` = **2025-12-05**、`published-print` **なし**<br>Europe PMC / PubMed (PMID 41350457): `dateOfPublication` = **2026 Jan**、`printPublicationDate` = **2026-01-01**、`pubYear` = **2026** |

**問題**: 現行エントリは「online-first の年（2025）」と「誌面号の巻号頁（6(1):21–28 = 2026 年 1 月号）」を
混在させている。Phase 7 の記録（`docs/phase7/references_fixes.md` §表「誌面年とオンライン年が異なるもの」）は
この項目を「**誌面年は未確認**」として保留していたが、**今回 Europe PMC / PubMed で誌面年が 2026 であることを確認した**ため、
保留の根拠は消えた。

**同ファイルに記録されたプロジェクトの既存方針は「誌面年を採る」**（`gears_roohani_2024` → 2024、
`wessels_2023` → 2023、`systema_vinas_2026` → 2026）。これに合わせるなら:

- 案 A（方針に合わせる）: `year = {2026}`。**引用キーも `scouter_zhu_2026` への改名が必要**で、
  `manuscript/manuscript.md`（L102 ほか）、`supplementary_methods.md`、`docs/` 内の引用箇所に波及する。
- 案 B（2025 を維持）: online-first として引くことにし、`volume` / `number` / `pages` を削除して
  年と書誌情報の整合をとる。ただし誌面が出ている文献で巻号頁を落とすのは読者に不便。

**どちらを採るかは研究方針の判断（キー改名＝本文の変更を伴う）なので、ユーザーの承認を求める。**
本監査では bib を変更していない。

### 6.2 グループ D 以外で見つかった同種の問題（参考情報 / 担当外）

今回の照合の過程で、`manuscript/references.bib` の**グループ D 以外**のエントリに同じ構造の問題を 1 件見つけた。
担当範囲外なので訂正は行っていないが、担当グループに引き継ぎたい。

| key | 現行 bib | 一次情報（2026-12-27） |
|---|---|---|
| `genept_chen_2024` | Nature Biomedical Engineering 9(4):483–493, **year = 2024** | Europe PMC: `dateOfPublication` = **2025 Apr**、`printPublicationDate` = **2025-04-01**、`pubYear` = **2025**（Crossref に `published-print` なし、online 2024-12-06） |

`docs/phase7/references_fixes.md` §150 が「`scouter_zhu_2025` / `genept_chen_2024` の誌面年」を未解決として挙げているが、
**両方とも Europe PMC / PubMed で誌面年が確定できた**（Scouter = 2026, GenePT = 2025）。

### 6.3 訂正不要と判断したが記録しておく差異

- **`samsvae_bereket_2023` の `publisher`**: bib は `Curran Associates, Inc.`。一方、Crossref の預託メタデータと
  DOI resolve 先 `www.proceedings.com/075280-0001.html` は publisher を
  "Neural Information Processing Systems Foundation, Inc. (NeurIPS)" と記載している。
  ただし、(a) この DOI の登録者は Crossref member **29733 = Curran Associates, Inc.**（prefix 10.52202）であり、
  (b) **当該論文の公式 NeurIPS BibTeX**
  （`proceedings.neurips.cc/paper_files/paper/2023/file/0001ca33ba34ce0351e4612b744b3936-Bibtex-Conference.bib`、
  同一 DOI `10.52202/075280-0001` を含む）が
  `publisher = {Curran Associates, Inc.}, pages = {1--12}, volume = {36}, year = {2023}` としている。
  bib の値は**出版社提供の BibTeX と一致**するため訂正不要と判断した。
- **`cpa_lotfollahi_2023` の題名**: Crossref は "high‐throughput"（U+2010 HYPHEN）、bib は ASCII hyphen。実質同一。
- **`cpa_lotfollahi_2023` のページ**: Crossref は `page` が無く `article-number = MSB202211517`。
  Europe PMC の `pageInfo = e11517` が bib の `pages = {e11517}` を裏付ける。
- **`pertadapt_bai_2026` の issue**: Crossref/OUP は `Supplement_1`、Europe PMC は `1` に正規化。bib（Supplement_1）が正しい。
- **`gears_roohani_2024` の online 公開日**: `docs/phase7/references_verification.tsv` の note は
  「issued(online) 2023-07-17」と記載しているが、Crossref の `published-online` は **2023-08-17** である。
  bib 本体（year = 2024, 42(6):927-935）には影響しないが、記録の訂正をおすすめする。

---

## 7. ユーザーの判断が必要な事項

1. **`scouter_zhu_2025` の year を 2026 に訂正し、キーを `scouter_zhu_2026` に改名するか**（§6.1 の案 A / 案 B）。
   本文の引用キーに波及するため、独断で変更していない。
2. （担当外・参考）**`genept_chen_2024` の year を 2025 に訂正するか**（§6.2）。
3. 本文 L102 の「6 added later as **studies that explicitly evaluate multi-gene perturbations**」について、
   **初期 11 件も Supplementary Methods S1.1 の基準により多重摂動を評価している**（04 scGPT のみ層別報告なし）。
   現行の文は「追加の 6 件だけが多重摂動を評価している」と読まれうる。
   Supplementary Methods S1.2 の「**defined at different times and with different selection criteria**」という
   説明は本文側には無いので、本文でも「2 回目の探索で追加で見つかった」旨を一言添えるほうが誤読を避けられる。
   事実関係としての誤りではないため、判断を仰ぐ。
4. **04 scGPT の `multi_gene_quantitative = partial`**（Norman の単独と 2 遺伝子を合算した報告しかない）が、
   S1.1 の基準 (ii) を満たすとした扱いで良いか（§4.2）。満たすと読める文言ではあるが、査読者から
   「scGPT は多重摂動を分けて評価していないのでは」と問われうる。

## 8. 未確認事項

- SAMS-VAE の **NeurIPS proceedings 版 PDF 本体**（`proceedings.com` は有料）。内容確認は arXiv:2311.02794 v2 で代用した。
  proceedings 版と arXiv v2 の内容が同一である保証は取れていない（**未確認**）。
- SC-MAMBA2 の Supplementary（"All detailed metrics are provided in the supplementary materials", §4.5）は未入手のまま
  （`docs/literature/candidates/C05_SC-MAMBA2.md` と同じ状態）。多重摂動評価の**有無**は Fig. 4a と §2.3 で確認済みで、
  この未入手は判定に影響しない。
- 原稿 Table 2 の内容判定（CPA = 2 つの単独効果の平均、GenePert = embedding の和、biolord = 片方のガイド方向の
  観測平均のみ）は今回の担当範囲外。ただし次の 2 点を記録しておく:
  - **GenePert**: 原著本文の「gGenePT(p1) + gGenePT(p2) for double gene perturbations」を確認でき、
    Table 2 の「embedding の和」という記述と**整合する**。
  - **biolord**: 原著 Methods は「the **sum of the difference in prediction** of each one-gene perturbation」
    （＝**予測された**単独効果の和）と述べており、Table 2 の「**観測**平均を片方のガイド方向についてのみ使う」とは
    記述の水準が異なる。矛盾を示す証拠は見つからなかったが、Supplementary Table S3 の根拠が原著 Methods のこの一文と
    どう整合するかを明記しておくと、査読者の疑義を避けられる（**本監査では未検証**）。
- `docs/literature/candidates/C03_screening_others.md` は GenePert の 2 データセット目を "Wessels **2020**" と書くが、
  原稿本文と `audit_registry.tsv` は "Wessels**2023**" を用いている。データセット引用（`wessels_2023`）は
  グループ D の担当外だが、docs 内の年表記が食い違っている点を記録しておく。
