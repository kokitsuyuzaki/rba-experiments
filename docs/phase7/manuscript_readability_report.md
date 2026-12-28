# Phase 7g: 原稿の可読性・組版・用語の全面改稿

- 作業日: 2026-12-28
- 直前のコミット: `ac7db0f`（Phase 7f）
- 対象: `manuscript/manuscript.md`, `manuscript/manuscript_jp.md`, `manuscript/figure_legends.md`,
  `manuscript/figure_legends_jp.md`, `scripts/phase7/build_manuscript.sh`,
  `scripts/phase7/build_supplementary_figures.py`
- 指示: ユーザーから渡された「AI生成論文のアンチパターンを避けるための執筆・改稿指示」および
  冒頭の個別指摘（全体 / タイトル / Abstract / 背景 / 結果）

**研究結果・数値・科学的結論は一切変更していない。** 変更したのは、文章の構成・表現、記号の組版、
内部用語の言い換え、強調（太字）の整理である。数値の同一性は §5 の照合で確認した。

---

## 0. 指摘事項への対応一覧

| # | 指摘 | 対応 | 節 |
|:--|:--|:--|:--|
| 全体 1 | LaTeX の組版が動作していない | 下付き・ノルム・数式をすべて LaTeX 数式に変換。Typst が数式として組版 | §2 |
| 全体 2 | 文章が長すぎる。Genome Biology の規定を確認 | 冗長箇所を削除（§1, §6）。英語版 34 → 33 ページ。規定は再取得できず | §1, §6 |
| 全体 3 | 太字の強調が初見の読者に意味不明 | 文全体の太字をほぼ全廃。残したのは段落見出しと表題のみ | §3 |
| 全体 4 | 一部文字サイズがおかしい | 原因はコードスパンと Unicode 上下付き。両方を除去 | §2 |
| タイトル | 「モデルの複雑さを超えて」を削除 | 日英とも削除 | §1 |
| Abstract 1 | 読むのにストレス、数字の羅列、専門用語過多 | 全面書き直し。問いから始める構成に。250 語 | §1 |
| Abstract 2 | 「7 件と 10 件」の言い方が分からない | 「17 件のうち、測定された和が 7 件、推定し直した和が 10 件」と明示 | §1 |
| Abstract 3 | ε、リッジ、飽和、`combo_seen2`、総合判定、監査可能、被覆 | すべて平易な言い換えに置換 | §1, §4 |
| 背景 1 | 「3 つの要素」「集合」が分からない | 削除し、「どのデータ、どの競合手法、どの精度尺度」と具体化 | §1 |
| 背景 2 | RBA が新しくないという説明が長すぎる | 1 文に圧縮し、推薦システムの先行研究を引用 | §1 |
| 背景 3 | リズムが悪い | 最小限の背景 → 問題 → 本研究、の順に再構成 | §1 |
| 結果 1 | 監査の設計はマテメソに書くべき | 設計・コホート構成・選定基準を Methods へ移動 | §1 |
| 結果 2 | Norman2019 の話が長すぎる | 段落を圧縮。前処理ファイルの内訳は補足へ | §1 |
| 結果 3 | 図 1 に至るまでが長すぎる | Results 冒頭から Figure 1 までを 608 語 → 458 語に短縮 | §1 |
| 結果 4 | if 文・プログラム名・ファイル名を書くな | 本文から全廃（§4 に対応表） | §4 |

---

## 1. 構成と文章の変更

### タイトル

- 英語: `Beyond Model Complexity: A Retrospective Benchmark Audit of Combinatorial Genetic
  Perturbation Prediction` → **`A Retrospective Benchmark Audit of Combinatorial Genetic
  Perturbation Prediction`**
- 日本語: 「モデルの複雑さを超えて：多重遺伝子摂動予測の後ろ向きベンチマーク監査」
  → **「多重遺伝子摂動予測の後ろ向きベンチマーク監査」**

### Abstract（全面書き直し、250 語、上限 250）

旧版は Results に 10 個以上の数値と ε・`combo_seen2`・「総合判定」・「被覆」を含んでいた。
新版は次の構成とした。

1. 問い:「2 つの遺伝子を同時に操作したとき、細胞の遺伝子発現はどう変わるか」
2. 最も単純な予測＝単独効果の和。大半のベンチマークがそれを入れていない
3. それを入れ直したとき結論がどこまで維持されるか（本研究の問い）
4. 17 件、各研究のベンチマークを再構築、2 つの加法予測を追加、5 件は再構築できず分母に算入
5. 17 件中 7 件と 10 件（**同じ 17 件に対する 2 つの予測**であることを明示）
6. 個別の主張は 16 件中 0 件と 1 件しか崩れない。その理由（単独効果が未測定の条件に関する主張のため）
7. 14 の手法版のいずれもずれを予測しない。ずれは単独効果の和の中央値 43%

語数: `wc -w`（装飾記号を除去後）で **250**。em ダッシュ 4 個を語として数えた保守的な値であり、
実質は 246 語。

### Background

旧版 6 段落 → 新版 5 段落。削除・圧縮したもの:

- 「ベンチマークの主張は 3 つの構成要素（手法・比較対象の集合・評価設計）をもつ」の段落 →
  「その論文が選んだデータ、競合手法、精度尺度」と具体的に言い換え、段落ごと削除
- 「**The design is not new.**」から始まる段落（9 行）→ 推薦システムの再検証に着想を得たという
  1 文に圧縮し、引用 `@dacrema2019progress` を保持
- 「**That work is the starting point of this study, not a reason to abandon the question.**」
  → 削除（読者が「問いを放棄するかどうか」の議論を知らないため唐突）
- 事前設定の解析計画の詳細（5 行）→ Methods へ移動。背景には「事前に書き下した基準のもとで」の一文のみ

追加したもの: 第 2 段落「予測が興味深いのは答えが自明でない場合に限られる。自明な答えとは、
2 つの遺伝子が独立に作用し、変化が和になるというものである」。加法予測が本稿の中心であることを、
読者が Results に入る前に理解できるようにした。

### Results

節の見出しを平易なものに変更し、設計の記述を Methods へ移した。

| 旧 | 新 |
|:--|:--|
| 1. A retrospective benchmark audit of 17 studies | 1. Seventeen benchmarks, one experiment |
| 2. Reproducibility of published benchmarks | 2. What reproduced, and what did not |
| 3. Impact of introducing additive baselines | 3. Adding the two additive predictions |
| 4. Limitations of evaluation metrics and ablation designs | 4. What the accuracy measures can and cannot detect |
| 5. Magnitude and predictability of non-additive effects | 5. How large the departure from additivity is, and whether anything predicts it |
| 6. Measurement noise and achievable prediction accuracy | 6. How much of the remaining error measurement noise can explain |
| 7. Learning curves and the importance of perturbation coverage | 7. How much the amount and the arrangement of training data matter |

Methods へ移動したもの:

- **監査の設計** (i)–(v) の列挙（旧 Results 1）→ Methods「Audit design」
- **コホート**の 2 層構成と 17 件の引用（旧 Results 1）→ Methods「Study selection」
- 前処理ファイルの内訳（8 バリアント / 7 内容 / 10 ファイル）→ 補足表の参照のみに
- 分割ラベルと観測単独のクロス集計（90 / 254 / 32、train のみで 26 件）→ 1 文に圧縮

M1〜M5 というラベルは廃止した（内部的な符丁であり、読者には対応物がない）。5 つの現象は
Results 4 冒頭の 1 文で列挙し、以降は内容を述べた段落見出しで区別する。

### Discussion / Conclusions

- 「なぜ現在のモデルは加法ベースラインを上回らないのか」: 7 つの説明を「退けられる 3 つ ＋
  分離できない 1 つ ＋ 支持される 3 つ」に整理し、Table 3 の前に散文で述べる形にした
- Conclusions: 記号と数値の羅列を減らし、節単独で読めるようにした
- 「推奨」節の前置きから、項目 4 と 9 を先取りして説明していた 3 行を削除（Table 4 に同じ内容がある）

---

## 2. 組版（LaTeX / 数式 / 文字サイズ）

### 原因

1. Markdown の `σ²_{c,g}`、`δ_A+δ_B`、`Var_{g∈S}[d_c]` は数式として扱われず、
   **波括弧とアンダースコアがそのまま印字されていた**（旧 PDF 29 ページで確認）。
2. `‖ε‖₂`、`R²_∥`、`−Σλ⁻` などは Unicode の上下付き文字であり、本文フォントの中で
   サイズと基線が揃わない。これが「一部文字サイズがおかしい」の正体である。
3. `` `combo_seen2` `` 等のコードスパンは等幅フォントで組まれ、本文より大きく見える。

### 対応

すべてを LaTeX 数式（`$...$` / `$$...$$`）に変換した。pandoc は `tex_math_dollars` を有効にして
おり、Typst の数式として組版される。例:

| 旧（印字されていたもの） | 新 |
|:--|:--|
| `ε_AB = μ_AB − μ_A − μ_B + μ_0` | `$$\varepsilon_{AB} = \mu_{AB} - \mu_A - \mu_B + \mu_0$$`（独立数式） |
| `‖ε‖₂/‖δ_A+δ_B‖₂` | `$\lVert \varepsilon \rVert_2 / \lVert \delta_A + \delta_B \rVert_2$` |
| `σ²_{c,g} = E[(a_{c,g} − b_{c,g})²]/4` | 文章で定義し、記号は `$\sigma^2_{c,g}$` |
| `ρ_max(c,S) = √( max(0, (Var_{g∈S}[d_c] − …) / …) )` | 下記の独立数式 |

ノイズ上限の式は、`\mathrm{Var}` を使うと Typst 側で `upright(V a r)` となり字間が開くため、
分子・分母を言葉で定義した記号 $V_c$, $N_c$ に置き換えた。これは同時に、指示にある
「各項の意味を言葉で説明する」への対応でもある。

```
$$\rho_{\max}(c,S) \;=\; \sqrt{\max\!\left(0,\; \frac{V_c - N_c}{V_c}\right)} .$$
```

Results 5 の冒頭では、$\mu_{AB}$, $\mu_A$, $\mu_0$, $\delta_A$, $\varepsilon_{AB}$,
$\lVert \cdot \rVert_2$ のすべてについて、何を表すベクトルか、各成分が何かを文章で定義してから
式を出す形に改めた。

### 検証

- 英語版 PDF の抽出テキストに `_{`、`σ²`、`‖` の生テキストは **0 件**（`‖` は数式として
  12 箇所に組版されている）。
- 日本語版も同じく 0 件。豆腐（`□`）0 件。

### 表の改ページ

`#show figure: set block(breakable: true)` を維持した。表を分割不可にすると Table 4（continued）が
1 ページに収まらず、Phase 7e で修正した**重ね印字が再発する**ことを実際に確認したため、元に戻した。
pandoc は `table.header` を出力しているので、改ページ後の続きにも列見出しが付く（PDF 5–6 ページの
Table 1、24–25 ページの Table 4 続きで確認）。この経緯はビルドスクリプトのコメントに記録した。

---

## 3. 太字の整理

表外で 6 語を超える太字は、**改稿前 83 箇所、改稿後 28 箇所**。残っているものはすべて
**段落の走り込み見出し**（`**Where the original methods do win.**` のような、その段落の主題を示すもの）
と**表のタイトル**であり、強調のために太字にした文は次を含めすべて解除した。

- `**That work is the starting point of this study, not a reason to abandon the question.**`（削除）
- `**The design is not new.**`（削除、1 文に圧縮）
- `**The two strata were selected by different criteria…**`（Methods へ移動、太字解除）
- `**all 17 studies use Norman2019 …**`、`**no triple-or-higher perturbation anywhere**`（太字解除）
- `**Every one of those movements is in the direction that weakens the additive baselines…**`（太字解除）
- `**77.70% ± 0.15 … lies inside and 22.30% ± 0.15 outside**`（太字解除）
- `**That review is not peer review …**`（太字解除。文言は維持）
- `**We make no claim of novelty for the design or the name**`（太字解除）
- `**No extrapolation beyond the measured range was performed.**`（太字解除）

---

## 4. 内部用語・コード識別子の言い換え

本文・図表・補足図凡例から、解析上の符丁とファイル名・関数名・コード片を全廃した。

| 旧（本文に書かれていたもの） | 新 |
|:--|:--|
| `combo_seen2` | both-singles-observed conditions / 両単独観測済み条件（初出で定義） |
| `combo_seen1`, `seen1` | 単独が 1 つだけ観測されている条件 |
| `combo_seen0`, `seen0` | どちらの単独も観測されていない条件 |
| `unseen_single` | 単独摂動が未観測の条件 |
| `rank_genes_groups_cov_all[:20]` / `top_non_dropout_de_20` | 「全細胞にわたる差次発現で順位づけたリスト」/「発現がほとんどゼロの遺伝子を先に除くリスト」 |
| `if np.isnan(val): val = 0` | 「計算できない相関を平均を取る前にゼロで置き換える」 |
| `gears/inference.py`、18 箇所、`if m == 'pearson'` 分岐 | 「相関尺度に対してのみ行われ、二乗誤差に対しては行われない」 |
| `DataSplitter` | 「分割を生成するコード」 |
| `mse_top20_de_non_dropout`、`mse_de` | 「二乗誤差の比」「絶対的な平均どうしの比較」 |
| `interaction=True` | 「相互作用項のオプション」 |
| GEARS / scGPT 等の手法名 | **そのまま維持**（実在の手法名であり符丁ではない） |
| M1〜M5 | 廃止。内容を述べた段落見出しに置換 |
| E1 / E2 / E3 strict / E3 broad | **維持**。Table 1 とその直前で定義しており、図 2d の凡例とも一致する |

同じ置換を `manuscript/supplementary_figure_legends.md` にも適用した。このファイルは
`scripts/phase7/build_supplementary_figures.py` が生成するため、**スクリプト側のキャプション文字列を
修正**し、`supplementary_figures.pdf`（Additional file 2）を再生成した。

`manuscript/supplementary_methods.md`（Additional file 1）は実装の詳細を記述する文書であり、
コード識別子はそこでは必要な情報であるため、変更していない。

---

## 5. 数値・科学的結論の不変性

| 検査 | 結果 |
|:--|:--|
| 英語版に現れる数値のうち、改稿で**新たに現れたもの** | 1 種（`43` = 0.430 を百分率で言い換えたもの） |
| 改稿で**消えた数値** | 10 種（内訳は下記） |
| 英語版に現れて日本語版に現れない数値 | **0 種** |
| 日本語版に現れて英語版に現れない数値 | **0 種** |
| 引用キーの集合（英語版 vs 日本語版） | 完全一致、差分なし |
| 見出し数 | 英 22 / 日 22 |
| 表の行数 | 英 51 / 日 51 |
| 図のマーカー | 英 6 / 日 6 |
| `pytest -q tests/` | **141 passed** |

消えた 10 種の数値は、段落を圧縮した際に落ちた副次的な集計値である。内訳と、同じ値が残っている場所:

| 消えた値 | もとの文脈 | 代替 |
|:--|:--|:--|
| `0.0` | 「予測の最大差 0.0」 | 「以前の実行を厳密に再現した」と文章で記述 |
| `0.0316` | $-\Sigma\lambda^-/\Sigma\lambda^+$ の比 | 同じ内容を「3.2%」で記述（保持） |
| `0.18`, `0.55` | 部分集合をプールした際の比の範囲 | Supplementary Table S6 |
| `2.71`, `48,567`, `5,497` | 制限したスライス上でプールした逆転率 | Supplementary Table S6 |
| `254`, `28.9` | 分割ラベルと観測単独のクロス集計 | Supplementary Methods |
| `500` | 「標本内の約 1/500」 | 「およそ五百分の一」と文章で記述（保持） |

逆に、`19,264` と `5,045`（遺伝子空間の大きさ）は一度削ってから**復元**した。遺伝子空間を特定しないと
「15 から 0」「8 から 0」がどの空間の話か分からなくなるためである。同様に、ネストした交差検証が選んだ
罰則 0.1 も復元した。

Table 1（E1/E2/E3）、Table 2（6 分類）、Table 3（7 説明）、Table 4（15 項目）、Table 5（6 設計）の
**数値セルは一つも変更していない**。Table 2 の GenePert 行から `1/√(2 + 2cos θ)` という式のみを
削除した（本文で説明のない記号であり、同じ内容を「劣加法的」と述べている）。Table 3 と Table 4 の
説明文は、ε → 「加法性からのずれ」等の言い換えに伴って書き換えたが、数値と判定は同一である。

---

## 6. 未解決事項

1. **Genome Biology の投稿規定を再確認できていない。** 2026-12-28 時点で
   `genomebiology.biomedcentral.com` と `link.springer.com` は HTTP 503 を返し続けており、
   さらに Internet Archive（`archive.org`）自体も "Temporarily Offline" であった。したがって
   Phase 7f で Wayback から取得した内容（記事タイプ別規定の保存日 **2025-10-31**）以上の確認は
   できていない。本文の語数上限については「記載を確認できなかった」のままであり、
   **「上限なし」とは扱っていない**。指示に従い、冗長な箇所の削除のみを行った。
2. **本文の語数はほとんど減っていない。** 英語版は 15,401 語 → **15,389 語**（−0.1%）で、ページ数は
   34 → 33 ページである。短縮した箇所（考察の「研究設計として」節 −130 語、限界 −190 語、
   結果 4・5 の 6 段落 −110 語、Results 冒頭から Figure 1 まで 608 → 458 語）と、
   平易化で増えた箇所（`combo_seen2` → 「両単独が観測されている条件」、記号の文章による定義、
   M1–M5 の廃止に伴う言い換え）がほぼ相殺したためである。「短く感じられるようにする」ことは
   できたが、「短くする」ことは**達成できていない**。
   これ以上削るには、現在本文にある数値のどれを補足資料へ移すかを決める必要があり、これは
   著者の判断を要する。候補は、結果 4 の 3 つの追加アブレーション（GenePert / TxPert / biolord、
   約 1,000 語）と、結果 5 の不確実性クラスタリングの段落（約 290 語）である。
   なお、Genome Biology の本文語数上限は確認できていないため（上記 1）、削減目標値を設定できない。
3. 図そのもの（画像）は変更していない。図中のラベルに `combo_seen2` 等の符丁が無いことは
   6 枚すべての PDF からテキストを抽出して確認した。
4. Phase 7f からの持ち越し: 記事タイプ（Research / Methodology / Software）の選択、
   BMC Minimum Standards of Reporting Checklist の未対応、投稿時の図の個別アップロード、
   ChatGPT のモデル名「6.2 Sol」の公式表記の確認。
5. `docs/phase7/referee_review.md` の未解決項目 4, 5, 7, 8, 9, 10 は本フェーズの範囲外。

---

## 7. 変更したファイル

| ファイル | 変更 |
|:--|:--|
| `manuscript/manuscript.md` | タイトル、Abstract 全面書き直し、Background 再構成、Results 1–7 書き直し、Discussion 冒頭・7 説明の節・研究設計の節・限界の圧縮、Conclusions、Methods（監査設計とコホートを追加、数式を LaTeX 化） |
| `manuscript/manuscript_jp.md` | 上記すべてを日本語で同期 |
| `manuscript/figure_legends.md` | Figure 3b の「M2」表記を内容の記述に置換、Figure 4・5 の記号を LaTeX 数式化、Figure 5 末尾の太字解除 |
| `manuscript/figure_legends_jp.md` | 同上 |
| `scripts/phase7/build_manuscript.sh` | 表を分割不可にする試行とその差し戻しをコメントに記録 |
| `scripts/phase7/build_supplementary_figures.py` | 補足図 15・17 のキャプションから `combo_seen0/2` を除去 |
| `manuscript/supplementary_figure_legends.md` | 上記スクリプトにより再生成 |
| `manuscript/manuscript.pdf` / `.docx` | 再生成（33 ページ、図 6・表 6） |
| `manuscript/manuscript_jp.pdf` | 再生成（36 ページ） |
| `manuscript/supplementary_methods.pdf` | 再生成（15 ページ） |
| `manuscript/supplementary_figures.pdf` | 再生成（18 ページ、1.6 MB） |
| `docs/phase7/manuscript_readability_report.md` | 本ファイル（新規） |
| `docs/progress.md` | Phase 7g の記録を追加 |

---

## 8. 文献の再検証について

本フェーズでは**引用を 1 件も追加・変更・削除していない**（日英の引用キー集合は完全一致、
Phase 7f 版からの差分なし）。したがって Phase 7e で実施した被引用 45 件の全件監査
（`docs/phase7/reference_audit.tsv`、ハルシネーション 0 件、訂正 7 件適用済み、未確認 0 件）が
そのまま有効である。**本フェーズで文献の再監査は実施していない。** 明示的に記録する。
