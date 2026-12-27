# Phase 7e — 著者情報・レイアウト・引用文献の最終修正

- 作業日: 2026-12-27
- 直前のコミット: `99e3b0b`（Phase 7d, EBS 移行）
- 対象: `manuscript/manuscript.md` ほか原稿一式と生成スクリプト
- **PDF を手で修正していない。** すべて正本（Markdown）と生成スクリプトを直して再生成している。
- 研究結果・タイトル・主要結論は変更していない。新規学習・解析・GPU 計算・AWS 操作も行っていない。

---

## 0. 要約

| 指示 | 状態 |
|:---|:---|
| 1. 著者・所属・連絡先 | 完了。ORCID・Funding・謝辞・利益相反・著者貢献もユーザー提供の情報で記載 |
| 2. Caveat を Discussion の Limitations に統合 | 完了（ただし「Caveat」という見出しは元から存在しなかった。§2 参照） |
| 3. Figure の本文内配置と Caption 書き直し | 完了。6 図すべてが Caption ごと 1 ページに収まる |
| 4. Table のレイアウト | 完了。Table 4 の全 15 項目が読める。原因と修正は §4 |
| 5. 引用文献の全件監査（45 件） | 完了。書誌 42 confirmed / 3 corrected、主張 41 supported / 4 partially_supported。訂正はすべて適用済み |
| 6. PDF の全ページ目視 | 完了。32 ページすべてを画像化して確認 |
| 7. GitHub への報告 | 本ファイルと `docs/progress.md` |

ページ数: **修正前 31 ページ → 修正後 32 ページ**（いずれも末尾に空白ページ 1 枚）。
`pytest -q tests/` は **141 passed**（テスト 2 件を修正。理由は §8）。

---

## 1. 著者・所属・連絡先

`manuscript/manuscript.md` の先頭にあった 3 つのプレースホルダー
（`[AUTHORS — to be completed]` / `[AFFILIATIONS — to be completed]` /
`Correspondence: [EMAIL — to be completed]`）を、ユーザー指定の内容に置き換えた。

```
Koki Tsuyuzaki^1,2^ (ORCID: 0000-0003-3797-2148)

^1^ Data Science Core, Chiba University, 1-8-1 Inohana, Chuo, Chiba, Chiba 260-8670, Japan.

^2^ Omics AI Research Team, Advanced General Intelligence in Science Program (AGIS),
    TRIP Headquarters, RIKEN, 2-1 Hirosawa, Wako, Saitama 351-0198, Japan.

**Corresponding author:** Koki Tsuyuzaki (koki.tsuyuzaki@gmail.com)
```

所属番号は上付きで、PDF 1 ページ目・docx ともに表示を確認した。

### 1.1 宣言セクション（新設）

原稿には Funding・謝辞・利益相反・著者貢献・倫理のいずれのセクションも**存在しなかった**。
捏造しないため、いったん「ユーザー確認が必要」として報告し、ユーザーから内容の提供を受けて
`## Declarations` を Methods の後・References の前に新設した。

| 項目 | 記載内容 | 出所 |
|:---|:---|:---|
| ORCID | 0000-0003-3797-2148 | ユーザー提供 |
| Funding | JSPS KAKENHI 23K11312, 24K02011, 24K21269 / JST A-STEP JPMJTR25UJ | ユーザー提供 |
| Acknowledgements | Data Science Core、とくに Tomoyuki Nezu 氏（AWS 計算環境の提供） | ユーザー提供 |
| Competing interests | 「The author declares no competing interests.」 | ユーザー指示により定型文 |
| Author contributions | 単著である旨の定型文 | ユーザー指示により定型文 |
| Ethics approval | 「Not applicable.」（公開データの再解析であり新規実験なし） | 定型文。本研究の実態と一致 |

**残っているプレースホルダーは 0 件**（`to be completed` / `AUTHORS` / `AFFILIATIONS` の
PDF 内出現回数はいずれも 0）。

---

## 2. Caveat の Discussion / Limitations への統合

### 2.1 まず事実として

**「Caveat」という見出しや独立した Caveat 節は、原稿に存在しなかった。**
全文で `caveat` の出現は 1 回のみで、それは通常の文中語である
（Results 4 の "with the caveat that two of those have partly non-public training code"）。
指示が想定していたのは、本文に散在する留保・免責的な記述と、Discussion の
`What this does not show` 節だと判断し、以下を行った。

### 2.2 行ったこと

**(a) Discussion の冒頭に、研究全体の主な発見と解釈を述べる 2 段落を新設した。**
以前は Discussion がいきなり小見出し `Why do current models not beat an additive baseline?` で
始まり、その直後に Table 3 が置かれていた。新しい冒頭は、
(i) 総合判定は覆るのに個別の公表主張はほとんど覆らない、その差は coverage である、
(ii) 非加法成分は小さくないのに 14 変種のいずれもそれをゼロと仮定するベースラインに勝てない、
の 2 点を述べる。

**(b) 7 つの説明を文章で導入してから Table 3 を置いた。**
7 つそれぞれについて 1〜2 文で判定と根拠を述べ、段落の末尾で
「Table 3 states each explanation, our verdict on it, and the principal evidence.」と
明示参照したうえで表を配置した。**Table 3・4・5 の数字・行・判定・番号は一切変更していない。**

**(c) `### What this does not show` を廃し、`### Limitations` に統合した。**
Limitations は Discussion の末尾（`Retrospective benchmark auditing as a study design` の後）に置き、
次の 8 項目を立てた。元の 5 つの箇条書きはすべてこの中に入っており、**1 項目も削っていない**。

| Limitations の項目 | 統合した元の記述 |
|:---|:---|
| One experiment, and no independent replication | 旧 5 番目の箇条書き＋ Results 1 の「17 は独立検証の数ではない」 |
| No biological replicates, so every reliability figure is optimistic | Results 6 末尾・Methods・Table 4 項目 15 で繰り返されていた留保 |
| Five of seventeen studies could not be audited | 旧 4 番目の箇条書き＋コホート 2 層の選定基準 |
| The additive baselines do not apply everywhere | Results 3 の適用可能性と「3/17 でしか主張の全範囲を覆えない」 |
| What the audit does not show | 旧 1〜3 番目の箇条書き |
| Estimation and sensitivity | 遺伝子クラスターブートストラップが感度解析であること、事前登録基準を後から変えていないこと、Results 5 の事後探索が post hoc であること |
| Costs of this study design | 旧 `study design` 節末尾の「環境が論文ごとに必要」「曖昧さを継承する」 |
| Generalisability | 新規（一般化可能性の範囲を明示） |

**(d) Results 側の分母・条件・指標定義・不確実性は残した。** Limitations に移したのは
「繰り返し現れる同じ留保」と「解釈」だけで、数値の直近にある条件は動かしていない。
たとえば「median ‖ε‖₂/‖δ_A+δ_B‖₂ = 0.430 over all genes」「n = 3 studies」「denominator 16」
といった記述は Results に残っている。

---

## 3. Figure の本文内配置と Caption

### 3.1 配置

末尾の `# Figures` 節を廃止し、6 図を本文中に置いた。配置は `manuscript.md` の
`<!-- FIGURE N -->` というマーカーで指定し、生成スクリプトがそこに図と Caption を差し込む。
**各図は、それを論じた Results 節の直後に置いた**（図が説明より前に出ないようにするため）。

| 図 | 配置した位置 | 本文での初出参照 | PDF のページ |
|:---|:---|:---|:---|
| Figure 1 | Results 1 の直後 | Results 1（Fig. 1b, 1a, 1c） | p4 |
| Figure 2 | Results 3 の直後 | Results 2（Fig. 2a, 2b） | p8 |
| Figure 3 | Results 4 の直後 | Results 4（Fig. 3d） | p14 |
| Figure 4 | Results 5 の直後 | Results 5（Fig. 4a） | p18 |
| Figure 5 | Results 6 の直後 | Results 6（Fig. 5a） | p20 |
| Figure 6 | Results 7 の直後 | Results 1（Fig. 6a、前方参照）／本論は Results 7 | p22 |

目安として示された対応（Fig.2=Results 2〜3、Fig.6=Results 7）と実際の参照位置を突き合わせた結果、
**Figure 6 だけは初出が Results 1 の前方参照**（Norman2019 の被覆率 2.40% を引く箇所）だった。
ここに図を置くと説明の前に出てしまうため、本論のある Results 7 の直後に置いた。
Figure 2 は Results 2 と 3 の両方で使われるため、両方を読み終えた Results 3 の直後に置いた。

各図は重複なく一度ずつ現れる（PDF テキスト抽出で `Figure N:` の出現回数はいずれも 1）。
main と supplementary の図番号・参照は変更していない。

### 3.2 Caption

**Figure 3〜6 の Caption が現 PDF で見切れていた**という指摘は再現した。原因は §4 と同じで、
Typst の `figure` ブロックが既定で改ページできず、はみ出した分が切り捨てられていたことである
（修正前 PDF の 29 ページ目で Figure 4 の Caption が文の途中で切れていた）。

Caption そのものも書き直した。新しい Caption は各 panel について
**何を示すか／軸・色・記号・単位／n と分母／不確実性と統計**だけを述べる。
**移した文章は 1 文も捨てていない**: 長い解釈・背景・付随的な数値・重複する留保は
`manuscript/supplementary_methods.md` に新設した **S14「Extended notes on the main figures」**
（6 小節、図ごと）に全文を移し、Caption の冒頭からそこを参照している。
重要な定義（ε の定義、skill score の基準点、分母、「相関の正値は学習の証拠ではない」等）は
Caption 側に残した。

文字を縮小して解決してはいない。Caption は本文 10 pt に対し 0.9 em（9 pt）で、
これは図の凡例としては通常の大きさである。図の線・文字・凡例・panel label は
600 dpi の元画像をそのまま使っており、縮小していない（図そのものは一切変更していない）。
修正後は **6 図すべてが Caption ごと 1 ページに収まっている**。

---

## 4. Table のレイアウト

### 4.1 何が起きていたか

**Table 4 は見切れていたのではなく、重ね刷りになっていた。** 修正前 PDF の 20 ページ目では、
項目 9〜15 の 7 行が同じ位置に重なって印字され、判読不能になっていた。

原因は生成系にある。pandoc は表も図も Typst の `#figure(...)` で包むが、
**Typst の `figure` のブロックは既定で `breakable: false`** である。
残りの紙面より高い figure は、次ページへ送られるのでも切り詰められるのでもなく、
そのページの中に押し込まれて溢れる。Table 4 も、Figure 3〜6 の長い Caption も、これで壊れていた。

### 4.2 直したこと

1. **生成スクリプトに Typst プリアンブルを追加**（`manuscript/.build/preamble.typ` を生成して
   `--include-in-header` で渡す）。`#show figure: set block(breakable: true)` により、
   表も図の Caption もページをまたげるようになった。Typst は `table.header` を
   自動的に次ページの先頭で繰り返すので、**ヘッダー行はページごとに再掲される**。
2. **Table 4 を 2 つに分割**して、`Table 4 | …(items 1–8 of 15)` と
   `Table 4 (continued) | …(items 9–15 of 15)` と表示するようにした。
   **全 15 項目を保持している**（PDF テキストから 15 項目すべての文言を確認）。
3. **列幅を指定した。** pandoc は pipe table の区切り行のダッシュの長さから相対列幅を決めるので、
   表ごとに適切な比率を与えた。Table 4 は 5.8% / 39.8% / 54.4%。
   これにより「#」列が本文列と同じ幅を取る無駄がなくなり、Table 4 は 3 ページから 2 ページになった。
4. **セル内を ragged-right にした**（`#show table: set par(justify: false)`）。
   狭い列での両端揃えは「Weakly   sup-ported」のような大きな空隙を作るため。
5. **インラインコードが折り返せるようにした。** `rank_genes_groups_cov_all[:20]` のような
   識別子は 1 つの分割不能な塊で、列幅を超えると隣のセルに重なって印字されていた
   （Table 4 項目 9 で実際に起きていた）。プリアンブルで `_` `[` `.` `/` の後に
   ゼロ幅スペースを入れる show rule を置き、折り返せるようにした。**字形は変えていない。**

### 4.3 結果

| 表 | Caption のページ | 状態 |
|:---|:---|:---|
| Table 1（3 events） | p6 | 1 ページに収まる |
| Table 2（additive baseline の分類） | p11 | p11–p12、ヘッダー再掲 |
| Table 3（7 つの説明） | p23 | p23–p24、ヘッダー再掲。文章の導入の後に配置 |
| Table 4（推奨報告 1–8） | p24 | p24–p25、ヘッダー再掲 |
| Table 4 (continued)（9–15） | p25 | p25–p26、ヘッダー再掲 |
| Table 5（6 つの研究設計） | p26 | 1 ページに収まる |

行の途中での切断、枠外・ページ外へのはみ出し、セルの重なりはいずれも無い。
**表の内容・数値・番号・本文参照は変更していない。**

---

## 5. 引用文献の全件監査

### 5.1 範囲と方法

本文・Supplementary Methods・Figure legends・Supplementary figure legends の 4 ファイルから
引用キーを機械抽出し、**一意な被引用文献 45 件**を 4 グループに分けて並行監査した。
書誌の形式確認だけでなく、**原稿が引用箇所で述べている主張をその文献が実際に支持しているか**を
一次情報で確認した。

| グループ | 件数 | 内容 |
|:---|:---|:---|
| A | 14 | ソフトウェア 10 件＋統計手法 4 件（ridge, bootstrap, Holm, TOST） |
| B | 7 | メタ研究・先行研究（Ahlmann-Eltze, Ferrari Dacrema, Weber, Ebrahim, Buchka, Wang, Shoeibi） |
| C | 6 | データセット論文（Dixit, Adamson, Datlinger, Norman, Replogle, Wessels） |
| D | 18 | 監査対象の手法論文 17 件＋ TxPert の出版版 |

用いた一次情報: Crossref REST API、DataCite REST API、Europe PMC、PubMed/E-utilities、
bioRxiv/openRxiv API、出版社原文（PMC JATS XML・PDF）、arXiv API、GEO（FTP とテキスト出力）、
zbMATH Open API、OpenAlex、各ソフトウェアの公式 README / citing ページ。

記録:
- **`docs/phase7/reference_audit.tsv`** — 1 文献 1 行、45 行、13 列（統合表）
- `docs/phase7/reference_audit_{A,B,C,D}.tsv` — グループ別の原データ
- `docs/phase7/reference_audit_{A,B,C,D}_notes.md` — 文献ごとの確認 URL、原文の該当記述、修正案

### 5.2 集計

| 指標 | 件数 |
|:---|:---|
| 一意な被引用文献 | **45** |
| 書誌 confirmed | 42 |
| 書誌 corrected（訂正した） | **3** |
| 書誌 unverified | **0** |
| 引用主張 supported | 41 |
| 引用主張 partially_supported | **4** |
| 引用主張 not_supported | **0** |
| 引用主張 unverified | **0** |
| 存在しない文献・別論文を指す DOI | **0** |
| 参照キーの不整合（本文にあって bib に無い） | **0** |
| 重複キー | **0** |
| bib にあるが未引用 | 23（§5.5） |

**ハルシネーションは 1 件も見つからなかった。** 45 件すべてが実在し、DOI/URL はその文献に対応する。

### 5.3 適用した訂正 7 件

| # | 文献 | 問題 | 適用した訂正 |
|:---|:---|:---|:---|
| 1 | `scouter_zhu_2025` | `year = {2025}` は online-first 年。誌面は Nat Comput Sci **6(1):21–28, 2026 年 1 月号**（Europe PMC PMID 41350457, `printPublicationDate` 2026-01-01） | bib の year を 2026 に、キーを **`scouter_zhu_2026`** に改名。本文の引用キー 1 箇所も更新。根拠を `note` に明記 |
| 2 | `ebrahim2014reanalyses` | `pages = {1024}` は開始頁のみ（Crossref の page も不完全） | PubMed `MedlinePgn=1024-32` より **`1024--1032`** に修正 |
| 3 | `pyg_fey_2019` | `journal = {arXiv}` は誤り。arXiv comment は "ICLR 2019 (RLGM Workshop)"、PyG 公式 README の推奨引用も `@inproceedings` | **`@inproceedings`** に変更、`booktitle = {ICLR Workshop on Representation Learning on Graphs and Manifolds}` |
| 4 | `sklearn_pedregosa_2011` | `url` が arXiv 版（著者 19 名・2012 年）を指す一方、書誌は JMLR 版（著者 16 名・2011 年）。読者が混乱する | `url` を **JMLR の版** `https://jmlr.org/papers/v12/pedregosa11a.html` に変更。DOI が arXiv のものである理由を `note` に明記 |
| 5 | `wang2026reliable` | 「re-running the computation をしていない」が過大。同論文は Methods で線形モデルを再学習している。また原文の語は "published per-perturbation benchmark results" | 本文を「using the authors' **published per-perturbation results** rather than re-running the models **for that re-scoring**」に限定 |
| 6–7 | `dixit_2016` / `adamson_2016` / `datlinger_2017` | 本文の「**thousands** of genetic perturbations」が、引用した 3 文献の実際の摂動数（Dixit 24＋14＋10、Adamson ~100、Datlinger 6＋23）を超えている。Datlinger の "thousands" は**細胞数**に掛かる語 | 本文を「**tens to hundreds** of genetic perturbations in one experiment, **and genome-scale screens followed**」に修正 |
| — | `genept_chen_2024`（未引用） | `year = {2024}` だが Nat Biomed Eng **9(4):483–493, 2025** | 未引用だが bib にあるため year を 2025 に修正 |

### 5.4 重点確認の結果（主張の支持）

- **`dacrema2019progress`** — 本研究の設計の先行例という中心的な主張。原文 §2.2 に
  (i) 各論文自身の評価手順の適用、(ii) 共通評価環境を採らない理由の明示、(iii) 省かれていた
  単純ベースラインの追加、の 3 点すべてが逐語レベルで存在する。**書き換え不要。**
  （ACM DL は HTTP 403 のため出版社 PDF は未取得。arXiv camera-ready と Crossref で代替した。）
- **`ahlmanneltze_2025`** — PMC 全文で確認。原文の結論は原稿の記述より**強い**（単純ベースラインを
  一つも上回らない）。原稿は控えめな方向に外しているので修正不要。
- **`shoeibi2026prereg`** — 4 点（pre-registered、foundation model 3 つ、単独摂動のみ、加法ベースラインなし）
  すべて支持。arXiv v2 に予定 DOI の記載があるが Crossref 404 で会議録は未出版。
- **`norman_2019`（最重要）** — CRISPRa・K562・**GEO GSE133344** の 3 点すべて支持。
  原稿の **105 単独 / 131 二重 / ペア登場遺伝子 73 / 被覆 2.40%・4.99%** は、著者寄託ファイル
  `GSE133344_filtered_cell_identities.csv.gz` を FTP から取得して再集計したところ**完全に再現された**。
  つまりこれらは GEARS 前処理の産物ではなく原著寄託データそのものの値である。
  一方、原著**本文**の表記は「112 hit 遺伝子」「132 gene pairs を選択」「287 perturbations」である。
  差は説明がつく（132 のうち 1 ペアがデータに無い／287 はコンストラクト単位）。
  **原稿を誤りと判定する根拠は無い**が、査読者の疑義を避けるため、
  この対照を `supplementary_methods.md` S2.2 に注記として追加した
  （欠落 1 ペアの理由は**未確認**と明記）。
- **`replogle_2020`** — 2020 年の Replogle 論文は複数あり得るため厳密に確認した。
  bib の DOI は Nat Biotechnol 2020 の direct-capture Perturb-seq（PMID 32231336, GSE146194）であり、
  2022 年の Cell アトラスではない。「K562 CRISPRi」は原著本文と、本研究が使った
  GSM4367984 の GEO 記録の双方で支持。
- **`wessels_2023`** — THP1（Cas13d, RNA 標的）を確認。Crossref の issued は 2022-12-22（AOP）だが
  誌面は Nat Methods 20(1) 2023 なので bib の 2023 が正しい。
- **後から追加した 6 件が多重遺伝子摂動を評価しているか** — 6/6 を一次資料で直接確認した。
  scLAMBDA Fig. 5(d–f)、biolord Extended Data Fig. 2b、GenePert Table 3、scGenePT Table 5/17、
  SC-MAMBA2 Fig. 4a＋§2.3、SAMS-VAE §4.2 norman-ood＋Fig. 4。
  留保: **biolord は 2 遺伝子条件を評価しているが、Methods は「単独予測の差分の和」で近似すると
  明言しており、多重摂動専用モジュールを持たない**。原稿の語は "evaluate" なので支持されるが、
  この事実は Results 4 と Figure 3a の分類（13 biolord は片方のガイド方向のみを使う）と整合する。
- **TxPert の出版版** — 2026-05-01・Nature Biotechnology・巻号頁未付与を Crossref と
  Europe PMC（PMID 42067667）で確認。**題名は別物、著者は同じ 15 名で 5〜9 番目のみ順序が入れ替わっている**。
  原稿の「a different title and author order」は支持される。
- **`ridge_hoerl_1970`** — 1970 年 Technometrics にリッジ回帰の論文は 2 本あるが、bib の DOI
  `10.1080/00401706.1970.10488634` は "Biased Estimation for Nonorthogonal Problems" 12(1):55–67 を返し、
  bib の題名・巻号頁と一致する。**原典として正しい方を指している。**
- **`holm_1979`** — Crossref に DOI が存在しないことを ISSN 0303-6898 と 1467-9469 の双方・
  1979 年窓で再確認（いずれも 0 件）。書誌値は zbMATH Open（Zbl 0402.62058）と OpenAlex（W2121044470）の
  2 系統で一致。DOI を推測生成していない。

### 5.5 未引用の bib エントリ 23 件

`references.bib` 全 68 件のうち 23 件は現在どこからも引用されていない。
これは誤りではなく、Phase 0–6 の文献調査で照合した記録を残しているためである
（`docs/literature_audit.md`、`docs/phase6/references_notes.md`）。
内訳は、査読版に置き換わったプレプリント（`cpa_lotfollahi_2021_preprint`,
`samsvae_bereket_2023_preprint`, `genept_chen_2023_preprint`, `ahlmanneltze_2024_preprint`）、
コホート外の近接研究（`perturbench_wu_2025`, `scperturb_peidli_2024`, `systema_vinas_2026`,
`scelmo_liu_2026`, `gperturb_xing_2025`, `celloracle_kamimoto_2023`, `geneformer_theodoris_2023`,
`cole_2026`, `csendes_2025`, `souza2026simple`）、メタ研究（`boulesteix2013plea`,
`ioannidis2015metaresearch`, `kapoor2023leakage`, `niessl2022overoptimism`,
`pineau2021reproducibility`）、統計手法（`bh_benjamini_1995`）、データセット
（`replogle_2022`, `wessels_2020`）。**未引用であること自体をここに記録しておく。**

### 5.6 未確認として残したもの

| 事項 | 理由 |
|:---|:---|
| ACM DL 上の Ferrari Dacrema et al. の出版社 PDF | HTTP 403。arXiv camera-ready と Crossref で代替 |
| `weber2019guidelines` の推奨の項目番号 | 推奨は本文 "Selection of methods" 節にあるが、番号付きリストは画像（Fig. 1）内にのみ存在し、テキストとして取得できない。節名で特定した |
| `holm_1979` の issue 番号と JSTOR の stable URL | JSTOR が匿名クライアントに bot チャレンジを返す（Wayback も同様）。広く 6(2) / stable/4615733 と引かれているが、権威ある出典から確認できないため記載しない |
| `holm_1979` の `url`（zbMATH） | 自動取得では HTTP 403（Cloudflare）。書誌値自体は API 経由で確認済み |
| Norman2019 で選択された 132 ペアのうち 1 件が寄託データに無い理由 | 原著・GEO のいずれからも判明しない |
| Norman2019 原著の「287 perturbations」の厳密な定義 | コンストラクト単位（291−4）と一致するが、原著に定義の明記が無い |
| GSM4367984 の GEO 記録にある「dCas9-KRAB」の記載が原著の CRISPRa と矛盾する理由 | GEO 側の記載誤りと推測されるが断定しない。本研究の記述には影響しない |
| SAMS-VAE の proceedings 版 PDF | 有料。内容確認は arXiv v2 で代用した |
| SC-MAMBA2 の Supplementary | 取得できず。多重摂動評価の判定には影響しない（本文 Fig. 4a と §2.3 で確認済み） |

---

## 6. PDF の全ページ目視

`pdftoppm -r 100` で全 32 ページを PNG 化し、まず一覧（6 ページずつのコンタクトシート）で流れを確認し、
そのうえで全ページを読み取れる大きさで個別に確認した。

### 6.1 目視で見つけて直したもの

| 発見 | 対応 |
|:---|:---|
| Table 4 の項目 9〜15 が 20 ページ目で重ね刷りになっていた | §4.2（figure ブロックを breakable に） |
| Figure 4 の Caption が 29 ページ目で文の途中から切れていた | 同上。加えて Caption を短縮 |
| Figure 3・5・6 の Caption も同様に切れていた | 同上 |
| 一度修正した後、Table 4 項目 9 で `rank_genes_groups_cov_all[:20]` が隣のセルに重なって印字された | §4.2 の 5（ゼロ幅スペースによる折り返し） |
| Table 3 の Verdict 列が狭く「Weakly   sup-ported」のように空隙が開いた | 列幅を 18%→22% に、セル内を ragged-right に |
| 最初の修正後も Figure 4・6 の Caption が次ページへ 1〜5 行はみ出した | Caption をさらに短縮（移した文は S14 に全文あり） |

### 6.2 最終確認のチェックリスト

| 項目 | 結果 |
|:---|:---|
| 著者・所属・メールが表題ページに表示される | ✅ p1 |
| ORCID が表示される | ✅ p1 |
| Figure 1〜6 が本文中に 1 度ずつ現れる | ✅ p4, 8, 14, 18, 20, 22（各 `Figure N:` の出現回数 1） |
| 6 図すべてが Caption ごと 1 ページに収まる | ✅ |
| 全 Caption が末尾まで表示される | ✅ 各図の Caption 末尾の文字列を PDF テキストで照合 |
| Discussion が発見の要約で始まる | ✅ p23 |
| Limitations 節が存在する | ✅ p27 |
| Table 3 が文章の導入の後に置かれている | ✅ p23 |
| Table 4 の全 15 項目が表示される | ✅ 15/15 を PDF テキストで照合 |
| Table 4 (continued) の表示 | ✅ p25 |
| 表のヘッダーがページごとに再掲される | ✅ Table 2, 3, 4, 4(cont.) |
| 未解決の引用 `[@...]` | ✅ 0 件 |
| 未解決の参照 `[?]` | ✅ 0 件 |
| 残存プレースホルダー | ✅ 0 件 |
| 図マーカー `<!-- FIGURE N -->` の漏れ | ✅ 0 件（PDF 内の `FIGURE ` 出現 0） |
| 文字化け・空白ページ・不自然な改ページ | ✅ 無し。**この行に当初「末尾の空白 1 ページ」と書いたのは誤りで、Phase 7f で訂正した。** PDF は 32 ページで、第 32 ページには参考文献が 3,021 文字ある。空白に見えたのは、目視に使ったコンタクトシートがページ数の端数を白いマスで埋めたものだった |
| `pytest -q tests/` | ✅ 141 passed |

### 6.3 Word 版

`manuscript.docx` も同じ正本から再生成した。XML を直接検査して確認:

| 項目 | 結果 |
|:---|:---|
| 埋め込み画像 | 6 点（`word/media/rId*.png`、Figure 1〜6） |
| 表 | 6 個（`<w:tbl>`、Table 1, 2, 3, 4, 4(cont.), 5）＝ すべて編集可能な Word の表 |
| Table 4 の項目 15 | 存在（`Reproducibility against independent experimental replicates`） |
| 著者・ORCID・所属・Funding・謝辞 | すべて存在 |
| 未解決の引用 `[@` | 0 件 |
| 見出し構造 | `--toc --toc-depth=2` による目次つき |

### 6.4 新しく生成するようにしたもの — `supplementary_methods.pdf`

**監査の過程で見つかった問題**: `manuscript/supplementary_methods.md` は 15 件の文献を引用している
（ridge, bootstrap, Holm, TOST, ソフトウェア 10 件, TxPert 出版版）が、
**このファイルはこれまで一度も組版されておらず、引用は生の `[@key]` のまま**で、
整形された参考文献リストに解決されたことがなかった。投稿時に必要になるため、
生成スクリプトに `supplementary_methods.pdf` の生成を追加した。

| 項目 | 結果 |
|:---|:---|
| ページ数 | 15 |
| 解決された参考文献 | 15 件 |
| 未解決の `[@` | 0 件 |
| S14（図の補足注記） | 含まれる |

---

## 7. 生成手順

```bash
bash scripts/phase7/build_manuscript.sh
```

これだけで `manuscript.docx`・`manuscript.pdf`・`supplementary_methods.pdf` が再生成される。
スクリプトは次を行う。

1. `manuscript.md` を読み、`<!-- FIGURE N -->` を `figure_legends.md` の Caption つきの図に置換する。
   マーカーが 1 つでも欠けていたり重複していたら、また Caption が見つからなければ**エラーで止まる**。
2. 末尾に `# References` と `::: {#refs}` を付けた中間ファイルを `manuscript/.build/` に書く。
3. Typst プリアンブル `manuscript/.build/preamble.typ` を書き出す（breakable な figure、
   ragged-right なセル、インラインコードの折り返し、Caption の字送り）。
4. pandoc で docx（目次つき）と PDF（Typst エンジン）を生成する。
5. `supplementary_methods.md` に参考文献節を足して PDF を生成する。

**正本は Markdown であり、PDF と docx は生成物である。PDF を手で編集してはならない。**

列幅は `manuscript.md` の pipe table の区切り行のダッシュの長さで決まる
（pandoc がダッシュ長から相対幅を計算し、Typst の `columns: (…%)` になる）。
表の列幅を変えたいときはここを直す。

---

## 8. テストの変更 2 件

`pytest` は最終的に **141 passed** だが、途中で 3 件失敗した。いずれも今回の変更が原因であり、
2 件はテスト側を直した。**判定を緩めてはいない。**

1. **`test28_every_citation_in_the_manuscript_is_in_the_bibliography`** —
   引用キーの抽出が `@([A-Za-z][A-Za-z0-9_]*)` という素朴な正規表現で、
   表題ページに追加した連絡先 `koki.tsuyuzaki@gmail.com` の `@gmail` を
   「bib に無い引用キー」として検出していた。
   **直前が単語文字・ドット・ハイフンの場合は引用ではない**（メールアドレスのローカル部）
   という否定後読みを加えた。テストの意図は変えていない。
2. **`test31b_the_phase6_verification_table_is_kept_as_history`** —
   Phase 6 の照合表にあって現行 bib に無いキーの一覧を
   `["perturbench_wu_2024"]` と固定していた。`scouter_zhu_2025` を改名したので
   期待値を `["perturbench_wu_2024", "scouter_zhu_2025"]` に更新し、
   それぞれの改名理由をコメントに書いた。
3. **`test31_verification_table_records_a_status_for_every_bib_entry`** —
   これはテストではなくデータ側を直した。Phase 7 の照合表
   `docs/phase7/references_verification.tsv` のキーを `scouter_zhu_2026` に更新し、
   `year_bib` と `year_authoritative` を 2026 に、`note` に Europe PMC の根拠を追記した。

---

## 9. 変更したファイル

| ファイル | 変更 |
|:---|:---|
| `manuscript/manuscript.md` | 著者ブロック、Discussion 冒頭と 7 説明の導入、Limitations、Table 4 分割、図マーカー 6 箇所、表の列幅、Declarations、引用の訂正 3 箇所 |
| `manuscript/figure_legends.md` | 6 図の Caption をすべて書き直し。S14 への参照を追加 |
| `manuscript/supplementary_methods.md` | S14「Extended notes on the main figures」を新設（6 小節）。S2.2 に Norman2019 の摂動数の注記を追加 |
| `manuscript/references.bib` | 5 エントリを訂正（scouter の year とキー、ebrahim の頁、pyg の venue、sklearn の url、genept の year） |
| `scripts/phase7/build_manuscript.sh` | 図の本文内配置、Typst プリアンブル、supplementary_methods.pdf の生成 |
| `tests/test_phase6.py` | §8 の 2 件 |
| `docs/phase7/references_verification.tsv` | scouter のキーと年 |
| `docs/phase7/reference_audit.tsv` ほか 9 ファイル | 新規（引用監査の記録） |
| `manuscript/manuscript.pdf` / `.docx` / `supplementary_methods.pdf` | 再生成 |

**行っていないこと**: タイトルの変更、研究結果・主要結論の変更、図そのものの変更、
新規学習・解析、投稿操作、AWS の変更。

---

## 10. 残っている判断事項

1. **投稿先の確定**（`docs/journal_candidates.md`）。Genome Biology を第一候補と想定しているが、
   同誌が求める Abstract の構造化（Background / Results / Conclusions）はまだ行っていない。
   現在の Abstract は 249 語で 250 語以内の制限は満たす。
2. **タイトル**。Phase 7 の指示で維持が確認されているため変更していない。
3. **`genepert_chen_2024`（被引用）の year** — グループ D の監査で、担当外ながら
   同名の未引用エントリ `genept_chen_2024` に年の誤りが見つかり訂正した。
   被引用の `genepert_chen_2024` は confirmed だが、Phase 7 の未解決項目として
   挙がっていた経緯があるので、ここに記録しておく。
4. **biolord の扱い**。多重遺伝子条件を評価しているが Methods は単独予測の和で近似すると明言しており、
   多重摂動専用モジュールを持たない。原稿の "evaluate" という語は支持されるが、
   コホート選定基準の説明をより厳密にするなら、この点を Supplementary Table S1 に注記する余地がある。

---

## 11. 日本語版 `manuscript_jp.pdf`（ユーザー依頼、2026-12-27）

英語版 `manuscript.pdf` が正本であり、日本語版はその訳である。**数値・分母・記号・図表の番号は
英語版と完全に同一**であることを機械的に照合した（§11.3）。図の画像そのものは英語のまま、
一切変更していない。

### 11.1 範囲と方針（ユーザー確認済み）

| 項目 | 方針 |
|:---|:---|
| 訳す範囲 | 本文（要旨〜宣言事項）、Table 1–5 の中身、Figure 1–6 の Caption |
| 訳さない | 図の画像、参考文献の書誌、手法名・モデル名、コード識別子、評価尺度名、数式記号、データセット名、アクセッション、所属・住所・助成金番号・ORCID |
| 専門用語 | 初出のみ「日本語（English）」で併記。例: 加法ベースライン（additive baseline） |
| 文体 | 常体（だ・である） |

英語版の表題ページ直後に、日本語版であること・正本は英語版であることを明記した。

### 11.2 生成

```bash
bash scripts/phase7/build_manuscript_jp.sh
```

正本は `manuscript/manuscript_jp.md` と `manuscript/figure_legends_jp.md`。英語版と同じく、
`<!-- FIGURE N -->` マーカーに Caption つきの図を差し込み、Typst で組む。

**フォント。** conda の `rba-doc` 環境には CJK フォントが無く、システムにも入っていない
（`typst fonts` が見るのは Latin 6 書体のみ）。ディスク上を探索したところ、Pillow パッケージの
テストデータに含まれる **Noto Sans JP Regular**（SIL Open Font License、17,850 グリフ）が
唯一の日本語フォントだった。これを `/data/rba/fonts/` に置き、`typst --font-path` で渡している。
**フォントファイルは Git に入れていない**（大容量バイナリを push しない規則のため）。
別環境での再現手順はビルドスクリプト冒頭のコメントに書いた。

**既知の制約: Bold ウェイトが存在しない。** ディスク上に日本語の Bold / Serif は無く、
太字は Typst の `#show strong: set text(stroke: 0.022em)` による細い輪郭線で代用している。
読む分には本文と区別できるが、英語版と同じ太さの見え方にはならない。Bold を正しく出すには
Noto Sans JP Bold を別途入手して同じディレクトリに置けばよく、スクリプトの変更は要らない。

### 11.3 検証

**構造の照合**（英語版 `manuscript.md` と日本語版 `manuscript_jp.md`）:

| 項目 | 英 | 日 | |
|:---|:---|:---|:---|
| 見出し | 18 | 18 | 一致 |
| 表の行 | 51 | 51 | 一致 |
| 水平線 | 6 | 6 | 一致 |
| 引用 `[@` | 14 | 14 | 一致 |
| 図マーカー | 6 | 6 | 一致 |
| 凡例の見出し | 6 | 6 | 一致 |
| 表の区切り行（列幅指定） | — | — | **バイト単位で一致** |
| 引用キーの集合 | — | — | **一致（diff 差分なし）** |
| 数値トークン（小数・3 桁以上・百分率） | 304 種 | 304 種 | **欠落 0** |

**PDF の検査**（35 ページ）:

| 項目 | 結果 |
|:---|:---|
| 図 1〜6 の Caption | 各 1 回（p4, 9, 15, 20, 22, 24） |
| Table 1–5 | p7, 12, 26, 27, 28(続き), 28 |
| Table 4 の全 15 項目 | 15/15 表示。ヘッダー再掲つきで p27–p28 に分割 |
| 豆腐（□） | 0 件 |
| 未解決の引用 `[@` / `[?]` | 0 件 |
| 図マーカーの残り | 0 件 |
| ORCID・助成金番号・謝辞 | 各 1 件 |
| 全 35 ページの目視 | コンタクトシート 3 枚＋ p24・p27・p28 を原寸で確認。重ね刷り・見切れ・行の途中での切断なし |

ページ数は英語版 32 に対し **35**。日本語の方が同じ内容で行数が増えるためで、欠落ではない。

### 11.4 生成時に見つけて直した不具合 2 件

1. **フォント検出が常に失敗していた。** `ls "$DIR"/*.otf "$DIR"/*.ttf` は、片方の glob が
   外れると、もう片方が一致していても終了コード 2 を返す。`find` で数える方式に変えた。
2. **Figure 2 と 3 の Caption が丸ごと脱落していた。** pandoc は、画像が段落に単独で置かれている
   ときだけ figure として扱い Caption を付ける。翻訳を章ごとに分割・結合した際に図の直後の空行が
   失われ、次の見出しと地続きになったため、2 図が無言でキャプションなしの素の画像になっていた
   （Typst の自動採番もずれ、図が 4 つしかない状態だった）。ビルド側で画像の前後に必ず空行を
   入れるようにして修正した。**PDF のテキスト抽出で `図 N:` を数えなければ見落としていた。**

### 11.5 翻訳中に見つかった英語版の記述の疑問 2 件（**Phase 7f で両件とも修正済み**）

日本語版は原文に忠実に訳してあり、下記は**英語版・日本語版とも変更していない**。
Phase 7e の指示範囲外であり、内容に関わるため独断で直していない。

1. **Results 4 の GenePert**（`manuscript.md` 497–500 行）。
   「test-fold selection is *worse* than nested selection (7.009 → 6.927, interval [−0.118, −0.047])」。
   RMSE は小さいほど良いので、矢印だけを見ると「良くなっている」ように読める。直前の段落の符号の
   約束（補正後 − 補正前）に従えば `7.009`（補正前 = test-fold 選択）→ `6.927`（補正後 = nested）で、
   区間が負であることとも整合し、**記述は正しい**。ただし矢印の向きの約束が明示されていないため
   誤読されやすい。なお同じ節に `×10⁻²` スケールの値が混在する件は
   `docs/phase7/referee_review.md` の指摘 6 として既出である。
2. **Results 2 の「Three reference models」**（195–198 行）。
   続けて No-Change / No-Perturb / Ctrl / Train Mean の 4 つの名前が定義されるが、本文自身が
   No-Perturb と Ctrl は No-Change と同一の予測であると述べているため、**相異なるモデルは 2 つ**
   である。「3 つ」が名前の数を指すのかモデルの数を指すのかが曖昧。

**追記（Phase 7f, 2026-12-27）**: 上記 2 件は Phase 7f で修正した。GenePert については
出力ファイル `results/phase6/14_GenePert/factorial_cells_norman.tsv` で
7.009 = test フォールド選択・6.927 = 入れ子選択であることを確認し、本文の "worse" が正しいこと、
誤っていたのは矢印の向きが未定義だったことを確かめたうえで文面を書き改めた。数値は変えていない。
詳細は `docs/phase7/manuscript_final_report.md` §3。
