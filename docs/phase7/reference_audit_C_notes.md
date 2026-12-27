# 投稿前 引用文献監査 — グループ C（データセット論文 6 件）

- 監査日: 2026-12-27
- 対象 bib: `/tmp/claude-1000/s/183012991968/scratchpad/phase7e/refaudit/C_datasets.bib`
- 結果表: `docs/phase7/reference_audit_C.tsv`
- 原稿: `manuscript/manuscript.md`（引用箇所 L37, L39-L40, L117-L120, L124-L125）
- 一次情報のみ使用（Crossref REST API / Europe PMC REST / NCBI E-utilities (PMC 全文, GEO) / NCBI GEO FTP）。
  記憶による補完は行っていない。取得できなかった経路は §6 に記録した。

---

## 1. 書誌の照合（Crossref）

6 件すべて、Crossref の本文レコードと **タイトル・雑誌名・年・巻・号・頁・著者リスト（氏名と順序）が完全一致**した。
bib に誤りは見つからなかった（`biblio_status = confirmed` ×6、`corrected` 0 件、`unverified` 0 件）。

| key | 照合 URL | 一致確認した項目 |
|---|---|---|
| dixit_2016 | `https://api.crossref.org/works/10.1016/j.cell.2016.11.038` | Cell 167(7) 1853-1866.e17, 2016, 著者 16 名 |
| adamson_2016 | `https://api.crossref.org/works/10.1016/j.cell.2016.11.048` | Cell 167(7) 1867-1882.e21, 2016, 著者 17 名 |
| datlinger_2017 | `https://api.crossref.org/works/10.1038/nmeth.4177` | Nat Methods 14(3) 297-301, issued 2017-01-18, 著者 10 名 |
| norman_2019 | `https://api.crossref.org/works/10.1126/science.aax4438` | Science 365(6455) 786-793, issued 2019-08-23, 著者 8 名 |
| replogle_2020 | `https://api.crossref.org/works/10.1038/s41587-020-0470-y` | Nat Biotechnol 38(8) 954-961, issued 2020-03-30, 著者 17 名 |
| wessels_2023 | `https://api.crossref.org/works/10.1038/s41592-022-01705-x` | Nat Methods 20(1) 86-94, issued 2022-12-22, 著者 11 名 |

Europe PMC（`https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=DOI:<doi>&resultType=core`）でも
6 件すべての PMID / PMCID / 誌名 / 巻 / 年を再確認した。

### wessels_2023 の年（2022 vs 2023）
Crossref の `issued` は **2022-12-22**（advance online publication）だが、誌面は **Nature Methods 20(1), 86-94**（2023 年 1 月号）で、
Europe PMC の `yearOfPublication` も **2023**。bib の `year = 2023` は誌面年として正しく、**修正不要**。

---

## 2. 主張 1（L37）— プールド single-cell CRISPR スクリーンの原著性

原稿 L37:
> Pooled single-cell CRISPR screens [@dixit_2016; @adamson_2016; @datlinger_2017] made it possible to read a transcriptome-wide response for each of **thousands of genetic perturbations** in one experiment.

### 2.1 原著性（プールド single-cell CRISPR スクリーンか）— **3 件とも支持**

| key | 一次情報（PMC 全文 / Abstract） | 判定 |
|---|---|---|
| dixit_2016 | 「we develop Perturb-seq, combining single cell RNA-seq and CRISPR based perturbations to perform many such assays **in a pool**」（Abstract, PMC5181115） | 原著 |
| adamson_2016 | 「combines droplet-based single-cell RNA-seq with a strategy for barcoding CRISPR-mediated perturbations, allowing many perturbations to be profiled **in pooled format**」（Abstract, PMC5315571） | 原著 |
| datlinger_2017 | 「we combine **pooled CRISPR screening with single-cell RNA sequencing** into a broadly applicable workflow」「CRISPR droplet sequencing (CROP-seq)」（Abstract, PMC5334791） | 原著 |

### 2.2 「thousands of genetic perturbations」— **支持されない（部分的支持）**

各原著が実際に扱った摂動数を全文から確認した。

| key | 摂動数の一次記述 | 出典 |
|---|---|---|
| dixit_2016 | 「We performed six Peturb-seq experiments, analyzing 200,000 cells ... In bone-marrow derived dendritic cells (BMDCs), we targeted **24 transcription factors (TFs)** (Table S1) ... In K562 cells, we targeted **14 TFs and 10 cell cycle regulators**, in separate pooled experiments (Table S1)」 | PMC5181115 本文 |
| adamson_2016 | 「Subjecting **~100 hits** to Perturb-seq enabled high-precision functional clustering of genes」（genome-scale CRISPRi スクリーン 2 件は**バルク読み出し**で single-cell ではない） | PMC5315571 Abstract |
| datlinger_2017 | 「We designed a gRNA library for **six high-level regulators of TCR signaling and 23 transcription factors**, targeting each gene with three distinct gRNAs」＋「20 nontargeting gRNAs as negative controls and 9 gRNAs for essential genes」 | PMC5334791 本文 |

→ 3 件とも摂動数は **数十〜約 100** の規模であり、「thousands of genetic perturbations」を支持する記述は
いずれの文献にも存在しない。なお datlinger_2017 の Abstract にある "thousands" は
「transcriptome responses in **thousands of individual cells**」であり、**細胞数**に掛かる語である。
「thousands の摂動」が実現したのは genome-scale Perturb-seq（本 bib には含まれない）以降であり、
現在の文は読者に 3 文献の達成として誤読されうる。

**これは引用の誤り（別文献を引いている）ではなく、数量表現が引用元を超えている問題である。**

#### 推奨する修正文（L37）
> Pooled single-cell CRISPR screens [@dixit_2016; @adamson_2016; @datlinger_2017] made it possible to read a transcriptome-wide response for each of **tens to hundreds** of genetic perturbations in one experiment.

あるいは数量に触れない形:
> Pooled single-cell CRISPR screens [@dixit_2016; @adamson_2016; @datlinger_2017] made it possible to read a transcriptome-wide response for **many genetic perturbations assayed in a single pooled experiment**.

（"thousands" を残す場合は、genome-scale Perturb-seq の文献を追加引用する必要がある。
 その文献は本グループの監査対象外であり、追加するなら別途書誌確認が必要。）

---

## 3. 主張 2（L39-L40, L117-L120）— Norman2019 の 4 点確認

### 3.1 CRISPRa か — **支持**
原著本文（PMC6746554, NCBI E-utilities efetch で取得）:
> 「**K562 cells stably expressing the SunTag CRISPRa system** (11) were transduced with the **CRISPRa GI library**」
> 「We picked 132 gene pairs from the GI map ... and targeted each with **CRISPRa sgRNA pairs**」
> Figure 1 legend: 「A **CRISPRa** fitness-level genetic interaction (GI) map」

Abstract にも「a growth-based, **gain-of-function** GI map」とあり、活性化（過剰発現）であることは一貫している。
GEO の Series overall design も「comparing the transcriptional effects of **overexpressing genes** alone or in combination」。

> **留意（GEO 側の不整合、原稿の問題ではない）**: GSE133344 の各 GSM の `growth_protocol` には
> 「K562 cells expressing **dCas9-KRAB**」と記載されており（GSM3906020 / GSM3906027 / GSM3906035 で同文）、
> これは CRISPRi 用コンストラクトの記述である。原著本文の SunTag CRISPRa および Series overall design の
> 「overexpressing genes」と矛盾する。**GEO 登録メタデータ側の記載誤り（流用）と考えられるが、断定はできず「未確認」とする。**
> 原稿の「CRISPRa」の記述は原著本文に直接根拠があるため、修正は不要。

### 3.2 K562 か — **支持**
- 原著本文: 「112 "hit" genes whose activation enhances or retards growth of **K562 cells**」
- GEO GSM3906020 / GSM3906027 / GSM3906035: `source_name = K562 cells`、
  `characteristics = cell type: K562 chronic myelogenous leukemia cell line`

### 3.3 GEO accession が GSE133344 か — **支持**
- 原著 Data and materials availability: 「All data are available in the manuscript or the supplementary materials or **GEO (GSE133344)**」
- GEO 側からの逆照合（`eutils esummary db=gds id=200133344`）:
  `ACCESSION: GSE133344` / `TITLE: Exploring genetic interaction manifolds constructed from rich phenotypes` /
  `PUBMEDIDS: ['31395745']`（= Norman 2019 Science の PMID）/ `TAXON: Homo sapiens` / `N_SAMPLES: 16`
- 確認 URL: `https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=gds&id=200133344&retmode=json`、
  `https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE133344&targ=self&form=text&view=brief`

（注: GEO の通常の HTML ページ `acc.cgi?acc=GSE133344` は reCAPTCHA に遷移して取得できなかった。
  `&targ=self&form=text&view=brief` のテキスト出力および E-utilities・FTP は取得できたため、確認は成立している。）

### 3.4 書誌 — **支持**（§1 の通り Crossref と完全一致）

---

## 4. Norman2019 の摂動数: 原著の記述 vs 本研究の 105/131

### 4.1 原著が本文で報告している数

| 原著の記述 | 値 | 出典（PMC6746554 本文） |
|---|---|---|
| fitness GI map 用に選んだ "hit" 遺伝子 | **112** | 「we therefore selected **112 "hit" genes** whose activation enhances or retards growth of K562 cells (Fig. 1A, Table S1)」 |
| GI map から選んだ遺伝子ペア | **132** | 「We picked **132 gene pairs** from the GI map, chosen both within and between blocks of genes with similar interaction profiles」 |
| 単独摂動 | 個数の明記なし（「all」とのみ） | 「We also profiled **all single gene perturbations** to enable direct comparison of individual and combined perturbations」 |
| 転写読み出しを得た摂動の総数 | **287**（細胞 ~110,000、条件あたり中央値 273 細胞） | 「In total, we obtained transcriptional readouts for **287 perturbations** measured across ~110,000 single cells」 |

**原著本文に「105 single-gene」「131 two-gene」という数値は存在しない。**

### 4.2 本監査による一次データからの再集計

GEO FTP から著者寄託ファイルを直接取得して集計した（**GEARS 版の前処理データではなく、原著の寄託データそのもの**）。

- 取得元: `https://ftp.ncbi.nlm.nih.gov/geo/series/GSE133nnn/GSE133344/suppl/GSE133344_filtered_cell_identities.csv.gz`
  および `..._raw_cell_identities.csv.gz`
- 集計方法: `guide_identity` 列（形式 `A_B__A_B`、末尾 `_1`/`_2` は同一標的に対する別 sgRNA ペアとして併合）を
  遺伝子セット単位に畳み込み、`NegCtrl*` を対照として扱った。

| 集計対象 | 細胞数 | 単独摂動（遺伝子数） | 二重摂動（非順序ペア数） | 対照のみの identity |
|---|---|---|---|---|
| `filtered_cell_identities.csv.gz` | 111,445 | **105** | **131** | 4 |
| `raw_cell_identities.csv.gz` | 114,870 | **105** | **131**（＋`no_reads_found` プレースホルダ 1 件） | 4 |

派生量も原稿と一致:
- ペアに登場する遺伝子数 = **73**（原稿 L120 の「73 genes that appear in a pair」と一致）
- 単独摂動 105 遺伝子から作れるペア 5,460 に対する被覆 = **2.399%**（原稿 Fig. 6a の 2.40% と一致）
- 73 遺伝子に限った場合 2,628 ペアに対する被覆 = **4.985%**（原稿の 5.0% と一致）
- 単独摂動が存在しない「ペア専用遺伝子」は **0 件**（ZBTB10 は `_1`/`_2` 接尾辞付きの identity として単独も存在する）

→ **原稿の 105 / 131 は、GEARS 版前処理の産物ではなく、原著が GEO に寄託した一次データそのものから再現される値である。**
  この点は本監査で新たに確認された（従来は「GEARS 版から数えた値」とのみ記録されていた）。

### 4.3 食い違いの内訳と解釈

| 項目 | 原著本文 | 寄託データ（本監査） | 解釈 |
|---|---|---|---|
| 二重摂動 | 132 ペアを「選んだ」 | 131 ペアが存在 | 選択した 132 のうち 131 が Perturb-seq データに残っている。**1 ペアが欠落している理由は原著本文からは特定できず「未確認」**（QC での除外が考えられるが根拠なし） |
| 摂動の総数 | 287 | 遺伝子セット単位では 105+131 = **236** | 数え方の違い。`raw_cell_identities.csv.gz` の非対照 `guide_identity` の異なり数は **287**（全 291 − 対照のみ 4）で原著の 287 と一致する。すなわち原著の 287 は**コンストラクト（guide identity）単位**の数であり、遺伝子セット単位の数ではない。実際、単独摂動は `GENE_NegCtrl0` と `NegCtrl0_GENE` の**両ガイド位置**で登録されており（47 の遺伝子セットが 2 通りの順序ラベルを持つ）、位置を区別すると数が膨らむ。**この対応関係（287 = 291 − 4）は本監査による算術的な一致の指摘であり、原著がそう定義していると明記しているわけではない。** |
| 単独摂動 | 個数の明記なし | 105 | 原著は「all single gene perturbations」とのみ述べ、数を書いていない。105 との矛盾はない |

→ **原稿の数値を誤りと判定する根拠はない。** 修正は必須ではない。
   ただし査読者が原著本文の「132 gene pairs」「287 perturbations」と原稿の「105 / 131」を突き合わせたときに
   疑義を持ちうるため、脚注での明示を推奨する。

#### 推奨する修正文（L39-L40、脚注または括弧の追加）
> ... and the Norman2019 CRISPRa screen in K562 cells [@norman_2019] — 105 single-gene and 131 two-gene perturbations — has become the reference dataset ...

に対し、次のいずれかを追加:

- 脚注案: 「Counts are our own tabulation of the perturbation identities deposited by the authors in GEO (GSE133344, `filtered_cell_identities.csv`), collapsed to distinct perturbed gene sets. The paper itself reports 112 hit genes, 132 selected gene pairs, and transcriptional readouts for 287 perturbations; the last figure counts guide-identity constructs, in which a single-gene perturbation is registered separately for each guide position.」
- 本文に織り込む案: 「— 105 single-gene and 131 two-gene perturbations, as deposited in GEO GSE133344 (the paper reports 132 selected gene pairs and 287 perturbation identities) —」

同じ脚注は L117-L120 の「all 17 studies use Norman2019 (K562 CRISPRa, GEO GSE133344)」および
Fig. 6a の 2.40% / 5.0% にも係るため、初出（L39-L40）に 1 箇所置けば足りる。

---

## 5. 主張 3・4

### 5.1 replogle_2020 が「どの Replogle 論文か」の判定 — **原稿の記述と一致**

原稿 L124: 「Replogle2020, **K562 CRISPRi** [@replogle_2020]」

bib の DOI `10.1038/s41587-020-0470-y` が指す論文の同定:

| 確認項目 | 値 | 出典 |
|---|---|---|
| 誌名・年 | Nature Biotechnology 38(8):954-961, 2020 | Crossref |
| PMID / PMCID | **32231336** / PMC7416462 | Europe PMC |
| 内容 | direct-capture Perturb-seq（sgRNA の直接捕捉による組合せ single-cell CRISPR スクリーン**手法**論文） | Abstract |
| データ | **GEO GSE146194** | 本文 Data availability「Raw and processed sequencing data are available at Gene Expression Omnibus under accession code GSE146194」 |

→ ご指摘の候補のうち **「Nat Biotechnol 2020 の CRISPRi scRNA-seq 手法論文」の方**であり、
  **Replogle et al. 2022 Cell（genome-scale Perturb-seq アトラス）ではない**。bib は正しい論文を指している。

K562 CRISPRi であることの根拠（PMC7416462 本文）:
- 「we next performed 5 parallel **CRISPRi**-based screens in **K562 cells**」
- 組合せ実験: 「we cloned a **CRISPRi library of 92 programmed sgRNA pairs targeting 41 genes and 81 gene pairs**」
  （コレステロール生合成と DNA 修復の epistasis を解析）

本研究が追加解析で実際に使ったデータとの突合:
- `/data/rba/raw/replogle2020_geo/`、`docs/phase4e_learning_curve.md` §9・L822・L125 によれば **GSM4367984（exp6）** を使用。
- GEO で確認（`acc.cgi?acc=GSM4367984&targ=self&form=text&view=brief`）:
  `Sample_title = exp6: Cholesterol/DNA repair` / `cell line: K562` / `Sample_series_id = **GSE146194**`
- すなわち本研究が使ったサンプルは、上記 CRISPRi 組合せ実験そのものである。**「K562 CRISPRi」の記述は支持される。修正不要。**

> 留意: 同論文には **K562 の CRISPRa 実験も含まれる**（「87 for CRISPRi; 49 for CRISPRa」の sgRNA ペア活性比較）。
> 原稿の "K562 CRISPRi" は本研究が用いた exp6 を指しており、論文全体が CRISPRi のみという主張ではない。
> 現在の文脈（追加解析として 1 実験を指す）では誤解を招かないと判断した。

### 5.2 wessels_2023 — THP-1 / Cas13d / 年 — **すべて支持**

原稿 L124-L125: 「Wessels2023, **THP-1 Cas13d** [@wessels_2023]」

| 確認項目 | 一次情報（PMC10030154 本文 / Abstract） | 判定 |
|---|---|---|
| THP-1 細胞 | 「We generated a human MLL-AF9 NRAS G12D AML cell line (**THP1 cells**), with a stably integrated doxycycline-inducible Cas13d cassette, as a model system」 | 支持。**原著の表記は "THP1"、原稿は "THP-1"**。THP-1 は ATCC 標準表記（ATCC TIB-202）で同一細胞株を指すため、修正不要 |
| Cas13d（RNA 標的） | 「Cas13 RNA Perturb-seq (CaRPool-seq), which leverages the **RNA-targeting CRISPR–Cas13d** system」「the VI-D family member **RfxCas13d** are programmable RNA-guided and **RNA-targeting** nucleases that enable targeted RNA knockdown」 | 支持 |
| 年 | 誌面 Nature Methods **20(1), 86-94 (2023)**、Europe PMC `yearOfPublication = 2023`（Crossref issued は 2022-12-22 = AOP） | 支持。bib の 2023 は正しい |
| データ | GEO **GSE213957**（本文 Data availability） | 参考情報 |

組合せ摂動の規模（参考）: 「we performed a multiplexed screen of **158 combinatorial gene pairs**」。

---

## 6. 取得できなかった経路と代替手段（「未確認」の扱い）

| 経路 | 結果 | 代替 |
|---|---|---|
| `https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE133344`（通常 HTML） | **reCAPTCHA に遷移、取得不可** | `&targ=self&form=text&view=brief` のテキスト出力、E-utilities `esummary db=gds`、FTP。**いずれも取得でき、確認は成立** |
| Europe PMC `fullTextXML`（PMC6746554 / PMC7416462 / PMC10030154） | **HTTP 500 / エラーページ** | NCBI E-utilities `efetch db=pmc&id=<numeric>&rettype=xml`。3 件とも全文取得に成功（それぞれ 107,866 / 112,648 / 146,349 bytes） |
| 出版社原文（Science / Nature 各誌サイト） | **アクセスせず**（PMC で著者原稿全文が取得できたため不要と判断） | PMC 全文（NIHPA Author Manuscript）を引用根拠とした |

### 本監査で「未確認」として残した事項
1. **GSE133344 の GSM メタデータに記載された「dCas9-KRAB」**が、原著本文の SunTag CRISPRa と矛盾する理由（§3.1）。
   GEO 登録側の記載誤りと推測されるが、根拠がないため断定しない。**原稿の記述には影響しない。**
2. **原著が選んだ 132 ペアのうち 1 ペアが寄託データに存在しない理由**（§4.3）。
   原著本文・Data availability からは特定できなかった。
3. 原著の「287 perturbations」の**定義**。寄託データの非対照 guide identity 異なり数 287 と一致するが、
   原著自身がその定義を明記しているわけではない（§4.3）。本監査の算術的指摘にとどめる。

---

## 7. まとめ

| key | biblio | claim | 原稿修正の要否 |
|---|---|---|---|
| dixit_2016 | confirmed | partially_supported | **要検討**（L37 の "thousands of genetic perturbations"） |
| adamson_2016 | confirmed | partially_supported | **要検討**（同上） |
| datlinger_2017 | confirmed | partially_supported | **要検討**（同上） |
| norman_2019 | confirmed | supported | 不要（脚注の追加を推奨、§4.3） |
| replogle_2020 | confirmed | supported | 不要 |
| wessels_2023 | confirmed | supported | 不要 |

- 書誌の誤りは **0 件**。DOI はすべて正しい論文を指し、著者・巻号頁・年に訂正を要する箇所はない。
- 実質的な指摘は **1 件のみ**: L37 の「thousands of genetic perturbations」が引用 3 文献（数十〜約 100 の摂動）を超えている。
- Norman2019 の 105/131 は **GEO 一次データから再現できる正しい値**であることを確認した。
  原著本文の表記（132 ペア・287 摂動）との差は数え方と QC の違いで説明でき、原稿の訂正は必要ない。

## 8. ユーザーの判断が必要な事項

1. L37 の "thousands" を修正するか（§2.2 の 2 案）。修正しない場合は genome-scale Perturb-seq 文献の追加引用が必要。
2. Norman2019 の 105/131 に §4.3 の脚注を加えるか。

## 9. 次の作業の提案

- 上記 2 点の判断を受けて `manuscript/manuscript.md` を修正し、`manuscript/references.bib` の該当エントリは変更不要であることを確認する。
- 本監査は commit していない（CLAUDE.md §5.5 に従い、統括エージェントが取りまとめる）。
