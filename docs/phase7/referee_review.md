# 査読報告書 — Retrospective Benchmark Audit 原稿

- 査読対象: `manuscript/manuscript.md`（825 行, 10,615 語）, `manuscript/figure_legends.md`,
  `manuscript/supplementary_methods.md`, `manuscript/supplementary_figure_legends.md`
- 査読日: 2026-12-27
- 立場: Nature Methods / Genome Biology クラスの査読者として、Reject / Major revision の根拠となりうる点を優先して指摘する。
- 本報告書の作成にあたり原稿ファイルおよび解析結果ファイルは一切変更していない。数値の検証は
  `results/` 以下の出力ファイルを読み取って行った（検証に使ったファイル名は各指摘に明記する）。

---

## §0 総合判定

**Major revision（大幅改訂）。Accept でも Minor でもなく、しかし Reject でもない。**

1. 研究設計（各原著の評価条件を保存したまま欠落ベースラインを追加する）と、分母・適用可能性・尺度の
   取り扱いの厳密さは、この分野の既存研究より明確に優れており、公開されれば参照価値が高い。
2. しかし本文の数値と根拠ファイルの対応に**実害のある誤り**が複数ある（§1-1 の GeneCompass「34×」は
   提案手法ではなく比較手法 GEARS との比、§1-2 の Fig 5c の範囲は 3-5 本のみを分母とするのに本文は
   「the papers' own methods」と一般化、§1-3 の「two orders of magnitude」は実際には約 24 倍）。
3. さらに、唯一の E3 厳格陽性（GenePert）が**著者自身の感度解析（gene-cluster bootstrap）では
   区間が 0 をまたぐ**のに「verdict is unchanged」とされており、主要結論の頑健性の提示が不十分である。
   これらは追加の大規模計算なしに修正可能であり、修正されれば採択に値する。

---

## §1 重大な問題（Major）

### M-1. 「No-Change が提案手法より良い」の 1 例が、提案手法ではなく比較手法との比較である（事実誤り）

**指摘。** Results 4 の M2 の第 2 事例で、退化評価遺伝子条件における No-Change の優位を
「7 of 8 evaluation packs」とし、その代表例として GeneCompass の 34 倍を挙げている。しかし
根拠ファイル `results/phase4/metric_audit/degenerate_de_nochange_evidence.tsv` の
`06_GeneCompass` ブロックには **`is_proposed=True` の行が存在しない**（行は GEARS,
AdditiveSingle, AdditiveRegression, NoChange, TrainMean のみ）。34 倍は
No-Change (0.001892) 対 **GEARS** (0.064269) の比であり、GeneCompass 本体ではない。
GeneCompass は Results 2 で「Could not run: 4/17 (GeneCompass, …)」と分類されており、
提案手法の予測値は存在しないはずである。11.3×（AIDO.Cell: 0.002813 対 0.031830）は正しい。

**該当箇所。**
> "In those conditions, **No-Change achieves a better MSE than the proposed method in 7 of 8 evaluation
> packs** (by 34× for GeneCompass, 11.3× for AIDO.Cell), and the original studies aggregated over them."
> （manuscript.md 293-295 行）

さらに「7 of 8」の分母も再現できない。上記ファイルで提案手法を含む pack は 01 CPA, 04 scGPT,
05 scFoundation, 07 AIDO.Cell, 13 biolord, 15 scGenePT, 16 SC-MAMBA2 の **7 本**であり、
GeneCompass を数に入れて初めて 8 になる（10 PertAdapt も提案手法行を持たない）。
つまり「8」は提案手法を持たない pack を 1 本含めることで成立している。

**推奨する対応。** (i) GeneCompass の 34× を削除するか、「GeneCompass 論文の評価パックにおける
比較手法 GEARS に対する比」と明記して別の文に分離する。(ii)「7 of 8」を提案手法が存在する
7 パック基準の「6 of 7」等に再集計し、分母の定義（提案手法の予測が存在するパック）を本文に書く。
(iii) 同じ検査を全ての「X of Y packs」表現に対して行う（§1-2 と共通の問題）。

---

### M-2. Fig 5c（ノイズ床）の数値範囲が 3-5 本の論文のみに基づくのに、分母が本文・凡例のどこにも書かれていない

**指摘。** Results 6 の中心的な数値「10-42×」「44.6-51.7×」「2.4-9.5%」「53× と 121×」は、
`results/phase4/noise_ceiling/ceiling_vs_methods_summary.tsv`（68 行）を集計すると、
`metric=mse_de` を持つのは **03 AttentionPert, 05 scFoundation, 07 AIDO.Cell の 3 本のみ**である
（相関側を含めても 04 scGPT, 16 SC-MAMBA2 を加えた 5 本）。実測値は次の通りで、本文の範囲は
再現できるが、いずれも n=3-4 の値域にすぎない。

| 本文の表現 | 実際の構成値 | 本数 |
|---|---|---|
| additive 10-42× | 19.6 (03), 41.7 (03), 10.5 (05/07), 18.4 (05/07) | 3 本 |
| "the papers' own methods ... (44.6-51.7×)" | 51.7 (AttentionPert), 44.8 (scFoundation), 44.6 (AIDO.Cell) | 3 本 |
| noise 2.4-9.5% | 0.0239-0.0949 | 同上 |

**該当箇所。**
> "The additive model's residual MSE sits 10–42× above the estimated noise floor, and measurement noise
> accounts for only 2.4–9.5% of it; the papers' own methods sit further away still (44.6–51.7×), as do the
> GEARS baselines they compare against (53× and 121×)."（582-583 行）

これは Results 1 の
> "so no rate in this paper is computed over \"the studies that worked\"."（105-106 行）

という太字の原則と正面から衝突する。本文・Fig 5 凡例・Abstract のいずれも「3 本」とは書いていない。
Abstract の "Cell-sampling error accounts for only 2.4–9.5% of the additive residual" は、
17 本の監査結果であるかのように読める位置に置かれている。

**推奨する対応。** 本文・凡例・Abstract のすべての該当箇所に「(3 studies: AttentionPert,
scFoundation, AIDO.Cell; MSE が共通条件で再集計できた論文)」を明記する。
"the papers' own methods" は "the three studies' own methods" に書き換える。
表 S9 への参照を本文に入れる（現在 Supplementary Table は本文から一度も参照されていない。§3-1 参照）。

---

### M-3. Fig 3d の論文別「順位逆転率」の一部は、その論文自身の手法を含まない比較から計算されている

**指摘。** `results/phase4/metric_audit/rank_changes.tsv.gz` の pack 別の手法集合を確認すると、
**09 scLong と 10 PertAdapt の pack に含まれる手法は {AdditiveRegression, AdditiveSingle,
NoChange, TrainMean} の 4 つのみ**で、論文自身の手法も原著の比較手法も含まれない。
06 GeneCompass も {AdditiveRegression, AdditiveSingle, GEARS, NoChange, TrainMean} で
GeneCompass 本体を含まない。そして本文が範囲の下端として挙げる「2.2% (10 PertAdapt)」は、
まさにこの提案手法不在の pack の値である（全スライス集計でも 0.023）。

**該当箇所。**
> "Comparing ranks under each paper's primary metric against ranks under other metrics and gene sets,
> 28,136 of 231,678 method pairs (12.1%) reverse. … the per-study rate is above zero in all 16 studies for
> which it is defined (2.2%–29.2%)."（275-280 行）
> （Fig 3d 凡例）"The rate is above zero in all 16 audited packs, from 29.2% (01 CPA) to 2.2% (10 PertAdapt)"

"each paper's primary metric" に対する手法対の順位という表現は、読者にその論文のベンチマークが
評価されていると理解させる。実際には 3 本（06, 09, 10）では加法ベースラインと参照モデルの
相互順位だけを測っている。M1（尺度によって順位が変わる）の主張自体は他の 13 本で十分支持されるが、
「all 16 studies」という網羅性の主張と範囲の下端はこの 3 本に依存している。

**推奨する対応。** pack ごとに「提案手法を含むか」「原著比較手法を何本含むか」の列を
Supplementary Table に追加し、本文の率を「提案手法を含む 13 本」と「参照モデルのみの 3 本」に分けて
報告する。範囲は提案手法を含む pack で示す。Fig 3d はバーに手法数を併記するか、
提案手法不在の pack をハッチングで区別する。

---

### M-4. 唯一の「主張が覆った」判定（E3 厳格 1/16）が、著者自身の感度解析では 0 をまたぐ

**指摘。** E3 厳格の唯一の陽性である GenePert について、追加解析（C2）の記述自体が、
その比較が gene-cluster bootstrap では有意でないことを認めている。にもかかわらず判定は
「unchanged」とされ、Abstract では "1 of 16" として提示される。

**該当箇所。**
> "Re-comparing on the corrected conditions, Additive-Regression still beats GenePert (3.459 vs 3.768;
> ΔRMSE −0.310 [−0.570, −0.084]), though the gene-cluster bootstrap interval crosses zero as it did
> before. GenePert's strict E3 verdict is unchanged."（401-404 行）

さらに Results 5 では、著者自身が ε スキルについて
> "**Clustering on combinations, all 14 variants still have an upper confidence bound below zero — but the
> intervals widen by up to 2.2×**, so the intervals reported in the earlier phase were correspondingly too
> narrow."（518-521 行）

と、非クラスタ区間が最大 2.2 倍狭すぎたことを明示している。だが **E1/E2/E3 の判定自体がクラスタ化
区間の下で再導出されたのかどうかは、本文にも Supplementary Methods S4 にも書かれていない。**
S4.2 は gene-cluster bootstrap を「1-2 split の場合の感度解析」として位置づけるのみである。
同一ベースライン・同一条件集合が 17 本にまたがって再利用される以上、
これは判定全体に関わる系統的な問題である。

**推奨する対応。** (i) 全 17 本について、主要判定を gene-cluster（および可能なら combination-cluster）
区間で再集計した表を Supplementary Table として追加し、「クラスタ化で判定が変わる論文」を列挙する
（新規学習は不要、既存の条件別予測からブートストラップを回すだけで済む）。
(ii) GenePert の E3 厳格は「点推定では逆転、gene-cluster 区間では差が明確でない」と本文・Abstract の
両方に明記する。(iii) それでも判定を維持するなら、事前登録計画のどの規則が
「gene-cluster は感度解析であり判定には用いない」と定めているかを引用する。

---

### M-5. 加法モデルの適用可能性が combo_seen2 にほぼ限定される事実と、Abstract の一般的な表現が乖離している

**指摘。** 原稿は適用可能性を「この節の中心的結果」と位置づけ、
> "The additive baselines could be added to at least one test condition in 17/17 studies, but to all test
> conditions in only 2/17 (CPA and SAMS-VAE)."（171-173 行）

と正直に書いている。この扱い自体は評価する。しかし問題が 3 点残る。

(a) **「17/17 で追加できた」は、再現不能な 5 本を含む。** 適用可能性は分割だけから判定できるが、
比較対象となる原著手法の予測が存在しない以上、5 本では比較は成立していない。
「could be added」は読者に 17 本で比較が行われたと誤読させる。

(b) **判定の背後にある条件数が本文に出てこない。** 本文で絶対数が示されるのは scGPT の
「14 of 116」のみで、GEARS は「9-15 conditions per split」（凡例のみ）。
`t1_variant_units_and_cluster_ci.tsv` では scGenePT 系 6 変種が各 14 条件、
`o3_ownsingle_phase4c_recomputed_ci.tsv` では Scouter が 4 条件である。
E1=7/17 という見出しの数値が 1 本あたり十数条件に依存していることは、本文から読み取れない。

(c) **Abstract の "no study's own method was better overall than both baselines" はスコープを欠く。**
実際には判定可能な 12 本（Additive-Single の場合、逆転 7 + 差なし 2 + 尺度依存 3）での話であり、
しかもその比較は原著が主たる主張を置いていない `combo_seen2` 上で行われている。

**推奨する対応。** (i) Abstract を
"Among the 12 studies that could be audited, no study's own method was better overall than both baselines
on the condition subset where they are applicable (predominantly `combo_seen2`)" のように
二重にスコープ付けする。(ii) Table S4a に「判定に用いた条件数」「subgroup」の列を追加し、
本文の E1/E2/E3 の提示箇所に条件数の範囲（例: 4-64 conditions per study）を併記する。
(iii) 171 行は "could be computed for at least one test condition" に改め、
「比較が成立したのは 12 本」を同じ段落に置く。

---

### M-6. 低ランク構造の記述: 「2 桁」は誤り、ノイズ補正の扱いが未記載、恒等式の独立性が読者に判定できない

**指摘 (a) — 数値の誤り。** 参加比 5.24 に対しサロゲートは 124-128 であり、比は約 **24 倍（1.4 桁）**
であって 2 桁ではない。未補正の 8.12 と比べても 15 倍である。

> "whereas sparse and unstructured surrogates have participation ratios of 124–128, two orders of
> magnitude higher."（537-538 行。Supplementary Figure 6 凡例にも同じ誤りがある）

**指摘 (b) — ノイズ補正スペクトルの負固有値が本文に書かれていない。**
`docs/phase6/lowrank_interpretation.md` §4.1 の脚注によれば、ノイズ補正後のスペクトルは
負の固有値を含み（総和比 3.2%）、それを 0 に切って正規化している。参加比 5.24、n90=18、
77.70%±0.15 はすべてこの処理の上に立つ。本文・Methods のどちらにも記載がない。

**指摘 (c) — 「検証した恒等式」が独立な検算なのか定義上の恒等式なのか、本文から判別できない。**
> "The two numbers are related by an identity we verified: 0.2230 (the exact share outside gene-additivity)
> × 0.5995 (the share of that component a rank-10 estimator actually recovers) = 0.1337."（553-555 行）

0.5995 を 0.1337/0.2230 として定義すれば恒等式は自明であり、検算にならない。
実際には `results/phase6/lowrank/lowrank_component_recovery.tsv` で R²_⊥ = 0.600 ± 0.046 が
部分空間ごとに独立に推定され、平行成分側も 0.7770 × 0.6376 = 0.4954 が
`svd_then_gene_additive_r2` と一致している（私はこれを確認した。著者の解析は正しい）。
**しかし原稿はこの独立な推定値も平行成分側の照合も示していないため、読者は循環論法と区別できない。**

**指摘 (d) — 部分空間の軸の一貫性。** 本文は
> "The gene-additive subspace is the column space of X, a rank-71 subspace of the 131-dimensional
> *combination* space … This is a subspace of combinations, not of expression vectors."（545-547 行）

と正しく明示しており、数式（E: 131×5,045, X: 131×73, 54.20% = 71/131）とも整合している。
この点は**問題ない**。ただし Fig 4d 凡例は "77.70% of ε lies in the gene-additive space" と軸の
限定を落とし、さらに "are a decomposition of the observed matrix, **not** a cross-validated score" と
書いているのに対し、本文の 77.70% は**ノイズ補正後**の値（未補正は 76.62%）である。
凡例と本文で量が入れ替わっている。

**推奨する対応。** (a) 「two orders of magnitude」を「about 20-fold」に修正（2 箇所）。
(b) 負固有値の切り捨てとその寄与（3.2%）を Methods に 1 文で記載し、
77.70%±0.15 の ± が何の分散か（5 反復か、交差半分割か）を明示する。
(c) R²_∥ = 0.638 と R²_⊥ = 0.600 を本文または Table S8 に示し、
「両成分の回収率は部分空間ごとに独立に推定され、平行成分側も 0.4954 を再現する」と 1 文足す。
(d) Fig 4d 凡例を "77.70% of the noise-corrected ‖ε‖² (76.62% observed)" に修正する。

---

### M-7. 「17 本」という単位が、単一実験であること以上に重複している（設計の独立性も 17 ではない）

**指摘。** 単一実験であることの開示は Abstract・Results 1・図凡例前文・Discussion に反復されており、
この点の扱いは誠実である（§5 で評価する）。しかし原稿が代わりに主張する
「17 benchmark designs applied to one experiment」も過大である。

- Fig 1c 凡例: "the most common version (the GEARS preprocessing) is shared by 9 of the 17 papers"
- Results 3: "In the GEARS-style simulation splits used by most of these studies this restricts it to the
  `combo_seen2` subgroup."（183-185 行）
- M4 の検査では 11/17 が GEARS 系の `if np.isnan(val): val = 0` を含む
  （`nan_to_zero_implementations.tsv` で論文別に確認。11 本で確かに >0）。

つまり前処理・分割・評価関数・NaN 処理のいずれも GEARS 系列に強く集中しており、
「17 の設計」は実質的に数種類の設計の変奏である。にもかかわらず、Discussion の説明評価表と
Table 2 の根拠列はすべて「/17」「/16」「/14」「/10」の論文カウントで書かれており、
メタ解析的な独立証拠の列挙として読める。

**推奨する対応。** 追加計算は不要。`docs/audit_registry.tsv` から
「論文 × 前処理 × 分割生成コード/版 × subgroup 定義 × 主要尺度 × 評価関数」のクロス表を
Supplementary Table として出し、**distinct (preprocessing, split-generator, primary metric) の組合せ数**を
本文に 1 つの数値として書く（おそらく 17 よりはるかに小さい）。
Results 1 の "17 benchmark designs" はその数に置き換えるか、
"17 published benchmarks built on a small number of shared evaluation pipelines" と書き換える。

---

### M-8. 「12 of the 17 studies で自己単独基準を計算した」が、主要判定の条件集合を含まない

**指摘。** ε スキルの参照点依存性に対する反論として「12 of the 17 studies」で
モデル自身の単独予測を基準とした採点を行ったと述べている。

> "We therefore also score each model against its *own* predicted single effects, wherever stored
> predictions allow — now in **12 of the 17 studies**; the remaining five either have no stored predictions
> or would require GPU re-inference of training-side singles, which we did not run."（481-484 行）

しかし `docs/phase6/nonadditive_units_sensitivity.md` 24 行および 327 行によれば、この 12 本のうち
7 本（02, 03, 04, 08, 13, 15, 16）は **`combo_seen0` 限定**で、
**`combo_seen2` 条件（本研究の主要判定が立っている条件集合）は GPU 再推論が必要で計算できていない。**
新規に計算できたのは 4 本（05, 07, 12, 14）で、しかも 05/07 は 10 条件、14 は 14 条件
（`o2_ownsingle_new_summary.tsv`）である。「12 of the 17」は、
反論として最も必要な部分がまさに欠けていることを隠してしまう。

**推奨する対応。** 「12 of the 17 studies（うち 7 本は `combo_seen0` のみ。
主要判定の条件集合である `combo_seen2` で (b) を計算できたのは scLAMBDA 1 本と
05/07/14 の計 4 本）」と書き換える。Fig 4c が scLAMBDA 1 本に依存していることは既に明記されており、
その限定を本文側にも揃える。

---

### M-9. ε スキル「14/14」の 14 変種のうち 6 変種は単一モデルの注釈違い・単一分割・14 条件であり、クラスタ化が実質的に作用していない

**指摘。** `t1_variant_units_and_cluster_ci.tsv` を見ると、14 変種のうち

- scGenePT 系 5 変種（GO BP / GO CC / GO MF / GO all / NCBI+UniProt）および "15 scgpt" は
  いずれも `n_splits=1, n_runs=1, n_rows=14, n_unique_conditions=14`。
  したがって **naive 区間とクラスタ区間が完全に一致している**（表で数値が同一）。
- 「最大 2.2 倍に広がる」のは複数分割・複数シードを持つ変種のみ。

原稿は "Behind those 14 variants there are 7 distinct algorithms" と開示しており、この点は良い。
しかし「クラスタ化しても 14/14 が 0 を下回る」という頑健性の主張については、
6 変種でクラスタ化が定義上作用していないことを書くべきである。

**該当箇所。**
> "**Clustering on combinations, all 14 variants still have an upper confidence bound below zero — but the
> intervals widen by up to 2.2×**"（518-520 行）

**推奨する対応。** 「6 変種（scGenePT の 5 注釈版と scGenePT 論文配布の scGPT チェックポイント）は
単一分割・14 条件であり、クラスタ化の対象となる反復がないため区間は変化しない」と注記する。
Fig 4b の青バーと灰バーが同一になっている変種を凡例で明示する。

---

### M-10. Abstract が証拠の範囲を超える語を複数含み、かつ 304 語で投稿規定を大きく超過している

**指摘。** Abstract は 304 語（Nature Methods の Article は約 150 語、Genome Biology でも
構造化で 350 語程度）。語数超過に加え、次の表現がスコープを欠く。

1. "no study's own method was better overall than both baselines" — 判定可能 12 本に限った話
   （→ M-5）。
2. "Non-additive effects are not small (median ‖ε‖₂/‖δ_A+δ_B‖₂ = 0.430)" — 本文では
   実際に採点される top-20 DE 遺伝子上では 0.259 に下がると書かれている（465-467 行）。
   Abstract は大きい方の数値のみを提示している。
3. "survive subtraction of the expected cell-sampling error in all 131 combinations" —
   本文では "This is a statement about a point estimate in every combination, not a per-combination
   significance test"（457-459 行）と限定されている。Abstract にこの限定がない。
4. "yet none of 14 audited method variants … predicts them better than assuming they are zero" —
   「0 と仮定する」の実体は Additive-Single であり、もう一つの加法ベースラインである
   Additive-Regression は ε スキル +0.145（区間 0 を除外）を得ている。
   「0 と仮定するより良く予測したものは無い」は、原稿自身の結果と緊張関係にある（→ Mo-1）。

**推奨する対応。** 150-200 語に圧縮し、上記 4 点にスコープ語（12 studies / on the scored gene set the
ratio falls to 0.259 / point estimates, not per-combination tests / relative to Additive-Single）を入れる。
圧縮の余地は十分にある（現 Abstract には "The results argue for better baselines, better-specified
evaluation and broader perturbation coverage." のような一般的勧告が含まれる）。

---

## §2 中程度の問題（Moderate）

### Mo-1. Additive-Regression は「ε を 0 と仮定するモデル」ではない — 用語が結論の解釈を歪めている

Additive-Regression は学習スコープ内の**多重摂動条件を含む全条件**に主効果を当てはめる。
原稿自身が Results 7 で
> "The improvement comes from **re-estimating main effects using the double-perturbation data** … absorption
> of the gene-additive part of ε into re-parameterised main effects."（618-623 行）

と述べており、Results 5 の低ランク解析では ε の 77.70% が遺伝子加法部分空間にあるとされている。
つまり Additive-Regression は ε の一部を主効果に吸収する推定量であって、「非加法性を 0 と置くモデル」
ではない。両者を一括して "the additive baselines" と呼ぶことで、
「加法ベースライン = ε を無視するモデル」という読み方が生まれ、
結論（「ε を予測できた手法は無い」）の意味が曖昧になる。
**対応:** Results 3 の定義段落に「Additive-Regression は学習スコープ内の多重摂動も使うため、
ε の遺伝子加法成分を主効果に吸収しうる。この意味で『非加法性を 0 と仮定するモデル』は
Additive-Single のみである」と 2 文加える。Abstract の該当表現も合わせる。

### Mo-2. 「evaluation pack」が一度も定義されていないのに、分母として 8 / 13 / 15 / 16 と使われる

本文に現れる pack の分母は "7 of 8 evaluation packs"（294 行）、"in our 15 evaluation packs"（331 行）、
"all 13 studies where they could be evaluated"（288 行）、Fig 3b 凡例 "all 13 packs"、
Fig 3d 凡例 "all 16 audited packs" と揺れる。Supplementary Methods にも pack の定義はない。
実際には `nochange_discrimination.tsv.gz` は 18 pack（14 GenePert が norman/wessels の 2 pack）、
`rank_changes.tsv.gz` は 17 pack を持つ。
**対応:** Supplementary Methods に「evaluation pack = 論文 × データセット × 評価条件一式」の定義を置き、
本文の各分母に pack 数と論文数の両方を書く（例: "13 studies / 14 packs"）。

### Mo-3. M2 の「ratios 0.981–1.015」は raw Pearson のみ・pooled subgroup・all genes・mean 集計のスライス値

`nochange_discrimination.tsv.gz` を再集計すると、`pearson_raw`（pooled, all genes, mean）の範囲は
0.9814-1.0158 で本文と一致するが、本文は "raw Pearson **and raw R²**" に対してこの範囲を与えている。
`r2_raw` を含めると同じスライスで 0.9607-1.0461 になり、subgroup 別・gene set 別を含めると
0.50-1.06 まで広がる（すなわち多くのスライスでは raw Pearson も識別できている）。
**対応:** 「raw Pearson, pooled subgroups, all genes, mean aggregation」とスライスを明示し、
raw R² の範囲は別に示す。Fig 3b 凡例の "the ratio is at least 0.98 in all 13 packs" も同様。

### Mo-4. M4（NaN→0 置換）の影響の大きさが一度も定量されていない

11/17 の実装に置換があること、置換の対象が参照モデルのみであること（107/107, 116/116）は
確認できた（`nan_to_zero_affected_methods.tsv` は NoChange/Ctrl のみを含む）。
しかし「この置換が原著のどの公表値をどれだけ動かしたか」は示されていない。
特に
> "GEARS's own Figure 2f normalises by the No-Perturb model, so the model supplying the denominator is the
> sole target of the substitution."（336-338 行）

は、GEARS の看板数値が置換の影響を受けると示唆する強い主張だが、置換を外した場合の
正規化 MSE が示されない。既存の条件別値から再集計するだけで計算できるはずである。
**対応:** 置換あり/なしで No-Perturb 分母を再計算した値を 1 組示すか、
「影響の向きは特定したが大きさは定量していない」と明記する。

### Mo-5. ノイズ「天井」の推定量が、予測誤差の上限として定義されていない

Fig 5c 右と Results 6 は、split-half 由来の信頼性（相関）を「ceiling」と呼び、
加法ベースラインが 91-97% に達するとする。しかし split-half 相関は
「同一条件の 2 つの半分推定値の一致」であり、予測値と全細胞推定値の一致の上限とは別の量である
（Spearman-Brown 補正の言及は S10.2 にあるが、どの推定量に適用した値が図に出ているかが不明）。
**対応:** Methods に ceiling の estimand を式で定義し、図のどの値が補正前/補正後かを明示する。

### Mo-6. バッチ・構築物変動「≤ 0.006」の単位と意味が不明

Results 6 と Supplementary Figure 9 の "Batch- and construct-level variation was below the detection
limit (≤ 0.006)" は、何の指標の 0.006 なのか（分散比か、相関差か、L2 比か）が書かれていない。
ノイズ床が過小であるという本研究の重要な留保の定量的根拠がこの 1 数値なので、定義は必須である。

### Mo-7. 事後探索の結果（陽性の遺伝子・組合せ）に帰無期待値が与えられていない

> "**76 of 5,045 genes — carrying 23.6% of the total ε energy — have a positive pooled R²**"（529-531 行）
> "22 of the 113 combinations have at least one variant positive"

は、同一データ上で 14 変種 × 5,045 遺伝子を走査した結果である。原稿は ε R² について
ε = 0 の合成データによる帰無較正を他所では徹底しているのに、この探索結果については
「偶然ならいくつ陽性になるか」を示していない。
**対応:** 既存の条件スワップ帰無（S9.3 に計算済みと記載）を同じ走査にかけ、
期待陽性数を併記する。新規計算は不要なはず。

### Mo-8. Results に解釈・主張が混在している

Results 内の太字文の多くは解釈である。例:
- "**these benchmarks are conducted on the gene set where additivity holds best.**"（467-468 行）
- "the quantity every non-additive method is built to predict is the least reliably measured one"（580-581 行）
- "Every published benchmark in this cohort therefore compares methods on the rising part of the curve."
- "**From the original results alone, it is therefore not possible to tell whether the proposed architecture
  contributes to predicting non-additive effects.**"（356-357 行）
- "**Applicability is the central result of this section**"（171 行）、"This is easy to misread."（617 行）

いずれも支持される解釈だが、Nature Methods の構成では Results は観察、含意は Discussion に置く。
**対応:** 上記の評価的な文を Discussion に移すか、Results では中立的な記述（"the ratio is 0.259 on the
top-20 DE genes"）にとどめる。

### Mo-9. 同一の留保・同一の帰無値が過剰に反復されている

- 「生物学的レプリケートが無い／天井は楽観的」: Abstract, Results 5, Results 6（2 回）,
  Methods, Fig 5 凡例, Supp Fig 9, Table 2 item 15 の計 8 箇所。
- 「ε=0 でも Additive-Regression は ε R² 0.56」: Results 5 制約 2, Results 7, Fig 6c 凡例,
  Supp Fig 7, Supp Fig 14 の計 5 箇所（しかも値が 0.56 / 0.58 / 0.583 と揺れる。§4 参照）。
- 「17 本 = 1 実験」: Abstract, Results 1（2 箇所）, 図凡例前文, Discussion。

留保を明示する姿勢は本研究の長所だが、この密度は本文を読みにくくし、
防御的な印象を与える。各留保は Results に 1 回、Discussion に 1 回、Methods に 1 回で足りる。

### Mo-10. Discussion の「7 つの説明」表が、Results で示していない強さの主張を含む

> "A uniform saturation of additive effects by about 20% — one scalar — reproduces as much of ε as any of
> the audited architectures"（666-668 行）

Results では、監査された 14 変種はすべて負のスキル、飽和モデルは +0.143 である。
すなわち「同じだけ再現する」ではなく「どれよりも良く再現する」が正しい。
また "The models' hypothesis space | **Consistent with the data, not isolated**" のように、
表の「判定」列には Results に対応する操作的定義がないものがある。
**対応:** 表の判定語を Results の事前登録基準に紐づけるか、
「これは著者の総合判断であり、事前登録した判定規則ではない」と注記する。

### Mo-11. 原著者への批判と読まれうる表現

全体として「誤りと分類しない」「判定できないと書く」という配慮は一貫しており（例:
"Definition not determinable … **Not classified as mis-specified.**"）、この点は高く評価する。
それでも次は非難と読まれうる。

1. > "The most striking case is that **GEARS's headline \"normalised MSE\" does not exist in the released
   > `cell-gears` package at all**"（314-316 行）
   直後に自己訂正（"The same ambiguity caught us."）が続くのは誠実だが、太字＋"at all" は告発調。
   「正規化の定義は図生成ノートブックにのみ存在し、公開された評価関数単体では公表値を再現できない」
   という事実記述で十分。
2. > "scored on the 20 genes that **deviate most from an additive prediction** — the gene set least
   > favourable to an additive model"（377-379 行）
   この遺伝子集合は「非加法性が大きい条件を見る」という当該図の目的そのものである可能性が高い。
   「当該図の目的に照らせば妥当な選択だが、一般的な劣位の証拠としては読めない」と補うべき。
3. > "CPA even ships runnable code for the linear variant without publishing its result."（355-356 行）
   "even ships" は意図の推測を含む。「実行可能な linear 版が公開コードに含まれるが、結果は未公表」で足りる。
4. > "and the original studies aggregated over them"（295-296 行）
   退化条件を含めて平均したことを指す事実記述だが、文脈上は過失の指摘に読める。
   「当時この条件の存在は報告されていない」と中立化できる。
5. > "The substitution therefore pins the floor of the comparison at \"zero correlation\", systematically and
   > in one direction."（334-336 行）
   影響の大きさ未定量のまま（Mo-4）この強度で書くのは避けるべき。

---

## §3 細かい指摘（Minor）

1. **Supplementary Table / Supplementary Figure への本文参照がゼロ。** `grep -c` の結果、
   manuscript.md 中に "Table S" / "Supplementary Table" / "Supplementary Fig" の出現は **0 回**。
   S1-S11（21 シート）と Supp Fig 1-18 が用意されているのに、本文から辿れない。査読者が数値の
   出所を確認できない最大の実務的障害である。全ての主要数値に表番号を付すこと。
2. **Table 1 が存在しないのに Table 2 がある。** 本文で番号付きの表は
   "**Table 2 | Recommended reporting …**"（691 行）のみ。Results 3 の三事象表、
   Results 4 の加法ベースライン分類表、Discussion の説明評価表・研究デザイン比較表はいずれも無番号。
   番号を振り直す。
3. **冒頭の著者・所属・連絡先が未記入**（"[AUTHORS — to be completed]"）。投稿前に必須。
4. **cos の負割合が 72.5%（本文）と 73%（Fig 4a 凡例）** で揺れる。どちらかに統一。
5. **相関天井の下端が 91%（本文 596 行）と 92%（Fig 5c 凡例）** で揺れる。実測は 0.9132-0.9242 なので
   「91-92%」と書くのが正確。
6. **GenePert の RMSE 単位が混在。** "3.73 versus 4.16"、"7.009 → 6.927" と
   "+0.320 × 10⁻² RMSE" が同じ節に併存する。スケール（×10⁻² か否か）を統一するか単位を明記する。
7. **"(90/254/32 on the diagonal)"（205-206 行）** の 3 数値が何の分類かを本文で説明していない
   （combo_seen2/seen1/seen0 と推測される）。
8. **"the 17 studies use 8 distinct preprocessing variants … reducible to 7 distinct contents (10 files and
   8 contents including data prepared for comparator methods)"（122-124 行）** は括弧内が解読困難。
   表に落とすこと。
9. **"187 cells" = 11 × 17** だが、項目は論文ごとに適用可否が異なる（非線形性除去は 16 本に適用）。
   「187 cells のうち適用対象は N」と書くべき。
10. **ε=0 帰無の値が 0.56 / 0.58 / 0.583 と 3 通り。** 本文 Results 5 は "0.56 … and of 0.415 on average,
    0.583 at most across 21 runs"、Results 7 は "0.56"、S11.5 は "up to 0.58"。定義（単一シミュレーション値か
    21 反復の最大値か）を分けて書く。
11. **"ratios 0.11–0.66"（305 行）と Supp Fig 2 の "0.11–0.66"** は一致しているが、
    どのスライスかが本文にない（Mo-3 と同じ問題）。
12. **"Wessels2023" のアクセッションが Data availability に無い**（"Replogle2020 (GEO GSM4367984) and
    Wessels2023" と、Wessels だけ識別子なし）。
13. **"two further experiments … appear in this work only as additional analyses"** と書きながら、
    Results 2 では GenePert の結論が "not reproduced on Wessels2023" として判定に使われている。
    「追加解析」と「判定材料」の線引きを 1 文で明示すること。
14. **Fig 2c 凡例の "04 scGPT reaches 12%"** は本文・Supp Fig 18 の 12.1% と桁が揃っていない。
15. **用語 "No-Perturb" と "No-Change" と "Ctrl"** が混在する（S3.6 では No-Change と Train Mean のみ定義）。
    No-Perturb/Ctrl も定義すること。
16. **タイトル "Beyond Model Complexity"** は、単一実験・`combo_seen2` 限定という本研究のスコープに対して
    広すぎる。"A retrospective benchmark audit of 17 combinatorial perturbation-prediction studies" のように
    設計を前面に出す方が、本文の慎重さと整合する。

---

## §4 数値・分母の不整合の一覧

| # | 量 | 箇所 A（値・分母） | 箇所 B（値・分母） | 根拠ファイルでの実測 | 判定 |
|---|---|---|---|---|---|
| 1 | 退化条件で No-Change が勝つ比 | 本文 294-295: "34× for GeneCompass"（提案手法との比として） | — | `degenerate_de_nochange_evidence.tsv`: 06 pack に提案手法行なし。34× は NoChange 対 **GEARS** | **誤り（M-1）** |
| 2 | 同上の分母 | 本文: "7 of 8 evaluation packs" | — | 提案手法を含む pack は 7（CPA, scGPT, scFoundation, AIDO.Cell, biolord, scGenePT, SC-MAMBA2） | **分母に提案手法不在 pack を混入（M-1）** |
| 3 | ノイズ床比・ノイズ寄与率 | 本文 582-583 / Abstract 28-30: 10-42×, 44.6-51.7×, 2.4-9.5%（分母表記なし） | Fig 5c 凡例: 同値、分母表記なし | `ceiling_vs_methods_summary.tsv`: mse_de を持つのは 3 本のみ | **分母未記載（M-2）** |
| 4 | 論文別順位逆転率 | 本文 279: "above zero in all 16 studies (2.2%–29.2%)" | Fig 3d 凡例: "2.2% (10 PertAdapt)" | `rank_changes.tsv.gz`: 09/10 pack は提案手法も比較手法も含まない（4 参照モデルのみ）、06 も提案手法なし | **分母の意味が異なる（M-3）** |
| 5 | 参加比の比較 | 本文 537-538・Supp Fig 6: "two orders of magnitude higher" | — | 124/5.24 = 23.7 倍（≈1.4 桁） | **誤り（M-6a）** |
| 6 | 遺伝子加法部分空間の share | 本文 548: 77.70%（**ノイズ補正後**、未補正 76.62%） | Fig 4d 凡例: "77.70% … a decomposition of the **observed** matrix" | `lowrank_*`: 補正後 0.7770 / 観測 0.7662 | **凡例が量を取り違え（M-6d）** |
| 7 | 自己単独基準の本数 | 本文 481-483: "12 of the 17 studies" | — | `nonadditive_units_sensitivity.md` 24/327 行: うち 7 本は `combo_seen0` 限定、`combo_seen2` は未計算 | **分母が主要条件集合を含まない（M-8）** |
| 8 | M2 の比の範囲 | 本文 288-289: "raw Pearson **and raw R²** … (ratios 0.981–1.015)" | Fig 3b 凡例: "at least 0.98 in all 13 packs" | `nochange_discrimination.tsv.gz`: pearson_raw のみ 0.9814-1.0158、r2_raw を含めると 0.9607-1.0461 | **スライス未記載（Mo-3）** |
| 9 | "13" の単位 | 本文 288: "13 studies" / 228: "13 studies for which claim-level tables could be built" | Fig 3b 凡例・Supp Fig 2: "13 packs" | 提案手法を持つ pack は 14（GenePert が 2 pack）、論文は 13 | **studies / packs の混用（Mo-2）** |
| 10 | 相関天井到達率（全遺伝子） | 本文 596: "91–97%" | Fig 5c 凡例: "92% over all genes" | 実測 0.9132-0.9242 | 軽微（丸め） |
| 11 | cos 負割合 | 本文 463: 72.5% | Fig 4a 凡例: 73% | — | 軽微（丸め） |
| 12 | ε=0 帰無の ε R² | 本文 Results 5: 0.56 / 0.415 平均 / 0.583 最大 | S11.5: "up to 0.58"、Fig 6c 凡例: 0.56 | — | **定義の書き分け不足（Minor 10）** |
| 13 | 「どの分母も『動いた論文』で計算していない」 | Results 1 105-106 行の太字原則 | 本文内の 13/16/8/15/5 本分母の多用 | — | **原則と実態の齟齬（M-2/M-3 の根）** |
| 14 | E3 厳格 1/16 の頑健性 | Abstract 24-25: "1 of 16" | 本文 401-404: gene-cluster 区間は 0 をまたぐ | — | **頑健性の未開示（M-4）** |
| 15 | 加法ベースラインの追加可否 | 本文 171-172: "could be added to at least one test condition in 17/17 studies" | Results 2: 5 本は実行不能で比較不成立 | — | **「追加できた」の意味の拡張（M-5a）** |
| 16 | 表番号 | Discussion: "Table 2" | Table 1 が存在しない | — | **番号欠落（Minor 2）** |

---

## §5 この原稿の強み（公平に書く）

1. **研究設計そのものが正当で、先行研究との関係を自分から限定している。** 統一ベンチマークと監査が
   別の問いに答えるという整理（Results 1、Discussion の 6 デザイン比較表）は正確であり、
   "**We make no claim of novelty for the design or the name**" と Ferrari Dacrema et al. を
   自ら先行例として挙げる姿勢は、この種の論文では稀なほど誠実である。
   「retrospective benchmark audit」の文献検索結果も否定的結果として提示されている。
2. **適用可能性（coverage）と性能を分離したことが、本研究最大の知的貢献である。**
   「加法ベースラインが勝った」（E1 7/17, 10/17）と「主張が覆った」（E3 厳格 0/16, 1/16）の差が
   coverage に帰属するという整理は、この分野の既存の批判的研究が達していない水準にある。
   E3 を strict/broad に分け、broad を「論文全体の主張が覆った」と決して呼ばないという規律も良い。
3. **自分の側の誤りを retract し、優越値を残している。** GEARS 正規化 MSE に関する自己訂正
   （"**The same ambiguity caught us.**" 320 行）、scGPT 検証の segfault による検証漏れ（S6.3）、
   区間が狭すぎたことの訂正（518-521 行）はいずれも、査読者が信頼度を上げる材料である。
4. **加法ベースラインが負ける条件を能動的に探し、見つけて報告している。** scLAMBDA の
   Wasserstein-2（13.26 対 16.84-16.89）、GenePert の RMSE、効果量比（1.08-1.37 対 0.81-0.99）、
   そして biolord の GO 特徴量アブレーションを "**This is a result in the original study's favour, and we
   report it as such.**" と明示したことは、公平性の実証として機能している。
5. **「同等性を主張しない」規律が全体で守られている。** 区間が 0 を含む場合を一貫して
   "no clear difference" と呼び、TOST の事前マージンが無いことを明示している。
   Additive-Single と Additive-Regression を最後まで別手法として報告し、
   "we never report whichever did better on test as \"the additive model\"" を実際に守っている。
6. **否定的結果・未実施事項の明示。** "We did not extrapolate …"、"we did not build a tensor-regression
   or low-rank prediction model"、"recommendation we could not verify, and is marked as such"（item 15）は、
   チェックリスト論文にありがちな水増しを避けている。
7. **低ランク性と予測可能性の分離**（in-sample 0.833 対 out-of-sample +0.00164、約 1/500）は、
   この分野で繰り返される「ε は低ランクだから学習できる」という推論に対する、簡潔で強い反証である。
8. **生成 AI の使用と検証手順の開示**（Methods 末尾、S13）は現行の投稿規定を先取りしており、
   検証で見つかった自分側の誤りまで列挙している点が良い。

---

## §6 追加計算なしで対応できる項目 / 追加計算が必要な項目

### A. 追加計算ゼロ（本文・凡例・補足の記述修正のみ）

| 指摘 | 対応 |
|---|---|
| M-1 | GeneCompass 34× の削除または「比較手法 GEARS に対する比」への書き換え、"7 of 8" の分母修正 |
| M-2 | 全該当箇所に「3 studies（名前列挙）」を明記、"the papers' own methods" の書き換え |
| M-3 | pack に含まれる手法の開示、率を「提案手法を含む 13 本」と分離 |
| M-5a,c | "could be added" → "could be computed"、Abstract のスコープ二重化 |
| M-6a | "two orders of magnitude" → "about 20-fold"（本文・Supp Fig 6） |
| M-6b,c | 負固有値 3.2% の切り捨てを Methods に記載、R²_∥=0.638 / R²_⊥=0.600 を併記（既存ファイルに値あり） |
| M-6d | Fig 4d 凡例をノイズ補正後と明記 |
| M-7 | `docs/audit_registry.tsv` からクロス表を作り distinct design 数を提示 |
| M-8 | 「12 of 17」に condition subset の内訳を付記 |
| M-9 | 単一分割 6 変種でクラスタ化が作用しないことを注記 |
| M-10 | Abstract を 150-200 語に圧縮しスコープ語を挿入 |
| Mo-1, Mo-2, Mo-5, Mo-6, Mo-8, Mo-9, Mo-10, Mo-11 | 定義の追記・移動・表現の中立化 |
| Minor 1-16 | 表番号、Supplementary への参照付与、単位統一、丸め統一、著者情報 |

### B. 既存の中間生成物から再集計すれば足りる（GPU 不要、CPU 数時間以内と見込まれる）

| 指摘 | 必要な再計算 |
|---|---|
| **M-4（最優先）** | 全 17 本の主要判定を gene-cluster（および可能なら combination-cluster）ブートストラップで再集計し、判定が変わる論文の一覧表を作る。既存の条件別・遺伝子別予測値が `/data/rba/runs/` と `results/phase4,5,6` に揃っているので、新規学習・新規推論は不要。 |
| M-5b | Table S4a に「判定に使った条件数」「subgroup」列を追加（`t04b_applicability_per_paper.tsv` と各 pack の条件リストから機械的に生成可能）。 |
| Mo-3 | No-Change 識別比を「指標 × subgroup × gene set × 集計」ごとに分けて範囲を再提示（`nochange_discrimination.tsv.gz` の再集計のみ）。 |
| Mo-4 | NaN→0 置換あり/なしでの GEARS 正規化 MSE の再計算（条件別 Pearson-delta は保存済み）。 |
| Mo-7 | 既計算の condition-swap 帰無を遺伝子別・組合せ別走査に適用し、陽性数の期待値を併記。 |
| M-1 の波及 | "X of Y packs" 型の全表現について、提案手法の予測が存在する pack を分母とした値に再集計。 |

### C. 追加計算が必要だが、本研究の方針（新規大規模計算を行わない）では実施しない／しなくてよいもの

| 項目 | 計算せずに答える形 |
|---|---|
| 02/03/04/08/13/15/16 の `combo_seen2` における「モデル自身の単独予測」基準（GPU 再推論が必要） | 実施しない。代わりに M-8 の通り「12 of 17 のうち主要条件集合で計算できたのは 4 本」と限定を明記し、scLAMBDA 1 本での一致（−0.166 対 −0.197）を唯一の直接証拠として提示する。 |
| 再現不能 5 本（GeneCompass, scLong, PertAdapt, TxPert, SC-MAMBA2）の比較 | 実施しない。ただし「これら 5 本については加法比較は成立していない」という事実を、17 分母を使う全ての箇所に 1 回ずつ明記する。 |
| 独立な生物学的レプリケートによる信頼性 | 本データには存在しない。Table 2 item 15 で「未検証」と明示する現行の扱いは妥当。さらに Abstract と Results 6 で「床は下限、残差は上限」という向きを 1 文で統一して書く。 |
| 別実験（第 2 の多重摂動データセット）での追試 | 本研究の範囲外。Discussion に「17 本という数は設計の数であり、独立検証の数ではない。別実験での追試が次の必須ステップである」と限界として明記する（現行の記述を 1 文強化するだけでよい）。 |
| 交互作用を学習できるのに必要な組合せ数の外挿 | 実施しない方針が既に明示されており（"We did not extrapolate …"）、妥当。シミュレーションの 1,000-3,000 組合せという値を「必要条件の目安であって予測ではない」と限定すれば足りる。 |

---

## 付記: 査読者として最も重要と考える 3 点

1. **M-4** — 唯一の E3 厳格陽性が自分の感度解析で 0 をまたぐ。全判定のクラスタ化区間による再集計が、
   本改訂で最も重要な作業である。
2. **M-1 / M-2 / M-3** — 「分母を動いた論文で計算しない」という本研究の看板原則が、
   3 箇所で実際には守られていない。しかもそのうち 1 箇所は提案手法ではなく比較手法の値を
   提案手法の値として報告している。修正は容易だが、修正しなければ論文全体の信頼性を損なう。
3. **M-5 / M-7** — 「17 本」「17/17」という提示は、単一実験であること（開示済み）に加えて、
   設計の重複（9/17 が同一前処理、大半が GEARS 系分割と評価関数）と判定条件数の小ささによって
   さらに割り引かれる。この二重の割引を Abstract と Results 1 に書き込むことが、
   本研究の主張を査読に耐えるものにする。
