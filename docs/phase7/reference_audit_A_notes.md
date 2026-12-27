# 投稿前 引用文献監査 — グループ A: ソフトウェア・統計手法（14 件）

- 監査日: 2026-12-27
- 対象 bib: `/tmp/claude-1000/s/183012991968/scratchpad/phase7e/refaudit/A_software_stats.bib`（14 エントリ）
- 結果表: `docs/phase7/reference_audit_A.tsv`
- 既存記録との関係: `docs/phase7/references_verification.tsv`（行 43–57）の該当 14 件を再利用せず、全件を今回あらためて一次情報から取得して照合した。

## 0. bib の同一性確認（最初に実施）

スクラッチの `A_software_stats.bib` の 14 エントリを `manuscript/references.bib` の同名キーのエントリと
文字列単位で比較し、**14 件すべてが完全一致**（空白を除いて同一）することを確認した。
したがって本報告の判定はそのまま `manuscript/references.bib` の現在値に対する判定である。
（比較スクリプトは使い捨てでスクラッチに作成、リポジトリには残していない。）

## 1. 確認に用いた一次情報の URL（全件）

| key | 確認 URL | HTTP |
|---|---|---|
| numpy_harris_2020 | `https://api.crossref.org/works/10.1038/s41586-020-2649-2` / `https://numpy.org/citing-numpy/` | 200 / 200 |
| scipy_virtanen_2020 | `https://api.crossref.org/works/10.1038/s41592-019-0686-2` / `https://scipy.org/citing-scipy/` | 200 / 200 |
| pandas_mckinney_2010 | `https://api.crossref.org/works/10.25080/Majora-92bf1922-00a` / `https://pandas.pydata.org/about/citing.html` | 200 / 200 |
| sklearn_pedregosa_2011 | `https://jmlr.org/papers/v12/pedregosa11a.html` / `https://scikit-learn.org/stable/about.html` / `https://api.datacite.org/dois/10.48550/arXiv.1201.0490` / `https://export.arxiv.org/api/query?id_list=1201.0490` | 200 ×4 |
| matplotlib_hunter_2007 | `https://api.crossref.org/works/10.1109/MCSE.2007.55` / `https://matplotlib.org/stable/project/citing.html` | 200 / 200 |
| scanpy_wolf_2018 | `https://api.crossref.org/works/10.1186/s13059-017-1382-0` / `https://raw.githubusercontent.com/scverse/scanpy/main/README.md` | 200 / 200 |
| anndata_virshup_2024 | `https://api.crossref.org/works/10.21105/joss.04371` / `https://joss.theoj.org/papers/10.21105/joss.04371` | 200 / 200 |
| pytorch_paszke_2019 | `https://papers.neurips.cc/paper_files/paper/2019/hash/bdbca288fee7f92f2bfa9f7012727740-Abstract.html` / 同 `…-Bibtex.bib` / `https://export.arxiv.org/api/query?id_list=1912.01703` / `https://api.datacite.org/dois/10.48550/arXiv.1912.01703` | 200 ×4 |
| pyg_fey_2019 | `https://export.arxiv.org/api/query?id_list=1903.02428` / `https://api.datacite.org/dois/10.48550/arXiv.1903.02428` / `https://raw.githubusercontent.com/pyg-team/pytorch_geometric/master/README.md` | 200 ×3 |
| scvitools_gayoso_2022 | `https://api.crossref.org/works/10.1038/s41587-021-01206-w` / `https://raw.githubusercontent.com/scverse/scvi-tools/main/README.md` | 200 / 200 |
| ridge_hoerl_1970 | `https://api.crossref.org/works/10.1080/00401706.1970.10488634` / 姉妹論文 `…10488635` / Crossref 書誌検索（1970 年窓） | 200 ×3 |
| bootstrap_efron_1979 | `https://api.crossref.org/works/10.1214/aos/1176344552` | 200 |
| holm_1979 | `https://api.zbmath.org/v1/document/3624650` / `https://api.openalex.org/works/W2121044470` / `https://api.crossref.org/journals/0303-6898/works?filter=from-pub-date:1979-01-01,until-pub-date:1979-12-31` / 同 `1467-9469` / `https://zbmath.org/3624650` | 200 / 200 / 200 / 200 / **403** |
| tost_schuirmann_1987 | `https://api.crossref.org/works/10.1007/BF01068419` | 200 |

User-Agent は `rba-ref-audit/1.0`（ユーザー名・プロジェクト名・連絡先等の個人情報は一切送信していない）。

## 2. プレプリント / 出版版の別

| key | 別 | 根拠 |
|---|---|---|
| numpy / scipy / matplotlib / scanpy / scvi-tools / ridge / bootstrap / TOST | **出版版（査読誌）** | Crossref が `type: journal-article` と巻号頁を返す |
| pandas_mckinney_2010 | **出版版（会議録論文）** | Crossref `type: proceedings-article`、container-title に "Proceedings of the 9th Python in Science Conference" |
| sklearn_pedregosa_2011 | **出版版（JMLR）**。ただし bib の DOI は同一論文の **arXiv プレプリント**レコードのもの | JMLR 公式ページで 12(85):2825–2830, 2011（著者 16 名）。DataCite は同 DOI を publisher=arXiv / publicationYear=2012 / 著者 19 名として返す |
| anndata_virshup_2024 | **出版版（JOSS、査読済み）** | JOSS 論文ページに「Submitted 16 December 2021・Published 16 September 2024」、レビュア 2 名が明記。別に bioRxiv プレプリント `10.1101/2021.12.16.473007`「anndata: Annotated data」（2021-12-19、同一著者 5 名）が存在するが、bib は出版版を引用 |
| pytorch_paszke_2019 | **出版版（NeurIPS 32 会議録）**。DOI だけは arXiv レコードのもの | NeurIPS 公式論文ページに会議録名と著者 21 名。Crossref に NeurIPS 会議録の DOI なし |
| pyg_fey_2019 | **ワークショップ論文（ICLR 2019 RLGM Workshop）**。bib は「Preprint」と表記 → §4 参照 | arXiv comment「ICLR 2019 (RLGM Workshop)」、PyG 公式 README の推奨引用が `@inproceedings … booktitle={ICLR Workshop on Representation Learning on Graphs and Manifolds}` |
| holm_1979 | **出版版（Scandinavian Journal of Statistics）**。DOI なし | §3 参照 |

## 3. Hoerl & Kennard (1970) — 2 本のうちどちらか（判定根拠）

1970 年の *Technometrics* 第 12 巻第 1 号には、Hoerl & Kennard によるリッジ回帰の論文が 2 本ある。
Crossref から両方を個別に取得して比較した。

| DOI | 題名 | 巻(号):頁 |
|---|---|---|
| **10.1080/00401706.1970.10488634** | **Ridge Regression: Biased Estimation for Nonorthogonal Problems** | **12(1):55–67** |
| 10.1080/00401706.1970.10488635 | Ridge Regression: Applications to Nonorthogonal Problems | 12(1):69–82 |

`manuscript/references.bib` の `ridge_hoerl_1970` は DOI として前者（…10488634）を持ち、題名
"Ridge Regression: Biased Estimation for Nonorthogonal Problems"、巻号頁 12(1):55–67 を記載している。
**Crossref がその DOI に対して返す題名・巻・号・頁・年・著者が bib の記載と完全に一致する**ため、
bib は確かに理論的原典である「Biased Estimation」の方を指していると判定した（姉妹論文「Applications」
の頁 69–82 とは重ならないので取り違えの余地はない）。
Crossref の 1970 年窓での書誌検索でも、この 2 本以外に Hoerl & Kennard のリッジ回帰論文は見つからなかった。

原稿 `supplementary_methods.md:125` の主張は「推定はリッジ回帰 [@ridge_hoerl_1970]、切片は非罰則」であり、
リッジ回帰という推定法の出典として引用しているだけで、切片の扱いや λ=0 での最小ノルム解は本研究の実装仕様である。
よって claim_status は supported。

## 4. 唯一の要訂正項目: `pyg_fey_2019` の venue 表記

現状（旧）:

```
@article{pyg_fey_2019, ... journal = {arXiv}, year = {2019},
  doi = {10.48550/arXiv.1903.02428}, note = {Preprint, arXiv:1903.02428} }
```

確認された事実:
- arXiv API の `arxiv:comment` は **"ICLR 2019 (RLGM Workshop)"**（v3, 2019-04-25）。
- PyG 公式 README（`pyg-team/pytorch_geometric`, master, 458–468 行目）の推奨引用は
  `@inproceedings{Fey/Lenssen/2019, title={Fast Graph Representation Learning with {PyTorch Geometric}},
  author={Fey, Matthias and Lenssen, Jan E.}, booktitle={ICLR Workshop on Representation Learning on Graphs
  and Manifolds}, year={2019}}`。
- Crossref に当該ワークショップ論文の DOI は見つからない（arXiv DOI が唯一の永続識別子）。

提案する新しい値:

```
@inproceedings{pyg_fey_2019,
  author    = {Fey, Matthias and Lenssen, Jan Eric},
  title     = {{Fast Graph Representation Learning with PyTorch Geometric}},
  booktitle = {ICLR Workshop on Representation Learning on Graphs and Manifolds},
  year      = {2019},
  doi       = {10.48550/arXiv.1903.02428},
  url       = {https://doi.org/10.48550/arXiv.1903.02428},
  note      = {ICLR 2019 RLGM Workshop; arXiv:1903.02428}
}
```

著者名について: 公式 README は "Lenssen, Jan E."、arXiv は "Jan Eric Lenssen" とフルミドルネーム。
bib の "Lenssen, Jan Eric" は arXiv の記載に一致しており、変更不要。

**本報告では `manuscript/references.bib` を変更していない**（監査結果の報告のみ。適用の可否は統括エージェント／ユーザーの判断）。

## 5. DOI を持たない文献の扱い: `holm_1979`

- Crossref に DOI が存在しないことを、印刷版 ISSN **0303-6898** と電子版 ISSN **1467-9469** の両方について
  1979 年の発行窓で確認した（`total-results: 0`、いずれも 2026-12-27）。題名での Crossref 書誌検索でも
  本論文は現れず、現れたのは Hochberg (1988) ほか後続文献のみ。
- 書誌値は独立した 2 つの書誌データベースで一致:
  - zbMATH Open API（document 3624650, Zbl 0402.62058）: `"Scand. J. Stat., Theory Appl. 6, 65-70 (1979)."`、
    著者 "Holm, Sture"、series.volume `"6"`、series.issue `null`、pages `"65-70"`。
  - OpenAlex（W2121044470）: `doi: null`、`publication_year: 1979`、
    `biblio: {volume: "6", issue: null, first_page: "65", last_page: "70"}`、venue "Scandinavian Journal of Statistics"。
- **号数**: 両データベースとも issue は null。広く「6(2)」と引用されるが、権威ある出典からは確認できていない。
  bib は号数を記載していないので、この点で誤りはない（未確認のものを書いていない、という意味で §2 の原則に適合）。
- **JSTOR stable URL / 10.2307 DOI**: 既存記録（`references_verification.tsv` 行 56）のとおり、JSTOR は匿名クライアントに
  bot チャレンジを返すため確認できない。今回も再取得を試みていない（前回の未確認理由が変わる材料がないため）。
  bib はこれらを記載していない。
- **残る未確認点（今回新たに判明）**: bib の `url = {https://zbmath.org/3624650}` は、自動取得では
  Cloudflare の "Just a moment..." 画面が返り **HTTP 403**（本文 5004 バイト、書誌情報なし）。
  人間のブラウザでは開ける可能性が高いが、本監査では「解決すること」を確認できていない。
  代替案: (a) 確認済みの `https://api.zbmath.org/v1/document/3624650` に差し替える、(b) url を省略して
  note に Zbl 番号（Zbl 0402.62058）を記す。いずれも書誌の正しさには影響しないため、判定は confirmed のままとした。

## 6. 訂正が必要な書誌の新旧対照（まとめ）

| key | 旧 | 新（提案） | 種別 |
|---|---|---|---|
| pyg_fey_2019 | `@article`, `journal = {arXiv}`, `note = {Preprint, arXiv:1903.02428}` | `@inproceedings`, `booktitle = {ICLR Workshop on Representation Learning on Graphs and Manifolds}`, `note = {ICLR 2019 RLGM Workshop; arXiv:1903.02428}` | **要訂正（venue の種別が誤り）** |
| holm_1979 | `url = {https://zbmath.org/3624650}` | `url = {https://api.zbmath.org/v1/document/3624650}`（または url 省略 + note に Zbl 0402.62058） | 任意（到達性の改善のみ。書誌値は正しい） |
| sklearn_pedregosa_2011 | `url = {https://doi.org/10.48550/arXiv.1201.0490}` | `url = {https://jmlr.org/papers/v12/pedregosa11a.html}`（doi と note は維持） | 任意（DOI 解決先が arXiv 版・著者 19 名・2012 年であることによる読者の混乱を避けるため） |

上記以外の 12 件（numpy, scipy, pandas, sklearn の書誌本体, matplotlib, scanpy, anndata, pytorch, scvi-tools, ridge, bootstrap, TOST）は
**訂正不要**。書誌 14 件のうち `unverified` は 0 件、`corrected`（要訂正）1 件、残り 13 件 `confirmed`。

## 7. 原稿の主張の裏づけ（claim_status）

原稿が各文献に負わせている主張は、いずれも
(i) 当該ソフトウェアの正規引用、または (ii) 当該統計手法の原典、という範囲に収まっており、
14 件すべて `supported`。該当箇所は `manuscript/supplementary_methods.md` の
125 行目（ridge）、203 行目（bootstrap）、230 行目（Holm）、235 行目（TOST）、557–561 行目（ソフトウェア 10 件）。

ソフトウェア 10 件については、使用の事実も裏づけを確認した: `envs/*.yml` に
numpy 37 / scipy 36 / pandas 37 / scikit-learn 36 / matplotlib 36 / scanpy 37 / anndata 37 ファイル、
pytorch 21 / torch-geometric 17 / scvi-tools 8 ファイルが現れる（PyTorch 系と scvi-tools が再現手法側に限られる点も、
原稿の「The reproduced methods additionally require …」という区別と整合）。

補足として記録しておく 2 点（いずれも訂正を要さない）:
- pandas 公式 citing ページは論文に加えて Zenodo のソフトウェア DOI（`10.5281/zenodo.3509134`）の併記も推奨している。
  原稿は論文のみを引用。原稿の主張（「pandas を使用した」）には十分。
- Efron (1979) は「paired bootstrap を test condition 上で 10,000 回」という本研究固有の適用形そのものを述べてはおらず、
  本引用はブートストラップ原理の出典として機能する。原稿の文言もそれ以上を主張していない。

## 8. 未確認事項（まとめ）

1. `holm_1979` の号数（6(2) とされる）— zbMATH・OpenAlex とも null。bib は記載していない。
2. `holm_1979` の JSTOR stable URL / 10.2307 DOI — JSTOR が自動取得を拒否。bib は記載していない。
3. `holm_1979` の bib 記載 url `https://zbmath.org/3624650` の到達性 — 自動取得では HTTP 403（Cloudflare）。
4. `pytorch_paszke_2019` の会議録内の頁番号 — NeurIPS 公式 BibTeX 自体が `pages = {}` で空。bib も記載していない。
5. 古典 4 件のうち Hoerl & Kennard 1970 / Efron 1979 / Schuirmann 1987 は Crossref で DOI が解決し書誌を取得できたため、
   事前に想定されていた「出版社が自動取得を拒む」事態は起きなかった。Taylor & Francis / JSTOR の原文ページには
   アクセスしていない（Crossref で十分に確認できたため）。

## 9. ユーザーの判断が必要な事項

- `pyg_fey_2019` の `@inproceedings` 化（§4 の新しい値）を `manuscript/references.bib` に適用するか。
- `holm_1979` の url、`sklearn_pedregosa_2011` の url を §6 の案に差し替えるか（いずれも任意）。
