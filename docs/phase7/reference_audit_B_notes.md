# 引用文献監査 グループ B（メタ研究・先行研究 7 件）

- 対象 bib: `/tmp/claude-1000/s/183012991968/scratchpad/phase7e/refaudit/B_metaresearch.bib`
- 対象原稿: `/home/ubuntu/rba-experiments/manuscript/manuscript.md`
- 集計表: `docs/phase7/reference_audit_B.tsv`
- 照会日: 2026-12-27（すべて本日取得した一次情報に基づく）
- 方針: 書誌の形式確認に加え、**原稿が引用箇所で述べている主張を当該文献が実際に支持するか**を原文（本文）で確認した。
  取得できなかった経路は「未確認」とその理由を明記し、「問題なし」とは扱っていない。

## 総括

| 項目 | 件数 |
|---|---|
| 対象 | 7 |
| claim: supported | 6 |
| claim: partially_supported | 1（`wang2026reliable`） |
| claim: not_supported | 0 |
| claim: unverified | 0 |
| 書誌: corrected（要修正） | 1（`ebrahim2014reanalyses` の頁範囲） |

原稿の修正が必要なのは 2 点のみ（`ebrahim2014reanalyses` の bib の頁、`wang2026reliable` を記述する文の限定句）。
それ以外は訂正不要で、任意の精度向上提案を各節に記した。

---

## 1. `ahlmanneltze_2025`

### 確認した一次情報
- Crossref: `https://api.crossref.org/works/10.1038/s41592-025-02772-6`
  → title / 著者 3 名 / Nature Methods / volume 22, issue 8, page 1657-1661 / published-print 2025-08, published-online 2025-08-04。bib と完全一致。
- Europe PMC: PMID 40759747, PMCID PMC12328236（open access）
- 本文全文: NCBI E-utilities `efetch.fcgi?db=pmc&id=12328236`（JATS XML）

### 原稿の主張と原文の対応
原稿（Introduction l.48-50）:
> The most direct precedent compares deep perturbation-response models against simple baselines on common data and **finds the simple baselines competitive**.

原文の該当記述:
- 要旨: 「we compared five foundation models and two other deep learning models against deliberately simple baselines for predicting transcriptome changes after single or double perturbations. **None outperformed the baselines**」
- Main: 「we benchmarked the performance of these models against GEARS and CPA and against deliberately simplistic baselines」
- Main（二重摂動）: 「For comparison, we included two simple baselines: (1) the 'no change' model ... and (2) the 'additive' model ... **All models had a prediction error substantially higher than the additive baseline**」
- Main（単独摂動）: 「**None of the deep learning models was able to consistently outperform the mean prediction or the linear model**」
- 共通データである点: Methods/Limitations「we used only four datasets. We chose these as they were used in the publications presenting GEARS, scGPT and scFoundation」（Norman 2019 / Adamson 2016 / Replogle 2022 K562・RPE1）。全手法を同一データ・同一指標で評価しているので「on common data」は支持される。

### 判定
**supported。** DOI 10.1038/s41592-025-02772-6 は確かにこの論文である（Crossref の題名・著者・誌名・巻号頁がすべて bib と一致）。

### 推奨する原稿の修正文（任意・精度向上）
原文の結論は「competitive」より強い（単純ベースラインを一つも上回らなかった）。より忠実にするなら:

> The most direct precedent compares deep perturbation-response models against simple baselines on common data and finds that **none of the deep models outperformed the baselines**.

---

## 2. `dacrema2019progress`（本研究の設計の先行例 — 重点確認）

### 確認した一次情報
- Crossref: `https://api.crossref.org/works/10.1145/3298689.3347058`
  → title / 著者 3 名 / "Proceedings of the 13th ACM Conference on Recommender Systems" / page 101-109 / 2019-09-10。bib と一致（bib の "(RecSys '19)" は可読性のための付記で Crossref の container-title には含まれない。既存 `references_verification.tsv` の記載どおり）。
- arXiv: `https://arxiv.org/abs/1907.06902`（v1 2019-07-16、v3 まで存在）
- 本文: `https://ar5iv.labs.arxiv.org/html/1907.06902` — ACM の著作権ブロック・ISBN 978-1-4503-6243-6/19/09・DOI 10.1145/3298689.3347058 を含む camera-ready 版のレンダリング。
- **未取得**: `https://dl.acm.org/doi/10.1145/3298689.3347058` は **HTTP 403**（出版社による自動取得拒否）。したがって出版社原文 PDF そのものは未確認であり、本文の確認は arXiv camera-ready 版と Crossref 預託データによる。両者は節構成・頁数・DOI が一致しており、以下の引用が ACM 版と異なる可能性は低いが、ここは「未確認」として明記しておく。

### 3 つの下位主張の検証（すべて §2.2 Evaluation Methodology / Baselines）

**(i) 各論文自身の評価手順を適用した** → 支持（ほぼ逐語）
> "In this work, we therefore reproduce the work by **refactoring the original implementations in a way that allows us to apply the same evaluation procedure that was used in the original papers**. Specifically, refactoring is done in a way that the original code for training, hyper-parameter optimization and prediction are separated from the evaluation code. This evaluation code is then also used for the baselines."

**(ii) 共通評価環境を明示的に採らなかった（原著の報告値を再現できないため）** → 支持（ほぼ逐語）
> "One is to evaluate all considered methods within the same defined environment, using the same datasets and the exact same evaluation procedure for all algorithms as done in [29]. While such an approach helps us obtain a picture of how different methods compare across datasets, **the implemented evaluation procedure might be slightly different from the one used in the original papers. As such, this approach would not allow us to exactly reproduce what has been originally reported, which is the goal in this present work.**"

→ 二つの選択肢を提示したうえで共通環境を採らない理由を明示しているので、原稿の "explicitly rejecting a common evaluation environment because it would not reproduce what the original papers reported" は原文に即している。

**(iii) 省かれていた単純ベースラインを追加した** → 支持
> （§1）"In the second part of our study, we **re-executed the experiments reported in the original papers, but also included additional baseline methods in the comparison**. Specifically, we used heuristic methods based on user-based and item-based nearest neighbors as well as two variants of a simple graph-based approach."
> （§2.2 Baselines）"We considered the following baseline methods in our experiments, **all of which are conceptually simple**."（TopPopular, ItemKNN, UserKNN, P3alpha, RP3beta）

### 判定
**supported。3 点すべてが原文に書かれている。原稿の書き換えは不要。**

### 精度向上の提案（任意）
原著は §4.2 Progress Assessment で、原因を「省略」だけでなく「調整不足」にも帰している:
> "One main reason for this **phantom progress** ... lies in **the choice of the baselines and the lack of a proper optimization of the baselines**."

原稿の "the simple baselines those papers had omitted" は、追加されたベースライン（TopPopular/ItemKNN 等）が原著の比較に含まれていなかったという意味では正しい。
より原文に忠実にしたい場合は "the simple baselines those papers had omitted **or left untuned**" とする選択肢がある（必須ではない）。
なお Dacrema らのベースラインは各データセットでハイパーパラメータ最適化されている点が本研究の加法モデル（調整不要）と異なるので、
Supplementary Methods で先行例との差異を述べる際はこの点に触れると正確。

---

## 3. `weber2019guidelines`

### 確認した一次情報
- Crossref: `https://api.crossref.org/works/10.1186/s13059-019-1738-8` → Genome Biology 20(1), article-number 125、著者 9 名、published-online 2019-06-20。bib と一致。
- Europe PMC: PMID 31221194, PMCID PMC6584985
- 本文全文: NCBI E-utilities `efetch.fcgi?db=pmc&id=6584985`

### 原稿の主張と原文の対応
原稿（Introduction l.78-79）:
> benchmarking guidelines in computational biology **already recommend including simple baselines**

該当箇所 — **"Selection of methods" 節（第 1 段落）**:
> "When developing a new method, it is generally sufficient to select a representative subset of existing methods to compare against. For example, this could consist of the current best-performing methods (if known), **a simple 'baseline' method**, and any methods that are widely used."

補助的な関連記述 — "Evaluation criteria: secondary measures" 節:
> "**Null comparisons can be constructed by randomizing group labels** such that datasets do not contain any true signal, which can provide information on error rates"

### 節・項目番号について（重要・未確認事項）
本論文の推奨は本文中では**番号付けされていない**。「The review is structured as a series of guidelines (Fig. 1)」とあるが、
Fig. 1「Summary of guidelines」は画像であり、PMC の JATS 本文からは項目番号を確認できなかった（未確認）。
したがって引用時に示せる最も確かな位置は**節名 "Selection of methods"** である。原稿本文に位置を書く必要は通常ないが、
査読者に問われた場合はこの節名で答えるのが正確で、「ガイドライン第 N 項」のような番号での特定は避けるべき。

### 判定
**supported。原稿の書き換えは不要。**

---

## 4. `ebrahim2014reanalyses`

### 確認した一次情報
- Crossref: `https://api.crossref.org/works/10.1001/jama.2014.9646` → JAMA 312(10), page "1024"、著者 7 名、2014-09-10。
- Europe PMC: PMID 25203082（構造化抄録全文を取得）
- PubMed: NCBI E-utilities `efetch.fcgi?db=pubmed&id=25203082` → `<Volume>312` `<Issue>10` `<MedlinePgn>1024-32`
- 本文（JAMA 本体）は購読制のため未取得。ただし当該の数値は構造化抄録の Results/Conclusions に明記されており、推測を要しない。

### 原稿の主張と原文の対応
原稿（Introduction l.79-80）:
> clinical-trial reanalyses **already report what fraction of published conclusions change**

原文（Results）:
> "We identified **37 eligible reanalyses in 36 published articles** ... **Thirteen reanalyses (35%) led to interpretations different from that of the original article**, 3 (8%) showing that different patients should be treated; 1 (3%), that fewer patients should be treated; and 9 (24%), that more patients should be treated."

原文（Conclusions and relevance）:
> "**Thirty-five percent of published reanalyses led to changes in findings that implied conclusions different from those of the original article** about the types and number of patients who should be treated."

→ 「何件中何件（割合）が変わったか」を明示的に報告している。**supported。**

### 書誌の修正（必須）
bib の `pages = {1024}` は開始頁のみ。PubMed の `MedlinePgn = 1024-32` より、正しくは:

```bibtex
  pages   = {1024--1032},
```

（Crossref の `page` フィールドも "1024" のみで不完全。PubMed を典拠とする。）

### 推奨する原稿の修正文（任意）
数値を本文に出すと検証しやすくなる:

> clinical-trial reanalyses already report what fraction of published conclusions change — 13 of 37 (35%) in one survey [@ebrahim2014reanalyses]

---

## 5. `buchka2021optimistic`

### 確認した一次情報
- Crossref: `https://api.crossref.org/works/10.1186/s13059-021-02365-4` → Genome Biology 22(1), article-number 152、著者 5 名、published-online 2021-05-11。bib と一致。
- Europe PMC: PMID 33975646, PMCID PMC8111726
- 本文全文: NCBI E-utilities `efetch.fcgi?db=pmc&id=8111726`

### 原稿の主張と原文の対応
原稿（Introduction l.80-81）:
> the **self-assessment bias** that motivates all of this **has been quantified**

原文（Background / Results and discussion）:
- 設計: 「We surveyed papers presenting new methods and checked whether these new methods were assessed as better than existing competitors. We then investigated whether the same pairwise comparisons, when performed in later—presumably unbiased—studies, again evaluated the new method as better than the old.」（非中立比較 vs 中立比較、Fig.1）
- **効果量（論文を単位とする第 1 解析）**:
  > "the new method was ranked better than the older in **94.7% (18 of 19)** of the comparisons from non-neutral papers introducing the new method ... In neutral comparisons ... these same new methods outperformed **64.3% (49.5 of 77** neutral comparisons, where pairs with equal performances count as 0.5)."
- **効果量（サブスタディを単位とする第 2 解析）**:
  > "The newer method was ranked better than the older in **83.2% (136.5 of 164)** of the comparisons from non-neutral substudies ... higher than the **61.2% (408.5 of 667)** observed for neutral substudies, again suggesting optimistic bias."
- 対象領域: Illumina HumanMethylation450K BeadChip の正規化手法（エピジェネティクス）。摂動予測ではないが、原稿は領域を限定して主張していないので問題ない。

### 判定
**supported（定量されている）。原稿の書き換えは不要。**

### 用語についての注意（任意の修正提案）
原著が一貫して使う用語は **"optimistic bias"** であり、"self-assessment trap" は引用文献 [16,17] の用語として紹介されている。
"self-assessment bias" という語そのものは原著に無い。原稿の表現を保つ場合でも、原著用語と効果量を添えると査読に耐えやすい:

> the self-assessment bias that motivates all of this has been quantified — new methods win 94.7% of the comparisons reported in the papers introducing them, but only 64.3% of the same comparisons made in later neutral studies [@buchka2021optimistic]

---

## 6. `wang2026reliable`（新しい文献 — 重点確認）

### 確認した一次情報（実在・版の確認）
- Crossref: `https://api.crossref.org/works/10.64898/2026.08.11.744177` → type **posted-content**、institution: bioRxiv、group-title: Bioinformatics、posted 2026-08-12、著者 5 名（Wang, Kuipers, Hugi, Platt, Beerenwinkel）。bib と一致。
- bioRxiv/openRxiv API: `https://api.biorxiv.org/details/biorxiv/10.64898/2026.08.11.744177`
  → **version 1 のみ、`"published":"NA"`**、license cc_by_nc、corresponding author Niko Beerenwinkel (ETH Zurich)。
  → **2026-12-27 時点でプレプリントのみ。査読出版版は存在しない。**
- Europe PMC: PPR1297419（抄録のみ、PMCID なし）
- 本文全文: `https://www.biorxiv.org/content/10.64898/2026.08.11.744177v1.full`（Results / Discussion / Methods を取得）

### 原稿の 3 つの主張の検証
原稿（Discussion l.904-907）:
> One **re-scores published perturbation benchmarks on their original metrics**, but **from the authors' published result tables rather than by re-running the computation**, and **takes benchmark studies rather than method papers as its unit**.

**(a) 原尺度での再スコアリング → 支持**
Fig.2b 凡例:
> "**Pearson correlation was selected as the main metric used in the original studies.** While both studies calculated the Pearson correlation between the predicted and the measured change in expression relative to control, Wei et al. used the top 100 differentially expressed genes (DEGs) and Ahlmann-Eltze et al. used the top 1,000 highly expressing genes in the control condition."

**(b) 著者公表の結果表を使い、再実行していない → 部分的に支持**
Methods "Benchmark re-evaluation":
> "**We obtained published per-perturbation benchmark results from Wei et al. and Ahlmann-Eltze et al.** The Wei et al. benchmark spans six configurations: genetic single (9 datasets, 15 methods), genetic combo (4 datasets, 15 methods), chemical single (3 datasets, 9 methods), chemical combo (1 dataset, 6 methods), cellular IID (12 datasets, 14 methods) and cellular OOD (12 datasets, 14 methods) ... The Ahlmann-Eltze et al. benchmark spans two configurations"

→ ベンチマーク再スコアリングについては**支持される**（モデルを再実行せず、公表済みの摂動ごとの結果を使っている）。
**ただし同論文は別解析でモデルを再学習している**:
> Methods "Retraining on quality-filtered subsets": "**we re-trained the linear model of Wei et al. on nested subsets of the training perturbations** and evaluated every subset on a common held-out test set. We restricted this analysis to three genetic single Perturb-seq datasets (Replogle K562-essential, Replogle RPE1-essential, and Adamson)."

したがって「re-running the computation をしていない」を論文全体にかかる記述と読まれると不正確になる。

**(c) ベンチマーク研究が単位 → 支持**
再解析対象は 2 件の**ベンチマーク研究**（Wei et al. の scPerturBench、Ahlmann-Eltze et al.）の計 8 構成であり、個々の手法論文ではない。

### 「both arrive at conclusions consistent with it」の確認
Results 2.2 末尾:
> "after restricting the evaluation to specific targets and normalizing by their measurement reliability, **no method separated strongly from the others, reinforcing recent reports that complex architectures do not substantially outperform simple linear baselines on perturbation prediction**"

→ 本研究の結論と整合するという原稿の記述は支持される。
（なお同論文の主要な主張は「品質で層別すると順位が入れ替わる」ことで、Wei et al. の genetic single では scGPT が 1 位→8 位、GenePert が 1 位に上昇、8 構成中 5 構成で首位手法が交代、と報告している。
この「順位の不安定性」は本研究の RQ2 と関係が深いので、Results 1 または Supplementary Methods で触れる価値がある — 将来の研究候補ではなく、現原稿の関連研究節の充実として。）

### 判定
**partially_supported。** 書誌・実在・(a)(c) は確認済み。(b) の限定が必要。

### 推奨する原稿の修正文
> One re-scores published perturbation benchmarks on their original metrics — **for that re-scoring, from the authors' published per-perturbation results rather than by re-running the models** (it does re-train one linear model in a separate, quality-filtered training analysis) — and takes benchmark studies rather than method papers as its unit [@wang2026reliable].

短くしたい場合:

> One re-scores published perturbation benchmarks on their original metrics, using the authors' **published per-perturbation results** rather than re-running the models, and takes benchmark studies rather than method papers as its unit.

（"result tables" → "per-perturbation results" への置換は、原文の表現に合わせるためのもの。）

---

## 7. `shoeibi2026prereg`（新しい文献 — 重点確認）

### 確認した一次情報（実在・版の確認）
- arXiv API: `https://export.arxiv.org/api/query?id_list=2608.26170`
  → 1 件ヒット。id `http://arxiv.org/abs/2608.26170v2`、published 2026-07-21、updated 2026-12-04、
    著者 Mehrdad Shoeibi / Niloofar Yousefi、primary category q-bio.OT。題名は bib と完全一致。
- arXiv abs ページ: `https://arxiv.org/abs/2608.26170`
- 本文: `https://ar5iv.labs.arxiv.org/html/2608.26170`（§3.2 External datasets, §3.3 Weak-label construction, §3.4 Feature representations, §3.5 model family, §4 Results）
- **出版状況**: arXiv v2 の comment 欄は
  > "Accepted as a full paper at the 42nd ACM/SIGAPP Symposium on Applied Computing (SAC '27), Gwangju, Republic of Korea, April 2027. Camera-ready version; the appendix is provided as an ancillary file. **DOI (active after publication in the ACM Digital Library): 10.1145/3863959.3873264**"
  - この DOI を Crossref に照会 → `https://api.crossref.org/works/10.1145/3863959.3873264` は **HTTP 404 "Resource not found"**（2026-12-27）。
  - すなわち **2026-12-27 時点では会議録未出版・DOI 未登録。採択の事実は arXiv の著者記載以外では未確認**（既存の bib note の判断は正しい）。

### 原稿の 4 つの主張の検証
原稿（Discussion l.907-909）:
> The other applies **pre-registered replication categories** to **three transcriptomic foundation models**, but **under unified conditions**, **on single perturbations only**, and **without additive baselines**.

**(a) pre-registered → 支持**
> （要旨）"We introduce a final-test-once evaluation framework **whose outcome rule, seeds, target-gene-grouped splits, and controls were pre-registered before the first final test**."
> （§2 貢献）"a locked outcome cascade, a strong expression baseline, a matched-capacity Gaussian control, a within-split Shuffle control, target_gene-grouped splits"
> カテゴリ名は `PARTIAL_EXTERNAL_REPLICATION` / `STRONG` / `PARTIAL_PARTIAL` 等で、原稿の "replication categories" に対応する。

**(b) 三つの転写学基盤モデル → 支持**
> "A three-architecture application to frozen representations from **Geneformer** (Theodoris et al. 2023), **scGPT** (Cui et al. 2024), and **UCE** (Rosen et al. 2023)"

**(c) 共通条件（unified conditions）→ 支持**
> "models, Geneformer, scGPT, and UCE, under **a single representation-agnostic protocol**"
> （要旨）"the baseline, each representation, and both controls are fitted as residuals on a magnitude-only anchor ... **Only the per-cell embedding-extraction step is model-specific.**"

**(d) 単独摂動のみ → 支持**
§3.2 External datasets and analysis units:
> "Two external **CRISPRi** Perturb-seq datasets are used (Replogle et al. 2022): Phase C uses the Replogle 2022 **RPE1 genome-wide** dataset and Phase D the Replogle 2022 **K562 genome-wide** dataset. ... All splits are constructed at the **target_gene** level, so **a single target gene** cannot appear in more than one of the train, validation, or test partitions"

→ 1 摂動 = 1 標的遺伝子の genome-wide 単独遺伝子スクリーンのみで、組合せ摂動・二重摂動の評価は本文・付録のいずれにも記載がない。

**(e) 加法ベースラインなし → 支持**
比較対象は §3.4–3.5 により (1) MAG-only アンカー（x_delta の 4 次元要約量）、(2) strong expression baseline（L2 正規化した発現デルタ `x_unit_delta`）、
(3) Gaussian random features（容量対照）、(4) 行置換 Shuffle（行同一性対照）の 4 種のみ。摂動効果を足し合わせる加法ベースラインは存在しない。
- **誤読注意**: §3.5 に "predicts the residual r = y - anchor(MAG) with an **additive** ResidualMLP branch" とあるが、
  これは MLP の出力をアンカー予測に**加算する残差構造**を指すものであり、摂動の加法モデルではない。
- そもそも単独摂動のみを扱うため、本研究の意味での加法ベースライン（単独効果の和）は適用対象が存在しない。

### 判定
**supported（4 点すべて確認）。原稿の書き換えは不要。**

### 精度向上の提案（任意）
厳密には、3 モデルのうち**事前登録されたアームは Geneformer のみ**で、scGPT と UCE は「protocol-preserving extensions」である:
> （要旨）"Applied to **Geneformer (the pre-registered arm)** and to **scGPT and UCE (protocol-preserving extensions)**"

原稿の「事前登録された判定カテゴリを 3 モデルに適用した」という記述自体は正しい（カテゴリが事前登録されており、それを 3 モデルに適用している）。
査読者に突かれうる点なので、一句添える選択肢を示す:

> The other applies pre-registered replication categories to three transcriptomic foundation models (one pre-registered arm plus two protocol-preserving extensions), but under unified conditions, ...

また、同論文の予測対象は転写産物プロファイルそのものではなく、**非標的対照に対する Anderson–Darling 統計量から導いた「応答の大きさ」の弱ラベル**である。
原稿はこの点について何も主張していないので訂正は不要だが、Supplementary Methods で先行研究との異同を述べる際に触れると差分が明確になる。

### 推奨する bib note の追記
```
note = {... 既存の記載 ...
        arXiv v2 (2026-12-04) の comment 欄には出版後に有効化される予定の
        DOI 10.1145/3863959.3873264 が記載されているが、2026-12-27 時点で
        Crossref に未登録（HTTP 404）＝会議録は未出版。}
```

---

## 未確認事項（まとめ）

1. `dacrema2019progress`: 出版社原文（ACM Digital Library の PDF）は **HTTP 403** で未取得。本文の確認は arXiv camera-ready 版（ACM 著作権ブロック・ISBN・DOI を含む）と Crossref 預託データによる。ACM 版との差異は未確認。
2. `weber2019guidelines`: 推奨の**項目番号**は未確認。本文に番号付けはなく、番号付き一覧は画像 Fig.1 のみで JATS 本文からは読めない。位置は節名 "Selection of methods" で特定するのが正確。
3. `ebrahim2014reanalyses`: JAMA 本体の全文は購読制のため未取得。該当数値は PubMed の構造化抄録（Results / Conclusions）で確認しており、推測は含まない。
4. `shoeibi2026prereg`: SAC '27 採択と予定 DOI は **arXiv の著者記載以外では未確認**（Crossref 404）。引用は arXiv プレプリントとして行うのが正しい。
5. `wang2026reliable`: 査読出版版は存在しない（bioRxiv API `published: NA`、v1 のみ）。引用はプレプリントとして行うのが正しい。

## ユーザーの判断が必要な事項

- `ebrahim2014reanalyses` の `pages` 修正（1024 → 1024--1032）は機械的な訂正なので、承認不要と考えるが、本監査では **bib の書き換えは行っていない**（commit もしていない）。適用の可否を指示されたい。
- `wang2026reliable` の限定句の追加（上記「推奨する原稿の修正文」）は、原稿本文の文言変更にあたるため適用していない。
