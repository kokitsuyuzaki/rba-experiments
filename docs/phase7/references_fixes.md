# Phase 7 §3 — 書誌情報の修正

Date: 2026-12-27 / 担当: 文献サブエージェント / 対象: `manuscript/references.bib` ほか
機械可読の照合表: `docs/phase7/references_verification.tsv`（1 文献 1 行、68 行）
前回（Phase 6）の記録: `docs/phase6/references_verification.tsv`, `docs/phase6/references_notes.md`

本ノートは、ChatGPT のレビュー指摘（Systema / scELMo の出版年、Holm 1979 の除外）への対応と、
`manuscript/references.bib` 全件の再照合の作業記録である。**推測で補完した書誌情報は 1 件も含まない。**
確認できなかった事項は §5 に「未確認」として列挙した。

---

## 1. 照合方法

| 手段 | 用途 |
|---|---|
| Crossref REST API `api.crossref.org/works/<DOI>` | 出版社 DOI を持つ 59 件の全件照合（題名・全著者・誌名・巻号頁・`issued`/`published-online`/`published-print`） |
| Crossref 検索 `works?query.bibliographic=` | Phase 6 時点で preprint だった 17 件について「査読版が出ていないか」の逆引き |
| Crossref `journals/<ISSN>/works` | Holm 1979 の DOI 不在の確認（ISSN 0303-6898 の 1979 年コンテンツ 0 件） |
| DataCite REST API `api.datacite.org/dois/<DOI>` | arXiv DOI（`10.48550/arXiv.*`）5 件＋`eprint` のみの 3 件 |
| arXiv API `export.arxiv.org/api/query?id_list=` | arXiv 8 件の投稿日・著者・`journal_ref`・comment |
| **bioRxiv/openRxiv API `api.biorxiv.org/details/biorxiv/<DOI>`**（Phase 7 で新規使用） | `.bib` の bioRxiv 10 件＋`souza2026simple` の bioRxiv 重複版の計 11 件の版数と `published` フィールド（査読出版版の有無の一次情報） |
| **PubMed E-utilities**（同上） | scELMo・TxPert 査読版の epub/print 日付 |
| **zbMATH Open API `api.zbmath.org/v1/document/`**（同上） | Holm 1979 |
| **OpenAlex API `api.openalex.org`**（同上） | Holm 1979 の二重確認 |
| 出版社ページ | `jmlr.org/papers/v22/20-303.html`（Pineau et al. の巻号頁） |

- リクエストには **ユーザーの氏名・メールアドレス等の個人情報を一切含めていない**（User-Agent は
  `RBA-reference-checker/1.0 (automated bibliography verification)`）。認証を要する取得元は使用していない。

## 2. 件数

| 区分 | Phase 6 | Phase 7 |
|---|---|---|
| `.bib` 収録件数 | 65 | **68**（うち DOI を持つ 64、持たない 4） |
| うち本文（`manuscript.md` / `supplementary_methods.md` / `figure_legends.md`）で引用 | 30 | **31** |
| うち未引用 | 35 | **37** |
| 検証結果 `confirmed` | 65 | **66** |
| `confirmed_no_doi`（実在は確認、DOI が存在しない） | 0 | **2**（`holm_1979`, `pineau2021reproducibility`） |
| 未確認で `.bib` に入れなかったもの | 3 | **2**（Holm は今回収録したので除外） |

- **波括弧の釣り合い**: `{` 732 個 / `}` 732 個（コメント行を除く本体）。各エントリ単位でも釣り合いを確認した。
- **キーの重複**: 0 件。
- **未定義キー**: 0 件（本文で引用されている 31 キーはすべて `.bib` に存在）。

## 3. 修正した件数と内容（旧値 → 新値）

### 3.1 `manuscript/references.bib`（9 箇所）

| # | 対象 | 旧 | 新 | 根拠 |
|---|---|---|---|---|
| 1 | ファイル冒頭コメント | 「Crossref / DataCite / arXiv API / 出版社ページで 2026-12-27 に照合」「未確認は `docs/phase6/references_verification.tsv`」 | 照合手段に bioRxiv/openRxiv API・PubMed・zbMATH Open・OpenAlex を追記。参照先を `docs/phase7/references_verification.tsv` に変更（Phase 6 の記録も併記） | — |
| 2 | **`holm_1979`（新規追加）** | （Phase 6 では DOI が無いことを理由に **収録せず**） | `Holm, Sture. "A simple sequentially rejective multiple test procedure". Scandinavian Journal of Statistics 6:65--70 (1979)`、DOI なし、`url = {https://zbmath.org/3624650}` | zbMATH Open（Zbl 0402.62058, doc 3624650、"Scand. J. Stat., Theory Appl. 6, 65-70 (1979)"）＋ OpenAlex（W2121044470、volume 6, pp.65-70, 1979, 著者 Sture Holm）の 2 系統 |
| 3 | **`systema_vinas_2026`（新規追加）** | （Phase 6 では `.bib` に無し。`docs/literature_audit.md` §7 に「Systema (Nat Biotechnol 2025)」とのみ記載） | `Viñas Torné, Wiatrak, Piran, Fan, Jiang, Teichmann, Nitzan, Brbić. Nature Biotechnology 44(6):1050--1059 (2026)`、doi 10.1038/s41587-025-02777-8 | Crossref: `published-online` 2025-08-25、**`published-print` 2026-06**、volume 44 / issue 6 / page 1050-1059、著者 8 名 |
| 4 | **`txpert_wenkel_2026`（新規追加）** | （Phase 6 は arXiv 版のみ。`docs/phase6/references_notes.md` §6 に「arXiv のみ（査読版は確認できず）」と記載） | `Wenkel et al. "TxPert: using multiple knowledge graphs for prediction of transcriptomic perturbation effects". Nature Biotechnology (2026)`、doi 10.1038/s41587-026-03113-4 | Crossref（Springer Nature の預託、`published-online` 2026-05-01、著者 15 名）＋ PubMed PMID 42067667（Nat Biotechnol, epub 2026 May 1、著者 15 名一致） |
| 5 | `txpert_wenkel_2025` の `note` | `{Preprint, arXiv:2505.14919}` | 「arXiv:2505.14919 v1（2025-05-20）。**本研究が監査したのはこの版**。査読版は題名・著者順が異なる `txpert_wenkel_2026`」 | `docs/literature/11_TxPert.md` §1（監査対象は arXiv v1）＋ 上記 #4 |
| 6 | `perturbench_wu_2024` → **`perturbench_wu_2025`**（キー改名＋査読版に差し替え） | `@article`, `journal = {arXiv}`, `year = 2024`, `doi = 10.48550/arXiv.2408.10609`, `note = {Preprint, arXiv:2408.10609}` | `@inproceedings`, `booktitle = {Advances in Neural Information Processing Systems 38 (NeurIPS 2025)}`, `pages = {106937--106977}`, `year = 2025`, `doi = 10.52202/085713-3225`、arXiv ID は `note` に保持 | Crossref: `event.theme` = "39th Conference on Neural Information Processing Systems (NeurIPS 2025)"、`published-print` 2025、page 106937-106977、著者 10 名一致。**本文で未引用のため改名の影響なし**（`docs/phase6/references_notes.md` §6 の旧キー表記は歴史的記録として残置） |
| 7 | `pineau2021reproducibility` | `@misc`, `year = 2020`, 誌名・巻号頁なし, `note = {... paper 20-303 として掲載。JMLR は DOI を持たない。ページ番号は未確認}` | `@article`, `journal = {Journal of Machine Learning Research}`, `volume = 22`, `number = 164`, `pages = {1--20}`, `year = 2021`, `url = {https://www.jmlr.org/papers/v22/20-303.html}` | jmlr.org/papers/v22/20-303.html の掲載情報 "22(164):1−20, 2021"（2026-12-27 取得）。**Phase 6 で「ページ番号は未確認」としていた点が解消** |
| 8 | `shoeibi2026prereg` の `note` | 「事前登録した外部評価。共通条件型で…（要旨で確認）」 | 同文＋「arXiv comment に SAC '27 採択の記載があるが、**会議録は未出版**（Crossref に該当レコード無し）。採択の事実も arXiv の著者記載以外では未確認」 | arXiv API（2026-07-21 投稿 / 2026-12-04 更新、comment 欄）＋ Crossref 検索（SAC '27 の該当レコードなし） |
| 9 | `souza2026simple` の `note` | `{本文未読}` | 同文＋「同題・同著者の bioRxiv 版（10.64898/2026.02.11.705358、2026-02-13 投稿、v2 2026-11-10）が別に存在。**査読版は未出版**」 | arXiv API（2602.16696、journal_ref 空）＋ Crossref 検索＋ bioRxiv API（published = NA） |

### 3.2 `manuscript/supplementary_methods.md`（1 箇所）

| 対象 | 旧 | 新 |
|---|---|---|
| S4.3 Multiplicity | `... multiplicity; Holm-corrected values are given alongside where relevant.` | `... multiplicity; Holm-corrected values [@holm_1979] are given alongside where relevant.` |

本文で Holm 補正に言及しているのはこの 1 箇所のみ（`manuscript.md` と `figure_legends.md` には出現しない）。

### 3.3 `docs/literature_audit.md` §7（1 箇所）

| 旧 | 新 |
|---|---|
| 「関連する批判的ベンチマーク研究…: Ahlmann-Eltze et al. 2025; Csendes et al. 2025 BMC Genomics; PertEval-scFM; **Systema (Nat Biotechnol 2025)**; "Deep learning perturbation models can outperform baselines on calibrated metrics" (Nat Biotechnol 2026); Diversity by Design (arXiv 2506.22641)。書誌の一部は未確認（04, 05 §19）。」（箇条書き 1 行） | 6 件の書誌を表にし、各行に DOI と確認した出典（Crossref / arXiv API）を付した。とくに **Systema は「Nat Biotechnol 44(6):1050–1059, 2026, doi 10.1038/s41587-025-02777-8（オンライン公開 2025-08-25、誌面 2026 年 6 月号）」** と確定。旧記載がオンライン年である旨を明記 |

ついでに同じ行の他の 4 件も照合した（いずれも旧記載と矛盾しない）:
- "Deep learning perturbation models can outperform baselines on calibrated metrics" → Nat Biotechnol, doi **10.1038/s41587-026-03307-w**、オンライン公開 2026-10-01。巻号頁は未付与。§7 の「(Nat Biotechnol 2026)」は正しい。
- PertEval-scFM → bioRxiv doi **10.1101/2024.10.02.616248**（2024-10-03）。査読版は未確認。
- Diversity by Design → **arXiv:2506.22641**（2025-06-27、Mejia, Miller, Leblanc, Wang）。査読版は未確認。
- Csendes et al. / Ahlmann-Eltze et al. は `.bib` と一致。

### 3.4 `docs/literature/candidates/C03_screening_others.md`（1 箇所、scELMo）

| 旧 | 新 |
|---|---|
| 「"Embeddings from language models are good learners for single-cell data analysis", **Patterns 2025**（bioRxiv 10.1101/2023.12.07.569910 v1–v4）」 | 「… **Patterns 7(2):101431, 2026**（オンライン先行 2026-01-30、誌面 2026-02-13。Crossref `published-print` 2026-02 / PubMed PMID 41726097 で確認。旧記載「Patterns 2025」は誤り）。プレプリント: bioRxiv 10.1101/2023.12.07.569910 v1–v4（最新 v4 は 2025-08-23、題名 "scELMo: Embeddings from Language Models are Good Learners for Single-cell Data Analysis"）」 |

**`manuscript/references.bib` の `scelmo_liu_2026` は修正不要**（もともと 2026 で正しい）。
`docs/progress.md` §指摘事項は「`docs/literature_audit.md` §7 の書誌 2 件（Systema・scELMo）」と書いているが、
**scELMo の年の誤記があるのは §7 ではなく `docs/literature/candidates/C03_screening_others.md`** である（§7 に scELMo の年の記載は無い）。

## 4. プレプリント / 正式出版の差し替え一覧

Phase 7 では Phase 6 時点で preprint 扱いだった 17 件（最終 `.bib` では preprint 15 件＋査読版に差し替えた 2 件）について、bioRxiv/openRxiv API の `published` フィールド、
arXiv API の `journal_ref`、および Crossref の題名検索の 3 手段で査読版の有無を調べた。

### 4.1 差し替えた / 追加した（3 件）

| key | preprint | 正式出版版 | 扱い |
|---|---|---|---|
| `txpert_wenkel_2025` → `txpert_wenkel_2026` | arXiv:2505.14919 v1（2025-05-20） | Nat Biotechnol, doi 10.1038/s41587-026-03113-4（online 2026-05-01） | **両方記載**（本文は依然 preprint を引用。§6-1 参照） |
| `perturbench_wu_2024` → `perturbench_wu_2025` | arXiv:2408.10609（2024-08-20、最終改訂 2025-10-24） | NeurIPS 2025 会議録, doi 10.52202/085713-3225, pp.106937–106977 | **差し替え**（arXiv ID は note に保持） |
| `pineau2021reproducibility` | arXiv:2003.12206（2020-03-27） | JMLR 22(164):1–20 (2021)（DOI なし） | **差し替え**（arXiv ID は note に保持） |

### 4.2 調べたが査読版が無いことを確認（11 件、preprint のまま維持）

| key | 確認手段と結果 |
|---|---|
| `aidocell_ho_2024` | bioRxiv API: v1 のみ、`published` = NA |
| `sclambda_wang_2024` | bioRxiv API: v1 のみ、`published` = NA |
| `genepert_chen_2024` | bioRxiv API: v1 のみ、`published` = NA |
| `scgenept_istrate_2024` | bioRxiv API: v1 のみ、`published` = NA |
| `scmamba2_zhao_2024` | bioRxiv API: v2（2024-10-26）、`published` = NA |
| `cole_2026` | bioRxiv API: v2（2026-10-22）、`published` = NA |
| `wang2026reliable` | bioRxiv API: v1、`published` = NA |
| `souza2026simple` | arXiv `journal_ref` 空、bioRxiv 版も `published` = NA |
| `shoeibi2026prereg` | arXiv `journal_ref` 空。comment に SAC '27 採択の記載があるが会議録は未出版 |
| `pyg_fey_2019` | arXiv:1903.02428 v3、`journal_ref` 空 |
| `genept_chen_2023_preprint` | bioRxiv API: v2、`published` = NA（**意図的に収録した preprint**。査読版は別キー `genept_chen_2024`） |

`cpa_lotfollahi_2021_preprint`・`ahlmanneltze_2024_preprint`・`samsvae_bereket_2023_preprint` は
Phase 6 §4 の方針どおり「査読版と別に指す必要がある preprint」として意図的に併記しており、対応する査読版も
`.bib` にある（`cpa_lotfollahi_2023` / `ahlmanneltze_2025` / `samsvae_bereket_2023`）。差し替え不要。

### 4.3 「プレプリント年 vs 正式出版年」の再点検（全件）

`.bib` の `year` と Crossref の `published-print` / `published-online` / `issued` を機械的に突き合わせ、
**不一致は 0 件**（`sklearn_pedregosa_2011` と `pineau2021reproducibility` の 2 件は arXiv DOI の年と
公表版の年が異なるが、いずれも公表版の年を採用し note に明記済み）。

誌面年とオンライン年が異なり、注意を要するもの:

| key | オンライン公開 | 誌面 | `.bib` の year | 方針 |
|---|---|---|---|---|
| `gears_roohani_2024` | 2023-07-17 | 2024-06 | 2024 | 誌面年（Phase 6 から継続） |
| `wessels_2023` | 2022-12-19 | 2023-01 | 2023 | 誌面年（同上） |
| `systema_vinas_2026`（新規） | 2025-08-25 | 2026-06 | 2026 | 誌面年（同上の方針を適用） |
| `scouter_zhu_2025` | 2025-12-05 | Crossref に print 日付なし（巻号は 6(1):21–28） | 2025 | オンライン年（Phase 6 から継続）。**誌面年は未確認** |
| `genept_chen_2024` | 2024-12-06 | Crossref に print 日付なし（巻号は 9(4):483–493） | 2024 | 同上。**誌面年は未確認** |
| `txpert_wenkel_2026`（新規） | 2026-05-01 | 巻号頁とも未付与 | 2026 | オンライン年 |
| `scelmo_liu_2026` | 2026-01-30（PubMed epub） | 2026-02-13 | 2026 | **いずれも 2026。修正不要** |

## 5. 確認できなかった事項（未確認）

| 事項 | 理由 |
|---|---|
| **Holm (1979) の号数** | 二次情報では広く「6(2)」とされるが、zbMATH Open も OpenAlex も `issue` を保持していない。JSTOR の巻号情報には匿名でアクセスできない（下記）。`.bib` には `number` を記載していない |
| **Holm (1979) の JSTOR stable URL** | 二次情報では `jstor.org/stable/4615733` とされるが確認できない。JSTOR は匿名クライアントに「Client Challenge」ページを返し（HTTP 200 だが本文は挑戦ページ）、Wayback Machine のスナップショット（20261116175747）も同じ挑戦ページだった。また二次情報が示す DOI `10.2307/4615733` は **doi.org で HTTP 404、Crossref でも 404** であり、実在しない。したがって `.bib` には JSTOR URL も 10.2307 DOI も入れていない |
| `txpert_wenkel_2026` の出版社ページ | nature.com が HTTP 503 を返したため未取得。Crossref（出版社自身の預託）と PubMed の 2 系統で題名・誌名・公開日・著者 15 名を確認した |
| `scouter_zhu_2025` / `genept_chen_2024` の誌面年 | Crossref に `published-print` が無い（Phase 6 から未解決） |
| `pytorch_paszke_2019` の頁番号 | NeurIPS 2019 会議録に Crossref DOI が無く、頁番号を確認できない（Phase 6 から未解決。記載していない） |
| `shoeibi2026prereg` の SAC '27 採択 | arXiv の comment 欄（著者の自己申告）以外に出典が無い |
| PertEval-scFM / Diversity by Design の査読版 | Crossref・arXiv に査読版のレコードが無い（§3.3） |
| Gaudelet et al. (2024) / Märtens et al. (2024) | Phase 6 §7 と同じ。題名・掲載先が docs に記録されておらず同定不能。**`.bib` に入れていない** |

## 6. ユーザー・統括の判断が必要な事項

1. **TxPert の引用版（最重要）。** `manuscript/manuscript.md` のコホート一覧は `@txpert_wenkel_2025`（arXiv v1）を
   引用している。**本研究が実際に監査したのは arXiv v1 であり**（`docs/literature/11_TxPert.md` §1）、これは正しい。
   一方で、査読版が Nature Biotechnol に **2026-05-01 にオンライン公開されており**、Phase 0 の文献監査
   （2026-12-10）の時点で既に存在していた（当時の調査では「Web検索で会議・雑誌版はヒットせず＝未確認」と
   記録されている）。査読版は**題名が変わり、著者順も異なる**ため、原著の主張の文言が preprint と同一かは
   **未確認**である。対応の選択肢:
   (a) コホート一覧で両方を引用し、「監査対象は arXiv 版」と本文で明示する、
   (b) arXiv 版のみを引用し、Methods / Supplementary で査読版の存在と未照合であることを述べる、
   (c) 査読版の本文を取得して主張の文言を照合し直す（Phase 2/3 の再実行ではなく、主張の照合のみ）。
   **(c) を行わずに査読版へ引用を差し替えることは、監査対象でない版の主張を検証したことになるため避けるべき**
   と考える。`.bib` には両方を収録済みで、どちらにも対応できる。
2. **Holm (1979) の号数・JSTOR URL を記載するか。** 現状は `volume = 6`, `pages = 65--70` のみで、号数と JSTOR URL は
   未確認のため省いている。多くの雑誌はこれで受理されるが、投稿先が号数を要求する場合は JSTOR へのアクセス
   （機関契約）が必要。
3. **ソフトウェア (D) と統計 (E) の引用の扱い。** `.bib` の 68 件中 **37 件が本文で未引用**である。とくに
   本文は ridge（8 箇所）・bootstrap（6 箇所）・TOST（1 箇所）・NumPy / SciPy（各 1 箇所）に言及しているのに
   引用キーを付けていない。`manuscript/supplementary_methods.md` と `manuscript/figure_legends.md` は
   **今回追加した Holm 以外に引用キーを 1 つも含まない**。(i) Methods に引用を付けるか、(ii) 未引用エントリを
   削るかは組版・投稿方針の判断であり、本作業では変更していない。
4. `perturbench_wu_2024` → `perturbench_wu_2025` のキー改名の可否（本文未引用のため実害はないが、
   `docs/phase6/references_notes.md` §6 の旧キー表記はそのままにしてある）。

## 7. 次の作業の提案

- 上記 §6-1 の方針決定（TxPert の引用版）。決まれば `manuscript/manuscript.md` の該当 1 行の修正で済む。
- §6-3 の方針決定後、(D)(E) セクションの引用付与または未引用エントリの削除。
- 投稿先が決まったら、著者数の多いエントリ（GeneCompass 141 名、SciPy 112 名）の `et al.` 短縮方針を決める
  （Phase 6 §11-3 から未解決）。
