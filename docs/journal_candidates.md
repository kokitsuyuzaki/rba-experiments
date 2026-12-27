# Phase 7 §8 — 投稿先の候補の調査

作成: 2026-12-27 / 担当: 投稿先調査サブエージェント / 対象指示: Phase 7 §8「投稿先の候補の調査」

**本書は調査報告であり、投稿先の決定ではない。** 投稿先の確定はユーザーの判断事項である（CLAUDE.md §1「研究方針の決定・承認はユーザー」）。
本書の作成に伴う原稿の変更は一切行っていない（`manuscript/manuscript.md` は読み取りのみ）。

**すべての情報の最終確認日: 2026-12-27**（単一日。APC は年ごとに改定されるため、投稿の直前に再確認が必要）。

---

## 0. 調査対象とした本研究の性格（投稿先選定の前提）

`manuscript/manuscript.md`（2026-12-27 時点）および `docs/phase6_final_report.md` を読んで確認した事実:

| 項目 | 値 | 根拠 |
|---|---|---|
| 題名 | "Beyond Model Complexity: A Retrospective Benchmark Audit of Combinatorial Genetic Perturbation Prediction" | `manuscript/manuscript.md` L1 |
| 本文語数 | 約 9,500 語（`wc -w` で 9,490。見出し・本文中の表を含む） | `wc -w manuscript/manuscript.md` |
| 主図 | 6 枚（Fig. 1–6） | `manuscript/figure_legends.md`、本文中の図参照 |
| 本文中の表 | 2 枚（Discussion の説明仮説表、Table 2 推奨報告項目） | `manuscript.md` L590–598, L626–642 |
| 補足表 | 21 本 | 指示文および `manuscript/tables/` |
| 参考文献 | 65 件 | `manuscript/references.bib` |
| 解析の単位 | **論文のベンチマーク**（手法ではない） | `manuscript.md` L76–78 |
| 設計 | 各原著の評価条件を統一せず保存したまま再実行し、欠けていたベースラインを追加 | `manuscript.md` L68–74, L649–656 |

**投稿先選定にとって決定的な 3 点:**

1. **語数が多い。** 本文約 9,500 語は、Nature 系の Analysis/Article 区分（本文 3,000–5,000 語）に収まらない。
   語数制限のない誌（Genome Biology, Nature Communications, eLife, PLOS Computational Biology）とは相性がよい。
2. **解析の単位が「論文」であり「手法」ではない。** 多くの誌の「benchmark / comparison study」区分は
   *手法どうしの比較* を想定して定義されている（下記 Nature Methods の Analysis 定義が典型）。本研究は
   *各論文のベンチマーク設計そのもの* を単位とするため、区分の説明文と厳密には一致しない。
   メタ研究（meta-research）／再現性研究の区分を持つ誌のほうが形式的な整合はよい。
3. **既存 17 手法の原著を名指しで批判的に検証する。** 査読者が被監査手法の著者と重なる可能性が構造的に高い。
   公開査読（eLife）、推薦査読者の除外申請が明示されている誌（Nature Communications）、
   editorial な事前相談（presubmission enquiry）が可能な誌は、この点で実務的な利点がある。

---

## 1. 調査方法と、出版社サイトの取得可否

### 1.1 使用したツール
- WebSearch（一般 Web 検索）、WebFetch（本文取得）、`curl`（直接取得）
- Europe PMC REST API（`https://www.ebi.ac.uk/europepmc/webservices/rest/search`）— 掲載実績と DOI の照合
- DOAJ API（`https://doaj.org/api/search/journals/...`）— 完全 OA 誌の APC の第二情報源
- Internet Archive Wayback Machine（`http://archive.org/wayback/available`, `http://web.archive.org/web/...`）

外部サービスへの問い合わせには汎用のクライアント名のみを用い、本プロジェクト・利用者を特定する情報は送っていない。

### 1.2 出版社サイトの自動取得が拒否された件（重要な限界）

| ドメイン | 結果 | 代替手段 |
|---|---|---|
| `nature.com`（Springer Nature） | HTTP 503（ボット遮断ページ。WebFetch・curl とも同一） | **Wayback Machine のスナップショット**（出版社自身のページ内容。取得日を併記） |
| `genomebiology.biomedcentral.com`, `biomedcentral.com` | HTTP 503（同上） | 同上 |
| `springernature.com`（APC FAQ） | HTTP 503 | `stories.springernature.com/apcguide`（誌別価格の記載なし）、DOAJ |
| `embopress.org`（Molecular Systems Biology） | HTTP 503、Wayback スナップショットなし | なし（未調査） |
| `cell.com`（Cell Systems, Patterns） | HTTP 403 | 未調査 |
| `plos.org`（料金ページ） | HTTP 403 | Wayback スナップショット（2026-11-21） |
| `academic.oup.com`（OUP） | curl は 403、**WebFetch は 200**（ただしページが長く途中で truncate される） | WebFetch（部分的） |
| `journals.plos.org` | 200（直接取得可） | — |
| `reviewer.elifesciences.org` | 200（直接取得可） | — |
| `elifesciences.org`（本体） | HTTP 406（curl）、WebFetch は一部ページ可 | WebFetch |

**したがって Nature 系・BMC 系の記述は、原則として Wayback Machine 経由の出版社ページに依拠しており、
「本日時点のライブページでの確認」ではない。** 各項目にスナップショット日を明記した。

---

## 2. 候補 5–6 誌の比較表

APC は税別・著者割引前。**金額の最終確認日はすべて 2026-12-27 だが、各出典ページの取得（またはスナップショット）日は列記のとおり異なる。**

| # | 誌名 | 適合しうる論文区分 | 本文語数制限 | 図表（display item）数の制限 | OA 方針 | APC | 出典 URL（取得方法・日付） |
|---|---|---|---|---|---|---|---|
| 1 | **Nature Methods** | **Analysis**（第一候補の区分）／ Brief Communication（技術的批判） | Analysis: **3,000 語**（編集裁量で最大 5,000 語。abstract・Methods・references・figure legends を除く） | Analysis: **最大 6**（図＋表の合計） | ハイブリッド（購読 or gold OA を著者が選択） | **未確認**（§5 参照） | https://www.nature.com/nmeth/content （Wayback 2026-03-14）／ https://www.nature.com/nmeth/aims （Wayback 2024-12-12）／ https://www.nature.com/nmeth/our-publishing-models （Wayback 2026-03-14） |
| 2 | **Genome Biology** | **Research**（ベンチマーク特集の収録論文はすべて Content type: Research） | 投稿規程ページに**本文語数の上限の記載なし**。Abstract は 250 語以内・構造化 | 記載なし | 完全 OA（"All content is open access immediately on publication."） | £3,690 / $5,490 / €4,490（Wayback 2025-05-29）。DOAJ（2026-09-17 更新）は €4,690 / $5,690 / £3,790 → **最新値は未確認** | https://genomebiology.biomedcentral.com/submission-guidelines/preparing-your-manuscript/research （Wayback 2025-10-31）／ .../aims-and-scope （Wayback 2025-05-29）／ .../fees-and-funding （Wayback 2025-05-29）／ https://doaj.org/api/search/journals/ |
| 3 | **Nature Communications** | **Article**（研究論文の区分は 1 種類のみ） | content-types ページに数値の上限なし（"may range in length from short communications through to more in-depth studies."）。figure legend は各 350 語以内 | 数値の記載なし | 完全 OA（投稿必須）。CC BY または CC BY-NC-ND | **£5,490 / $7,350 / €6,150** | https://www.nature.com/ncomms/submit/content-types （Wayback 2025-09-27）／ https://www.nature.com/ncomms/open-access （Wayback 2026-12-20）／ https://www.nature.com/ncomms/submit/how-to-submit （Wayback 2026-11-03） |
| 4 | **eLife** | **Research Article**（Replication Studies は単一論文の再現が前提のため不適合） | "There is no maximum length for Research Articles, but we suggest that authors try not to exceed 5,000 words in the main text, excluding the Materials and methods, References, and Figure legends." | **"There are no limits on the number of display items."** | Publish–Review–Curate。査読後の accept/reject なし（全件 Reviewed Preprint として公開） | **$3,750**（2026-07-01 以降の投稿。査読に回す時点で課金。全額免除申請可） | https://reviewer.elifesciences.org/author-guide/journal-policies （2026-12-27 直接取得） |
| 5 | **PLOS Computational Biology** | **Research Article**（既定）／ **Benchmarking article**（専用区分あり。ただし §3.5 の除外要件に注意） | **"Manuscripts can be any length." "There are no restrictions on word count, number of figures, or amount of supporting information."** Abstract 300 語以内、Author Summary 150–200 語 | 制限なし（上記） | 完全 OA | **Research Article $3,165**（機関パートナーシップ・Research4Life で免除・減免あり） | https://journals.plos.org/ploscompbiol/s/submission-guidelines （2026-12-27 直接取得）／ https://plos.org/publication-fees （Wayback 2026-11-21） |
| 6 | **Briefings in Bioinformatics** | Review / new methods / case studies / opinion（区分ごとの詳細は未確認） | **未確認**（OUP の規程ページが途中で truncate され、区分別制限表に到達できず） | **未確認** | 完全 OA（DOAJ 収録） | **$3,885 USD**（DOAJ、2026-09-17 更新。出版社ページでの直接確認は未達） | https://academic.oup.com/bib/pages/About （2026-12-27 直接取得）／ https://academic.oup.com/bib/pages/General_Instructions （2026-12-27、部分取得）／ DOAJ API |

補足（参考）: **PLOS Biology** は "Meta-Research Article" という専用区分を持つ（§3.5.2）。APC は Community Action Publishing モデルで、機関が非会員の場合 Meta-Research Article $5,500（https://plos.org/publication-fees, Wayback 2026-11-21）。

---

## 3. 各誌の評価 — 適合する理由と適合しない懸念

### 3.1 Nature Methods

**Aims and Scope の該当箇所（引用）**
> "The journal publishes method developments (Articles, Brief Communications), **performance comparisons of related, established methods (Analyses)**, and collections of tools or datasets of broad interest (Resources) as primary research papers."
> — https://www.nature.com/nmeth/aims （Wayback 2024-12-12: `http://web.archive.org/web/20241212061500/https://www.nature.com/nmeth/aims`）

**Analysis 区分の定義（引用）**
> "An Analysis is a report presenting comprehensive performance comparisons of established, related methods or tools, of key importance to a field of research."
> — https://www.nature.com/nmeth/content （Wayback 2026-03-14）

**Brief Communication 区分の定義（引用、該当部分）**
> "A Brief Communication is a concise report describing ... and **technical critiques of widely used methodologies**."
> — 同上

**Registered Report に関する明示（引用）**
> "Comparative analyses that have already been completed prior to journal submission should be submitted as Analyses."
> — 同上（本研究は事前登録済みだが、計算は完了しているため Registered Report ではなく Analysis に該当する）

**掲載実績（ベンチマーク／批判的比較）**
| 文献 | DOI | 区分（確認方法） |
|---|---|---|
| Ahlmann-Eltze, Huber & Anders (2025) "Deep-learning-based gene perturbation effect prediction does not yet outperform simple linear baselines." | 10.1038/s41592-025-02772-6 | **Brief Communication**（記事ページの `citation_article_type` メタタグ、pp. 1657–1661。Wayback 2026-09-16 の `https://www.nature.com/articles/s41592-025-02772-6`） |
| "A systematic benchmark of Nanopore long-read RNA sequencing for transcript-level analysis in human cell lines" (2025) | 10.1038/s41592-025-02623-4 | **Analysis**（`citation_article_type`、Wayback 2026-08-05） |
| "Benchmark pitfalls expose need for expert-guided spatial clustering" (2026) | 10.1038/s41592-026-03193-9 | 区分**未確認**（Wayback スナップショットなし。Europe PMC で誌名・年・DOI のみ確認） |

**適合する理由**
- 本研究の出発点である Ahlmann-Eltze et al. (2025) の掲載誌であり、読者層が完全に一致する。
- Analysis が「既存手法の性能比較」の専用区分として明示的に存在し、ベンチマーク研究を主要研究論文として扱う方針が公表されている。
- 「広く使われている方法論への技術的批判」を Brief Communication の定義に明記しており、批判的研究を受け入れる姿勢が規程レベルで確認できる。
- 主図 6 枚は Analysis の display item 上限 6 にちょうど収まる。

**適合しない懸念**
1. **語数が最大の障害。** 本文約 9,500 語に対し Analysis の上限は 3,000 語（裁量で 5,000 語）。Methods は上限外だが、
   本研究の Results 1–7 は方法論の記述ではなく結果であり、Methods への移送では吸収しきれない。
   **本文を半分以下に圧縮するか、Results の相当部分を Supplementary に移す大規模な再構成が必要。**
2. **区分の定義と解析単位のずれ。** Analysis の定義は "performance comparisons of **established, related methods or tools**" であり、
   本研究の単位は手法ではなく *論文のベンチマーク* である。編集部が「手法比較ではない」と判断して
   Analysis 区分に当てはめない可能性がある（これは推測であり、事前相談で確認すべき事項）。
3. **出発点の論文が Brief Communication（5 ページ）であったこと**は、この誌が同種の主張に与える紙幅の目安を示している。
   同じ主題でより長い論文が通る保証はない。
4. APC 金額が未確認（§5）。ただしハイブリッド誌であり購読ルートを選べば APC は発生しない。

### 3.2 Genome Biology

**Aims and scope の該当箇所（引用）**
> "Genome Biology covers all areas of biology and biomedicine studied from a genomic and post-genomic perspective. Content includes research, new methods and software tools, and reviews. Areas covered include, but are not limited to: sequence analysis; **bioinformatics**; insights into molecular, cellular and organismal biology; functional genomics; ...; **systems and network biology**; ... All content is open access immediately on publication."
> — https://genomebiology.biomedcentral.com/submission-guidelines/aims-and-scope （Wayback 2025-05-29）

**区分（引用）**
> "Genome Biology classifies original research articles into Research, Methodology and Software."
> — https://genomebiology.biomedcentral.com/submission-guidelines/preparing-your-manuscript/research （Wayback 2025-10-31）

**Benchmark Study の掲載実績**
- **"Benchmarking Studies" 特集が存在する**（Guest Editors: Olga Vitek and Mark D. Robinson）。
  > "Large scale studies that benchmark these methods on a wide range of datasets can be extremely useful to the scientific community. Genome Biology has launched the special issue on Benchmarking Studies..."
  > — https://www.biomedcentral.com/collections/benchmarkingstudies （Wayback 2025-11-12）
  収録論文の表示は **"Content type: Research"**（例: "A systematic comparison of chloroplast genome assembly tools", Genome Biology 2020;21:254）。
- Weber et al. (2019) "Essential guidelines for computational method benchmarking", **doi:10.1186/s13059-019-1738-8**
  （Europe PMC で誌名・年・DOI を照合。本原稿が既に `@weber2019guidelines` として引用している）。
- **本研究に最も近い既報:** "A comparison of computational methods for expression forecasting" (2025), **doi:10.1186/s13059-025-03840-y**
  — 発現予測手法の比較であり、対象領域が本研究とほぼ重なる（区分は未確認）。
- その他の近年のベンチマーク/比較論文（Europe PMC、2024–2026、タイトル照合）:
  doi:10.1186/s13059-025-03897-9（deconvolution のベンチマーク手順）、doi:10.1186/s13059-024-03390-9（差分存在量検定の現実的ベンチマーク）、
  doi:10.1186/s13059-026-04281-x（空間トランスクリプトミクスのバッチ補正ベンチマーク）など多数。

**適合する理由**
- **本文語数の上限が投稿規程に見当たらない**ため、約 9,500 語・補足表 21 本をそのまま出せる可能性が最も高い誌の一つ。
- ベンチマーク研究を専用特集として制度的に受け入れており、ゲスト編集者がベンチマーク方法論の専門家（Mark D. Robinson）である。
  本研究が引用している Weber et al. のガイドラインも同誌から出ており、**「ベースラインを含めよ」という規範の発信源**である。
- 本研究と最も近い既報（expression forecasting の手法比較）を掲載しているため、編集部にとって主題の重要性の説明が不要。
- 「open access, open source and open data policy」が strict であり、本研究のコード・中間結果の全面公開と整合する。

**適合しない懸念**
1. **Benchmark 専用の article type がない。** ベンチマーク論文も "Research" として扱われるため、
   「通常のベンチマーク比較ではない」という本研究の性格を区分名で示せない。投稿前に presubmission enquiry
   （"If you wish to make a presubmission enquiry about the suitability of your manuscript, please email the editors"、同規程ページ）を推奨。
2. **近接既報が存在すること自体が両刃。** doi:10.1186/s13059-025-03840-y と重複と見なされないよう、
   「条件を統一しない／論文単位」という設計差を明示する必要がある（原稿 Results 1 と Discussion で既に記述済み）。
3. APC の最新値が確認できていない（出版社ページが取得不可。アーカイブは 2025-05、DOAJ は 2026-09 で値が異なる）。

### 3.3 Nature Communications

**Aims/区分の該当箇所（引用）**
> "Nature Communications publishes original research in one format, Articles, which may range in length from short communications through to more in-depth studies."
> — https://www.nature.com/ncomms/submit/content-types （Wayback 2025-09-27）

**掲載実績**
- "SCMBench: benchmarking domain-specific and foundation models for single-cell multi-omics data integration" (2026), **doi:10.1038/s41467-026-72570-x**
- "A comprehensive benchmark of single-cell Hi-C embedding tools" (2025), **doi:10.1038/s41467-025-64186-4**
- "Systematic benchmarking of ambient RNA decontamination tools..." (2026), **doi:10.1038/s41467-026-77458-4**
（いずれも Europe PMC で誌名・年・DOI を照合）

**適合する理由**
- Articles 区分に数値の語数・図数制限が示されておらず、長い原稿を受け入れる余地が大きい。
- 単一細胞手法・基盤モデルのベンチマーク研究の掲載実績が複数あり、読者層が一致する。
- 計算コードの再現性に関する方針（computational tools reporting guidelines、Code Ocean 連携）があり、本研究の体制と整合する。
- 推薦査読者・除外査読者の指定が投稿時に可能である旨が規程に明記されており（how-to-submit）、
  被監査手法の著者が査読者になる構造的リスクに対処しやすい。

**適合しない懸念**
1. **APC が候補中で最も高い**（$7,350 / £5,490 / €6,150）。完全 OA のため購読ルートによる回避ができない。
2. **メタ研究・再現性研究の区分がない。** 区分は Articles 一種類で、「新規性のある研究」として評価される。
   本研究は原稿自身が "We make no claim of novelty for the design or the name"（`manuscript.md` L658）と述べており、
   **設計の新規性を主張しない姿勢が、この誌の評価軸と衝突する可能性がある**（原稿を曲げるべきではないため、これは実質的な懸念）。
3. 掲載実績は「手法のベンチマーク」であり、「論文のベンチマーク監査」の前例は確認できなかった（未確認: 網羅検索ではない）。
4. 語数・図数について「制限なし」と明記した文は確認できていない（§5）。

### 3.4 eLife

**モデル（引用）**
> "There is no accept/reject decision after peer review: rather, every article we review is published on the eLife website as a Reviewed Preprint. This is a new type of integrated publication that includes the article, an eLife assessment, public reviews, and a response from the authors (if available)."
> "Where the reviewers disagree with the manuscript's claims, this is made explicit within the eLife assessment and public reviews."
> — https://reviewer.elifesciences.org/author-guide/journal-policies （2026-12-27 直接取得）

**Research Article の制限（引用）**
> "There is no maximum length for Research Articles, but we suggest that authors try not to exceed 5,000 words in the main text, excluding the Materials and methods, References, and Figure legends. There are no limits on the number of display items."

**料金（引用）**
> "For authors submitting from July 1, 2026 there is a publication fee of $3,750, charged at the point that a preprint is sent for peer review." / "Authors who cannot afford the fee can request a full waiver."

**掲載実績（メタ研究）**
- "Meta-Research: Understudied genes are lost in a leaky pipeline between genome-wide assays and reporting of results" (2024), **doi:10.7554/eLife.93429**
  （Europe PMC で照合。eLife は "Meta-Research:" をタイトルに冠する慣行がある。この論文が Feature Article か Research Article かは**未確認**）

**適合する理由**
- **本研究の性格に構造的に最も合う。** 17 本の原著の結論を名指しで検証する研究では、
  「査読で落とされる／被監査手法の著者に握りつぶされる」リスクが最大の実務的問題になる。
  eLife は査読後の accept/reject がなく、査読者の反対意見も assessment として公開されるため、
  **反論ごと公開される**という形で決着する。本研究の「監査」という性格と整合する。
- 語数上限なし・display item 上限なし。約 9,500 語・6 図・補足表 21 本をそのまま出せる。
- 料金 $3,750 は Nature 系より大幅に安く、全額免除の申請も可能。
- Replication Studies を正規区分として持つなど、再現性研究に対する姿勢が明示されている。

**適合しない懸念**
1. **Journal Impact Factor がない。** eLife 自身の告知:
   > "has paused indexing eLife Versions of Record in Science Citation Index Expanded (SCIE)" / 2025-05-08 の追記で "eLife's exclusion from the Journal Impact Factor" に言及。
   > — https://elifesciences.org/inside-elife/16afe6ec/update-on-elife-s-indexing-status-at-web-of-science （投稿 2024-10-24、追記 2025-05-08。2026-12-27 取得）
   日本の研究評価実務（科研費・人事）で IF が参照される場面では不利になりうる。**ユーザーの判断事項。**
2. **査読に回すかどうかの選別はある。** 「全件掲載」ではない:
   > "In general, we will not review papers that appear to report incremental results, which are obviously flawed, or for which we are unable to recruit appropriate and unbiased reviewers."
   本研究は原稿自身が設計の新規性を主張しないため、"incremental" と判断される可能性は排除できない。
   また "unable to recruit appropriate and unbiased reviewers" は、17 手法の著者が査読候補から外れる本研究で
   現実に問題になりうる条項である。
3. **Replication Studies 区分は使えない。** 同区分はタイトルを 'Replication Study: <原論文の題名>' とする単一論文対象の形式であり、
   17 論文横断の本研究には適用できない。Research Article として投稿することになり、
   「メタ研究」という性格を区分名で示せない点は Genome Biology と同じ。
4. 生命科学・医学全般が対象（"welcomes submissions in all areas of the life sciences and medicine",
   https://elifesciences.org/about, 2026-12-27 取得）であり、計算手法ベンチマークの読者層の厚みは専門誌に劣る。

### 3.5 PLOS Computational Biology

**Benchmarking article 区分（要旨。引用は出典ページの仕様上 125 文字で切られるため、確認した内容を記す）**
> 同誌は "publishes designated Benchmarking articles that present good and comprehensive benchmarks" と述べ、要件として
> (a) 対象手法が active area of research にあること、(b) 公開ツールを網羅的あるいは厳選して対象とすること、
> (c) **著者自身の新規ツールを同時に提案するベンチマークは対象外**、(d) 各ツールの学習条件を明示すること、
> (e) 入出力データが自由に利用・再利用できることを挙げている。
> — https://journals.plos.org/ploscompbiol/s/submission-guidelines （2026-12-27 直接取得）

**語数・図数（引用）**
> "Manuscripts can be any length." / "There are no restrictions on word count, number of figures, or amount of supporting information."
> Abstract は 300 語以内、Author Summary は 150–200 語（非専門家向け・一人称）。
> Supporting Information は全ファイル形式可、1 ファイル 20 MB 未満。

**掲載実績**
- "A benchmark of semi-supervised scRNA-seq integration methods in real-world scenarios" (2026), **doi:10.1371/journal.pcbi.1014008**
- "Comparison and benchmark of deep learning methods for non-coding RNA classification" (2024), **doi:10.1371/journal.pcbi.1012446**
- "From 16S rDNA-seq count data to microbial interactions: A comprehensive benchmark of co-occurrence network inference..." (2026), **doi:10.1371/journal.pcbi.1014898**
（Europe PMC で照合）

**適合する理由**
- **語数・図数・補足資料量に制限がないことが明文化されている**（候補中、明文での保証があるのはこの誌と eLife のみ）。
- **Benchmarking という専用区分を持つ唯一の候補**。本研究の性格を区分名で示せる可能性がある。
- 「著者自身の新規手法を同時に提案するベンチマークは対象外」という要件は、
  **本研究が新規予測モデルを提案していない**（CLAUDE.md §1 の禁止事項）ことと完全に一致する。
- APC $3,165 は Nature 系の半分以下。機関パートナーシップで免除される場合がある。
- 計算生物学の専門誌であり、読者層が一致する。

**適合しない懸念**
1. **Benchmarking 区分の要件と本研究の設計がずれる可能性。** 同区分は「公開ツールを網羅的あるいは厳選して
   *共通条件で* 比較する」ことを前提に読める記述であり、本研究は **各原著の条件を統一しない**ことを設計上の核としている
   （`manuscript.md` L68–74）。Benchmarking ではなく Research Article として投稿するほうが整合する可能性が高い。
   **これは推測を含む判断であり、編集部への事前照会で確認すべき事項。**
2. インパクトファクター・可視性は Nature Methods / Genome Biology より低い（具体値は未確認）。
   本研究は 17 本の原著の結論に関わるため、到達度が成果の価値に直結する。
3. 「ベンチマーク論文」として読まれると、本研究が繰り返し否定している読み方
   （＝加法モデルが優れているという単純な順位付け）に誤読される危険がある。

#### 3.5.2 参考 — PLOS Biology の Meta-Research Article
PLOS Biology は **Meta-Research Article** という区分を持つ:
> "Meta-Research Articles examine how biological research is designed, carried out, communicated and evaluated"
> / 除外: "Meta-research articles are not meant for meta-analyses of biological data (please submit these as Research Articles)."
> — https://journals.plos.org/plosbiology/s/what-we-publish （2026-12-27 直接取得）

**適合する理由:** 「生物学研究がどのように設計され、実施され、評価されているかを検証する」という定義は、
本研究（ベンチマークの設計と評価の監査）とほぼそのまま一致する。語数制限なし（Research Article と同様
"Manuscripts can be any length." / "There are no restrictions on word count, number of figures, or amount of supporting information."、
https://journals.plos.org/plosbiology/s/submission-guidelines, 2026-12-27 取得）。

**懸念:** (a) PLOS Biology は生物学全般を対象とする高選択性誌であり、計算手法ベンチマークという主題が
「生物学者一般にとっての重要性」の基準を満たすかは未知。(b) 除外規定「生物学データのメタ解析は対象外」との境界が微妙
（本研究はデータのメタ解析ではなくベンチマークの再実行だが、編集部の読み方は未確認）。
(c) APC は Community Action Publishing モデルで、所属機関が非会員の場合 Meta-Research Article **$5,500**
（https://plos.org/publication-fees, Wayback 2026-11-21）。会員機関なら著者負担なし。
**→ 所属機関が PLOS の CAP 会員かどうかで実質コストが 0 か $5,500 かに分かれるため、確認が必要（本調査では未確認）。**

### 3.6 Briefings in Bioinformatics

**About（引用）**
> "is an international, interdisciplinary journal serving researchers and educators across the life sciences" /
> "The journal publishes reviews, new methods, case studies, and opinion articles"
> — https://academic.oup.com/bib/pages/About （2026-12-27 直接取得。同ページに 2025 Clarivate Impact Factor 7.3、5-Year 8.1 の記載）

**掲載実績 — 本研究と同系統の「批判的ベンチマーク監査」が最も集中している誌**
| 文献 | DOI |
|---|---|
| "Toward immune virtual cells: an immune-aware benchmark of perturbation-prediction generalization" (2026) — **摂動予測の汎化性能ベンチマーク** | 10.1093/bib/bbag664 |
| "Do papers tell the whole story? A benchmark and framework for uncovering hidden implementation gaps in bioinformatics" (2026) — **論文記述と実装の乖離の検出** | 10.1093/bib/bbag509 |
| "Benchmark competitiveness and generalization are not equivalent: a critical commentary on HybridSP" (2026) — **特定論文への批判的コメンタリー** | 10.1093/bib/bbag193 |
| "Label quality and benchmark design undermine TCR-pMHC model assessment for novel epitopes" (2026) — **ベンチマーク設計の欠陥の指摘** | 10.1093/bib/bbag698 |
| "Beyond benchmark accuracy: machine-learning turnover-number predictors require system-level validation" (2026) | 10.1093/bib/bbag660 |
（Europe PMC のタイトル・年・DOI 照合）

**適合する理由**
- **「ベンチマークの設計そのものを批判的に検証する」論文を、2026 年だけで複数掲載している。**
  本研究の論旨（ベンチマーク設計の欠陥、ベースラインの欠落、実装と報告の乖離）と一致する既報が最も濃い。
- 特に doi:10.1093/bib/bbag664 は**摂動予測の汎化ベンチマーク**であり、主題が直接重なる。
- doi:10.1093/bib/bbag509 は「論文が全部を語っているか」という本研究の M3/M5（実装に存在しない指標、
  figure 生成コードにしかない正規化）と同型の問題を扱っている。
- 完全 OA、APC $3,885（DOAJ）は Nature 系より安い。

**適合しない懸念**
1. **語数・図数の制限が確認できていない。** OUP の規程ページが途中で切れ、区分別制限表に到達できなかった（§5）。
   投稿を検討する場合、最初に確認すべき項目。
2. **About の記述に「ベンチマーク」「比較」が含まれていない**（"reviews, new methods, case studies, and opinion articles"）。
   掲載実績は豊富だが、**公式の scope 文に根拠がない**ため、区分の当てはめが不明確。
3. レビュー誌としての性格が強く、一次研究としての評価・引用のされ方が Genome Biology / Nature Methods と異なる可能性がある。
4. 近年の掲載数が多く、選択性・編集品質に対する評価が分かれる（具体的根拠は未確認のため、**判断材料として挙げるにとどめる**）。

---

## 4. 検討したが今回詳細を調査しなかった誌

指示で候補として挙げられた誌のうち、以下は詳細調査を行っていない。理由を記す。

| 誌名 | 今回詳細調査しなかった理由 | 取得可否 |
|---|---|---|
| Bioinformatics (OUP) | Original Paper は "Up to 7 pages; this is approx. 5,000 words. excluding figures."（https://academic.oup.com/bioinformatics/pages/author-guidelines, 2026-12-27 取得）。本文約 9,500 語に対し紙幅が足りず、かつ同誌は手法・ソフトウェアの発表が中心で、ベンチマーク監査の区分がない | 取得可（WebFetch） |
| Nucleic Acids Research | Web Server Issue / Database Issue を含む手法・データベース中心の誌で、ベンチマーク監査の掲載実績を確認していない | 未調査 |
| Cell Systems, Patterns (Cell Press) | `cell.com` が HTTP 403 で投稿規程を取得できず、APC・語数制限・掲載実績を一次情報で確認できなかった | **取得不可** |
| Nature Machine Intelligence | 機械学習手法の発表が中心で、生物学ベンチマークの監査という主題の適合性が Nature Methods より低いと判断。詳細未調査 | 未調査（nature.com は Wayback 経由なら可） |
| Molecular Systems Biology (EMBO Press) | `embopress.org` が HTTP 503、Wayback スナップショットもなく、一次情報を一切取得できなかった | **取得不可** |
| GigaScience (OUP) | 再現性・データ公開を重視する方針は本研究と親和的。APC $2,638 USD（DOAJ、2026-09-17 更新）で候補中最安。ただし語数制限・区分・ベンチマーク監査の掲載実績は未調査 | 一部取得可 |

**上記のうち Cell Systems / Patterns / Molecular Systems Biology / GigaScience は、ユーザーが希望すれば追加調査する価値がある。**
特に GigaScience は、本研究の「コード・環境・中間結果をすべて公開する」体制と方針が合致する可能性がある（未確認）。

---

## 5. 未確認事項（推測で補完していない項目）

| # | 未確認の項目 | 理由 |
|---|---|---|
| 1 | **Nature Methods の APC 金額** | nature.com が自動取得を拒否（HTTP 503）。`/nmeth/our-publishing-models` のアーカイブ（2026-03-14）には金額の記載なし。`/nmeth/open-access` は Wayback にスナップショットなし。Springer Nature の APC ガイド（`stories.springernature.com/apcguide`）にも誌別価格の記載なし。第三者ブログに $12,850 等の記載があるが、出版社の一次情報で裏付けられないため採用しない。**ハイブリッド誌のため購読ルートを選べば APC は発生しない**ことのみ確認済み |
| 2 | **Genome Biology の 2026 年 APC** | 出版社ページが取得不可。Wayback の最新スナップショットは 2025-05-29（£3,690/$5,490/€4,490）。DOAJ（2026-09-17 更新）は €4,690/$5,690/£3,790 で値が異なる。どちらが 2026-12 時点の実勢値かは確認できない |
| 3 | **Nature Communications の語数・図数制限の有無** | `/ncomms/submit/how-to-submit` は "length and figure limits" として `/ncomms/submit/content-types` を参照しているが、同ページ（Wayback 2025-09-27）に語数・図数の数値記載はない（抽出テキストに "word" が本文として出現しない）。「制限なし」と明記した文は確認できていない |
| 4 | **Briefings in Bioinformatics の区分別語数・図数制限** | `academic.oup.com/bib/pages/General_Instructions` および `Instructions_To_Authors` を offset を変えて 4 回取得したが、いずれもページが truncate され「Preparing your manuscript」の制限表に到達できなかった |
| 5 | **Briefings in Bioinformatics の APC（出版社一次情報）** | OUP の料金ページは誌・区分を選択する動的ページで、静的取得では "Book review charge 3625 USD" というテンプレート値しか得られない。DOAJ の $3,885（2026-09-17 更新）のみが根拠 |
| 6 | **Genome Biology 2025 の近接既報（doi:10.1186/s13059-025-03840-y）の article type** | BMC の記事ページが取得不可、Wayback スナップショットもなし |
| 7 | **Nature Methods 2026 の "Benchmark pitfalls..."（doi:10.1038/s41592-026-03193-9）の article type** | 同上（Wayback スナップショットなし） |
| 8 | **eLife の doi:10.7554/eLife.93429 が Feature Article か Research Article か** | 記事ページの区分表示を確認していない。eLife の Meta-Research は Feature Article として扱われてきた経緯があるが、断定できない。**Feature Article であれば本文約 2,000 語・display item 2 点が目安であり、本研究には使えない** |
| 9 | **所属機関が PLOS の Institutional Partner / Community Action Publishing 会員かどうか** | 本調査の範囲外。PLOS Biology を検討する場合は実質コストが 0 か $5,500 かに分かれるため、確認が必要 |
| 10 | **各誌の Supplementary Materials の点数上限** | PLOS（全形式可・1 ファイル 20 MB 未満）と eLife（display item 上限なし）以外は、補足表 21 本に対する点数上限の明記を確認できていない。Nature Methods は "Analyses may be accompanied by supplementary information" とのみ記載 |
| 11 | **Cell Systems / Patterns / Molecular Systems Biology の一切の情報** | `cell.com` HTTP 403、`embopress.org` HTTP 503、Wayback スナップショットなし |
| 12 | **各誌の査読所要期間・採択率** | 調査していない |

---

## 6. 統括エージェントとしての推奨順位（提案。決定はユーザーの判断事項）

**以下は提案であり決定ではない。CLAUDE.md §1 により、投稿先の決定はユーザーが行う。**
順位付けの根拠は「原稿を大きく改変せずに出せるか」「本研究の性格（監査・メタ研究）が区分として表現できるか」
「読者層の一致」「被監査手法の著者が査読に入る構造的リスクへの耐性」「コスト」である。

| 順位 | 誌名 | 推す理由（要約） | 最大の懸念 |
|---|---|---|---|
| 1 | **Genome Biology** | 語数上限なし／ベンチマーク特集を制度として持つ／本研究が依拠する Weber et al. のガイドラインの発信源／最も近い既報（expression forecasting 比較）を掲載済み／読者層が一致 | ベンチマーク専用区分がなく "Research" になる。近接既報との差別化の説明が必要。APC 最新値不明 |
| 2 | **Nature Methods（Analysis）** | 出発点論文の掲載誌／Analysis が性能比較の専用区分／到達度が最大 | **本文を 3,000–5,000 語に圧縮する大規模再構成が必須。** Analysis の定義（手法比較）と本研究の単位（論文のベンチマーク）がずれる |
| 3 | **PLOS Computational Biology** | 語数・図数・補足資料の無制限が明文／Benchmarking 専用区分／「著者自身の新手法を出さない」要件と完全一致／APC $3,165 | Benchmarking 区分は共通条件での比較を前提に読めるため区分の当てはめに要確認。可視性は上位 2 誌に劣る |
| 4 | **eLife** | 語数・図数の制限なし／査読後の accept/reject がなく、**反論ごと公開される**という決着が監査という性格に合う／$3,750・全額免除可 | **Journal Impact Factor がない**（研究評価上の不利）。査読に回すかの選別はあり、"unable to recruit unbiased reviewers" が本研究で現実の障害になりうる |
| 5 | **Briefings in Bioinformatics** | 批判的ベンチマーク監査の既報が 2026 年だけで複数／摂動予測ベンチマークの既報あり（bbag664）／実装と報告の乖離を扱う既報あり（bbag509） | 語数・図数制限が未確認。公式 scope 文にベンチマークの記載がない |
| 6 | **Nature Communications** | 語数の実質的制限なし／単一細胞ベンチマークの実績／査読者除外の指定が可能 | **APC $7,350 と最も高額**／メタ研究の区分がなく「新規性」で評価されるため、原稿が新規性を主張しない方針と衝突しうる |
| 参考 | **PLOS Biology（Meta-Research Article）** | 区分の定義が本研究の性格とほぼ一致／語数制限なし | 生物学全般の高選択性誌で主題の適合性が未知／所属機関が CAP 会員でなければ $5,500 |

### 6.1 ユーザーの判断が必要な事項
1. **語数を優先するか、到達度を優先するか。** Nature Methods を狙うなら本文を半分以下に圧縮する再構成が前提になる。
   これは「どの結果を本文に残すか」という研究内容に関わる判断であり、サブエージェントが決めてよい事柄ではない。
2. **Impact Factor の有無を評価上どう扱うか**（eLife の採否に直結）。
3. **APC の予算上限**（$3,165〜$7,350 の幅がある。所属機関の OA 契約・PLOS CAP 会員資格の有無で実質額が大きく変わる）。
4. **presubmission enquiry を行うか。** Genome Biology は規程上これを明示的に認めている。
   「通常のベンチマークではなく、各原著の条件を保存したベンチマーク監査である」という本研究の性格は、
   区分の当てはめが誌ごとに不明確なため、事前照会の価値が高い。

---

## 7. 次の作業の提案

1. ユーザーが上位 2–3 誌を選定する。
2. 選定後、**その誌の最新の投稿規程をライブページで再確認する**（本調査は Nature 系・BMC 系について
   Wayback Machine のスナップショットに依拠しており、本日時点のライブ確認ではない）。APC は特に要再確認。
3. 必要であれば、未調査の Cell Systems / Patterns / Molecular Systems Biology / GigaScience を追加調査する
   （ただし Cell Press と EMBO Press は自動取得が拒否されており、別経路が必要）。
4. **投稿先が確定するまで、特定の雑誌に合わせた原稿の改変は行わない**（本指示の明示的な制約）。
5. §5 の未確認項目のうち #4（BiB の語数制限）、#8（eLife の Meta-Research の区分）、#9（PLOS CAP 会員資格）は、
   投稿先の絞り込みに直接影響するため、優先的に解消する価値がある。

---

## 8. 参照した URL の一覧（取得方法・日付つき）

すべて 2026-12-27 に取得（Wayback のものはスナップショット日を括弧内に記載）。

**Nature Methods**
- https://www.nature.com/nmeth/content （Wayback 2026-03-14 / `http://web.archive.org/web/20260314122309/...`）
- https://www.nature.com/nmeth/aims （Wayback 2024-12-12 / `.../20241212061500/...`）
- https://www.nature.com/nmeth/our-publishing-models （Wayback 2026-03-14 / `.../20260314122250/...`）
- https://www.nature.com/nmeth/journal-information （Wayback 2026-03-14）
- https://www.nature.com/articles/s41592-025-02772-6 （Wayback 2026-09-16 / 区分メタタグの確認）
- https://www.nature.com/articles/s41592-025-02623-4 （Wayback 2026-08-05 / 区分メタタグの確認）

**Genome Biology / BMC**
- https://genomebiology.biomedcentral.com/submission-guidelines/preparing-your-manuscript/research （Wayback 2025-10-31）
- https://genomebiology.biomedcentral.com/submission-guidelines/aims-and-scope （Wayback 2025-05-29）
- https://genomebiology.biomedcentral.com/submission-guidelines/fees-and-funding （Wayback 2025-05-29）
- https://www.biomedcentral.com/collections/benchmarkingstudies （Wayback 2025-11-12）

**Nature Communications**
- https://www.nature.com/ncomms/submit/content-types （Wayback 2025-09-27）
- https://www.nature.com/ncomms/submit/how-to-submit （Wayback 2026-11-03）
- https://www.nature.com/ncomms/open-access （Wayback 2026-12-20）

**eLife**
- https://reviewer.elifesciences.org/author-guide/journal-policies （直接取得）
- https://elifesciences.org/about （WebFetch）
- https://elifesciences.org/inside-elife/16afe6ec/update-on-elife-s-indexing-status-at-web-of-science （WebFetch）

**PLOS**
- https://journals.plos.org/ploscompbiol/s/submission-guidelines （直接取得）
- https://journals.plos.org/plosbiology/s/submission-guidelines （WebFetch）
- https://journals.plos.org/plosbiology/s/what-we-publish （WebFetch）
- https://plos.org/publication-fees （Wayback 2026-11-21）

**OUP**
- https://academic.oup.com/bib/pages/About （WebFetch）
- https://academic.oup.com/bib/pages/General_Instructions （WebFetch、部分取得）
- https://academic.oup.com/bioinformatics/pages/author-guidelines （WebFetch）

**第二情報源**
- DOAJ API: `https://doaj.org/api/search/journals/bibjson.title:"<誌名>"`（各誌レコードの `last_updated` は 2026-09-17）
- Europe PMC REST API: `https://www.ebi.ac.uk/europepmc/webservices/rest/search`（掲載実績・DOI の照合）
- Internet Archive Wayback Machine: `http://archive.org/wayback/available`, `http://web.archive.org/cdx/search/cdx`
