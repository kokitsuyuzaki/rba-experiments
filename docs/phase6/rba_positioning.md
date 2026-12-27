# Phase 6 §5 — RBA という研究アプローチの先行研究上の位置づけ

作成: 2026-12-27 / 担当: 文献調査サブエージェント / 対象指示: ユーザー指示 2026-12-27「5. RBA という研究アプローチの提案」

本書は **文献調査のみ** の成果物である。実験・再現計算は含まない。
書誌情報が確認できた文献は `docs/phase6/rba_positioning_refs.bib` に BibTeX で置いた。
**DOI / arXiv ID を確認できなかったものは .bib に入れていない**（§7 に列挙）。
確認できなかった事実は「未確認」と明記し、推測で補完していない（CLAUDE.md §2）。

---

## 1. 調査方法

### 1.1 検索日
すべて **2026-12-27**（単一日）。

### 1.2 使用したツールと範囲

| ツール / API | 対象範囲 | 備考 |
|---|---|---|
| WebSearch（一般 Web 検索） | 公開 Web 全般（米国からの検索結果） | 一次情報ではないため、ヒットは必ず下記 API か本文で照合した |
| Europe PMC REST API（`/europepmc/webservices/rest/search`） | 生命科学系の文献・プレプリント（本文検索を含む） | フレーズ検索（`"..."`）を使用 |
| arXiv API（`export.arxiv.org/api/query`, `search_query=all:"..."`） | arXiv のメタデータ（タイトル・要旨・コメント等） | **本文全文は検索対象外**。これは本調査の重要な限界 |
| Crossref REST API（`api.crossref.org/works`） | DOI 単位の書誌照合、`query.bibliographic` によるタイトル照合 | 著者・誌名・巻号・年の確定にはこれを唯一の根拠とした |
| WebFetch（本文取得） | 個別論文の本文・要旨 | 設計（条件を統一するか否か）の判定に使用 |

外部サービスへの問い合わせには汎用のクライアント名のみを用い、本プロジェクト・利用者を特定する情報は送っていない。

### 1.3 使用した検索語（原文のまま）

**用語そのもの（§2 用）**
- `"Retrospective Benchmark Audit"`（WebSearch, extended）
- `"retrospective benchmark auditing" OR "retrospective audit of benchmarks" OR "retrospective benchmarking audit"`（WebSearch, extended）
- Europe PMC: `"retrospective benchmark audit"` / `"benchmark audit"` / `"retrospective benchmark"`
- arXiv: `all:"retrospective benchmark audit"` / `all:"benchmark audit"`
- `"benchmark audit" machine learning methodology paper`（WebSearch, extended）

**隣接形式（§3–§4 用）**
- `Boulesteix "neutral comparison studies" benchmarking methodological research guidelines`
- `ML Reproducibility Challenge ReScience C Pineau improving reproducibility machine learning research NeurIPS reproducibility program`
- `Ebrahim Ioannidis reanalyses of randomized clinical trial data JAMA 2014 different conclusions`
- `bioinformatics "re-benchmarking" published method comparisons reproduce original paper evaluation add simple baseline audit of claims`
- `study reproduces each original paper's own benchmark setting adds missing baseline "original evaluation setting" preserved rather than unified benchmark`

**多重遺伝子摂動の分野（§6–§7 用）**
- `Csendes 2025 BMC Genomics benchmarking perturbation prediction single-cell foundation models baseline`
- `PertEval-scFM benchmark single-cell foundation models perturbation NeurIPS`
- `"Deep learning perturbation models can outperform baselines on calibrated metrics" Nature Biotechnology`
- `Kernfeld "systematic comparison" computational methods expression forecasting Nature Biotechnology 2025 perturbation`
- `"Systema" perturbation prediction benchmark single-cell Nature Biotechnology 2025`
- `Gaudelet 2024 combinatorial intervention predictions additive baseline single-cell perturbation arXiv`
- `reproduce GEARS scGPT reported numbers could not reproduce original benchmark gene perturbation prediction reproducibility study`

### 1.4 本文まで読んで設計を確認した論文（4 本）

設計（「各原著の評価条件を保存するか / 共通条件に統一するか」）の判定は、要旨だけでは決まらないため本文を読んだ。

| 論文 | 読んだ箇所 | 取得元 |
|---|---|---|
| Ahlmann-Eltze et al. 2025 Nat Methods | Methods（データ・分割・ベースライン・バージョン） | PMC12328236 |
| Ferrari Dacrema et al. 2019 RecSys | §2.2 Measurement Method / Baselines | ar5iv HTML（arXiv:1907.06902） |
| Wang et al. 2026 bioRxiv（Reliable single-cell perturbations） | Methods・Fig. 2c キャプション | bioRxiv full text |
| Shoeibi & Yousefi 2026 arXiv | 要旨（プロトコル記述） | arXiv abs |

### 1.5 本調査の限界（重要）

- **Google Scholar・Scopus・Web of Science・Dimensions は使用していない**（アクセスがない）。したがって「網羅的検索」ではない。
- arXiv の全文（PDF 本文）に対するフレーズ検索は行えていない。arXiv API の `all:` はメタデータのみを対象とする。
- 有料の本文（例: 下記 Kalhor 2026 は HTTP 403）は読めていない。
- 英語以外の文献は検索していない。
- 書籍・学位論文・技術報告書は体系的には検索していない。

---

## 2. 用語 "Retrospective Benchmark Audit" の既存使用

### 2.1 結論（断定していない形で）

**上記 §1.2–§1.3 の検索語・検索範囲では、査読誌・プレプリントにおいて "Retrospective Benchmark Audit" という語を研究形式の名称として定義・使用している文献は見つからなかった。**
これは「新規である」ことの証明ではない。§1.5 の通り主要な学術データベース（Scholar / Scopus / WoS）と arXiv 本文全文は検索していないため、**名称の新規性は主張できない**。

### 2.2 フレーズ検索の生の結果

| 検索対象 | 検索語 | ヒット数 |
|---|---|---|
| Europe PMC（本文検索含む） | `"retrospective benchmark audit"` | **0** |
| Europe PMC | `"benchmark audit"` | 38（いずれも別分野。2026 年前後のプレプリント中心） |
| Europe PMC | `"retrospective benchmark"` | 193（**別の意味**。§2.4 参照） |
| arXiv（メタデータ） | `all:"retrospective benchmark audit"` | **0** |
| arXiv（メタデータ） | `all:"benchmark audit"` | 40（いずれも LLM / AI エージェントのベンチマーク批判） |

### 2.3 一般 Web 検索で得られた「近い」用例と、その実際

WebSearch では見かけ上のヒットがあったが、本文または要旨を確認すると、いずれも **本研究が定義する意味での用語使用ではなかった**。

| ヒット | 確認結果 |
|---|---|
| GitHub `kokitsuyuzaki/rba-experiments3`（"Retrospective Benchmark Audit of cell–cell interaction inference methods"） | **本プロジェクトと同一の GitHub アカウント、すなわち本研究者自身の別プロジェクト**。第三者による先行使用ではない。査読文献でもない。本書では先行研究として数えない |
| Wu et al. 2026, arXiv:2611.10837（自動プログラム修復の patch correctness） | arXiv ページ本文を確認。表題は "cross-benchmark audit"。**"retrospective benchmark audit" / "retrospective" の語は使われていない**。39 件のベンチマーク・評価成果物を遡及的に監査する点は実質的に近いが、用語としては不一致 |
| Kozłowski 2026, arXiv:2607.25589（放射線 VLM ベンチマークの法医学的監査） | arXiv ページを確認。要旨の語は "retrospective forensic reproducibility audit" で、**exact phrase ではない**。さらに **v2 は著者により取り下げ（withdrawn）** されており、著者自身が「旧版を引用しないように」と記している。したがって .bib に入れず、ここに記録のみ残す |
| Kalhor 2026, Intelligence-Based Medicine（四ゲート evidence profile, DOI 10.1016/j.ibmed.2026.100558） | WebSearch のスニペットは "retrospective multi-dataset benchmark audit" という語を含むと示したが、**本文は HTTP 403 で読めず、exact phrase の有無は未確認**。書誌は Crossref で確認済み |
| Zhang et al. 2026, arXiv:2609.09218（エージェントベンチマークの二重測定交絡） | arXiv で書誌確認。要旨に "retrospective self-audit" という表現。exact phrase ではない |
| `aiweekly.co` の "BenchBenchBench" 記事 | 二次情報のみ。対応する論文 ID を特定できず。**未確認**（§7） |
| `entropyclinic.substack.com` "The Retrospective-Only Audit" | 学術文献ではないエッセイ。本研究と無関係 |
| GitHub issue `choruzo/Benchmancer#7` "Retrospective audit of the first 200 attempts" | 学術文献ではない。ベンチマーク実行ログの再採点 |

### 2.4 命名上の注意点（調査で判明した実務的リスク）

Europe PMC で `"retrospective benchmark"` が 193 件ヒットしたが、**その大半は本研究の意味とは異なる**。
生物医学・化学分野では "retrospective benchmark" は通常「（前向き実験ではなく）既存の過去データ上で手法を評価すること」を指す
（例: `A Retrospective Benchmark of Quantitative Antimicrobial Peptide Activity Prediction Tools`, Small Methods 2026, DOI 10.1002/smtd.71137;
`Toward High-Throughput Antibody Binding Affinity Screening with λ-Dynamics: A Retrospective Benchmark on HIV-1 Antibodies`, J Chem Inf Model 2026, DOI 10.1021/acs.jcim.6c03272）。
**本研究の "retrospective" は「過去データ上での評価」ではなく「既に公表されたベンチマークを後ろ向きに監査する」意味である。**
この二義性は論文化の際に明示的に定義し直す必要がある。これは用語選択の判断材料であり、名称変更の提案ではない。

一方 `"benchmark audit"` は、2026 年前後の LLM / AI エージェント評価の分野で**既に定着しつつある語**である
（arXiv で 40 件。例: Wang et al. 2026 `Automated Benchmark Auditing for AI Agents and Large Language Models`, arXiv:2605.26079;
Siedler & Sassoon 2026 `Benchmarks Are Not Monolithic: Sample-Level Auditing and Orchestration for LLM Evaluation`, arXiv:2607.28801）。
したがって **"benchmark audit" 部分には新規性はない**。新規性があるとすれば "retrospective" の限定と、その運用定義（§5）である。

---

## 3. 隣接する研究形式との比較

軸は、ユーザー指示に挙げられた 4 つ（評価条件を統一するか／原著の主張を検証するか／欠けたベースラインを追加するか／再現を伴うか）に、
「対象単位」「事前登録の慣行」を加えた 6 軸とした。各行の根拠文献は §4。

| 研究形式 | 評価条件を統一するか | 原著の主張を検証するか | 欠けたベースラインを追加するか | 計算の再現を伴うか | 対象単位 | 事前登録の慣行 |
|---|---|---|---|---|---|---|
| **A. 通常の benchmark study（手法開発論文の自己ベンチマーク）** | する（自らの条件に統一） | しない（自らの主張を立てる） | 任意。しばしば欠落 | 自手法のみ学習。比較手法は再実行または報告値 | 手法 | ほぼ無い |
| **B. neutral comparison study / 独立ベンチマーク研究** | **する**（共通データ・共通分割・共通尺度） | 間接的（順位が変われば結果的に反証） | する（guideline では推奨） | する（全手法を自分で実行） | 手法 | 推奨されている（計画の事前公開） |
| **C. reproducibility / replication study** | **しない**（原著条件を再現することが目的） | **する**（主張が再現されるか） | **原則しない**（原著の実験の再実行に限る） | **する**（中心的要件） | 論文（の主要主張） | challenge 形式では報告様式を事前固定 |
| **D. meta-research / research-on-research** | 対象外（実験しない） | 集計的に検証（例: 何 % の論文で結論が変わるか） | しない | **しない**（報告値・論文記述を数える） | 論文集合 | する（systematic review のプロトコル） |
| **E. benchmark audit / benchmark critique** | 論文により分かれる（**両方ある**） | する（「進歩していない」という形で） | **する**（中心的な手口） | する（多くは再実行を伴う） | ベンチマーク（データ・分割・尺度） | 多くは無い |
| **F. 臨床試験データの再解析（reanalysis）** | しない（原試験の設計を保つ） | **する**（結論が変わるか） | しない（解析法を変える） | する（個票データの再解析） | 試験（論文） | 近年は推奨 |
| **G. 本研究（RBA）** | **しない**（各原著の条件を保存） | **する**（Claim Audit） | **する**（Additive-Single / Additive-Regression） | **する**（原著コード・原著分割で再現） | 論文のベンチマーク（評価設計 + 主張） | **する**（`docs/experiment_plan.md` v0.2 に事前登録） |

### 3.1 表の読み方に関する注意

- **E（benchmark audit / critique）は単一の形式ではない。** 条件を統一するもの（例: Blalock et al. の ShrinkBench）と、
  各原著の条件を保存するもの（例: Ferrari Dacrema et al. 2019）が混在する。**後者が RBA に最も近い**（§5.2）。
- C と G の差は「ベースラインを追加するか」に集約される。C は原著の実験をそのまま再実行して主張の再現可否のみを見る。
- B と G の差は「条件を統一するか」に集約される。B は共通条件に集約することで手法を比較し、G は条件を保存することで**論文を**監査する。
- D と G の差は「再現を伴うか」に集約される。

---

## 4. 各形式の代表文献（書誌確認済み）

すべて Crossref または arXiv API で著者・誌名・巻号・年を照合した。BibTeX は `rba_positioning_refs.bib`。

### 4.1 B. neutral comparison study / ベンチマーク研究の方法論

| 文献 | 書誌 | 本研究との関係 |
|---|---|---|
| Boulesteix, Lauer & Eugster (2013) *A Plea for Neutral Comparison Studies in Computational Sciences* | PLoS ONE 8(4):e61562, DOI 10.1371/journal.pone.0061562 | 「中立的比較研究」の原典。比較そのものを目的とし、著者が特定手法に利害を持たないことを要件とする |
| Boulesteix, Wilson & Hapfelmeier (2017) *Towards evidence-based computational statistics* | BMC Med Res Methodol 17:138, DOI 10.1186/s12874-017-0417-2 | 実データベンチマークの設計を臨床研究の方法論から借りる主張 |
| Weber et al. (2019) *Essential guidelines for computational method benchmarking* | Genome Biol 20:125, DOI 10.1186/s13059-019-1738-8 | 単一細胞・計算生物学のベンチマーク指針。「単純なベースラインを比較対象に含める」ことを推奨 |
| Nießl, Herrmann, Wiedemann, Casalicchio & Boulesteix (2022) *Over-optimism in benchmark studies...* | WIREs Data Min Knowl Discov 12(2):e1441, DOI 10.1002/widm.1441 | ベンチマークの設計・解析選択の多重性が結論を動かすこと |
| Van Mechelen et al. (2023) *A white paper on good research practices in benchmarking: The case of cluster analysis* | WIREs Data Min Knowl Discov 13(6):e1511, DOI 10.1002/widm.1511 | ベンチマーク研究の良い実践の体系化 |
| Jelizarow, Guillemot, Tenenhaus, Strimmer & Boulesteix (2010) *Over-optimism in bioinformatics: an illustration* | Bioinformatics 26(16):1990–1998, DOI 10.1093/bioinformatics/btq323 | 新手法側に有利な評価が生じる機序の実例 |
| Buchka, Hapfelmeier, Gardner, Wilson & Boulesteix (2021) *On the optimistic performance evaluation of newly introduced bioinformatic methods* | Genome Biol 22:152, DOI 10.1186/s13059-021-02365-4 | **自己評価バイアスの定量**。手法の優位性が原著論文では大きく、第三者評価では縮むこと |
| Mangul et al. (2019) *Systematic benchmarking of omics computational tools* | Nat Commun 10:1393, DOI 10.1038/s41467-019-09406-4 | オミクス分野のベンチマークの体系的検討 |
| Mallona et al. (2024) *Building a continuous benchmarking ecosystem in bioinformatics* | arXiv:2409.15472 | 継続的ベンチマーク基盤。査読版の有無は未確認 |

### 4.2 C. reproducibility / replication study

| 文献 | 書誌 | 本研究との関係 |
|---|---|---|
| Pineau et al. (2021) *Improving Reproducibility in Machine Learning Research (A Report from the NeurIPS 2019 Reproducibility Program)* | arXiv:2003.12206。JMLR 22 (2021), paper 20-303（**JMLR には DOI がなく、巻号は jmlr.org の掲載情報による。ページ番号は未確認**） | ML 分野の再現性プログラム（コード提出方針・再現チャレンジ・チェックリスト）の設計と結果 |
| Rougier et al. (2017) *Sustainable computational science: the ReScience initiative* | PeerJ Comput Sci 3:e142, DOI 10.7717/peerj-cs.142 | 再現報告を掲載する査読誌 ReScience C の設計。ML Reproducibility Challenge の報告先 |
| Open Science Collaboration (2015) *Estimating the reproducibility of psychological science* | Science 349(6251):aac4716, DOI 10.1126/science.aac4716 | 大規模な複製研究の代表例。著者は共同体名義（Crossref の著者欄は空） |
| Goodman, Fanelli & Ioannidis (2016) *What does research reproducibility mean?* | Sci Transl Med 8(341), DOI 10.1126/scitranslmed.aaf5027 | **methods / results / inferential reproducibility の区別**。RBA の「再現判定」と「結論の再現」を分ける根拠になる |
| Peng (2011) *Reproducible Research in Computational Science* | Science 334(6060):1226–1227, DOI 10.1126/science.1213847 | 計算科学の再現性スペクトラム |
| Sandve, Nekrutenko, Taylor & Hovig (2013) *Ten Simple Rules for Reproducible Computational Research* | PLoS Comput Biol 9(10):e1003285, DOI 10.1371/journal.pcbi.1003285 | 計算生物学の再現性実務 |
| Haibe-Kains et al. (2020) *Transparency and reproducibility in artificial intelligence* | Nature 586(7829):E14–E16, DOI 10.1038/s41586-020-2766-y | 生命科学 AI 論文の再現不能性の指摘（Matters Arising） |
| Kapoor & Narayanan (2023) *Leakage and the reproducibility crisis in machine-learning-based science* | Patterns 4(9):100804, DOI 10.1016/j.patter.2023.100804 | リーク（情報漏れ）が科学分野横断で再現性を損なうこと。**RBA の Phase 4A 尺度監査と直接関係する** |
| Baker (2016) *1,500 scientists lift the lid on reproducibility* | Nature 533(7604):452–454, DOI 10.1038/533452a | 再現性問題の一般的背景 |

### 4.3 D. meta-research / research-on-research

| 文献 | 書誌 | 本研究との関係 |
|---|---|---|
| Ioannidis (2005) *Why Most Published Research Findings Are False* | PLoS Med 2(8):e124, DOI 10.1371/journal.pmed.0020124 | meta-research の出発点 |
| Ioannidis, Fanelli, Dunne & Goodman (2015) *Meta-research: Evaluation and Improvement of Research Methods and Practices* | PLOS Biol 13(10):e1002264, DOI 10.1371/journal.pbio.1002264 | **meta-research の定義文献**。方法・報告・再現性・評価の研究領域としての枠づけ |

### 4.4 E. benchmark audit / benchmark critique（「単純なベースラインが欠けている」系を含む）

分野横断で代表例を挙げる。**条件を統一するか否かが論文により分かれる**ことに注意（§3.1）。

| 分野 | 文献 | 書誌 | 条件の扱い |
|---|---|---|---|
| 推薦システム | Ferrari Dacrema, Cremonesi & Jannach (2019) *Are we really making much progress? A worrying analysis of recent neural recommendation approaches* | RecSys 2019, pp.101–109, DOI 10.1145/3298689.3347058（arXiv:1907.06902） | **各原著の条件を保存**（§5.2 で詳述）。18 手法のうち 7 のみ再現可能、6 が単純ベースラインに劣る |
| 推薦システム | Ferrari Dacrema, Boglio, Cremonesi & Jannach (2021) *A Troubling Analysis of Reproducibility and Progress in Recommender Systems Research* | ACM TOIS 39(2):1–49, DOI 10.1145/3434185 | 上記の拡張版。設計の詳細は**本文未読（未確認）** |
| 推薦システム | Rendle, Krichene, Zhang & Anderson (2020) *Neural Collaborative Filtering vs. Matrix Factorization Revisited* | RecSys 2020, pp.240–248, DOI 10.1145/3383313.3412488 | 調整済みの単純手法が神経ネットワーク手法を上回ること。設計の詳細は未読 |
| 情報検索 | Lin (2019) *The Neural Hype and Comparisons Against Weak Baselines* | ACM SIGIR Forum 52(2):40–51, DOI 10.1145/3308774.3308781 | 弱いベースラインとの比較という問題の定式化 |
| 情報検索 | Yang, Lu, Yang & Lin (2019) *Critically Examining the "Neural Hype"* | SIGIR 2019, pp.1129–1132, DOI 10.1145/3331184.3331340 | 同上の実証 |
| 時系列予測 | Makridakis, Spiliotis & Assimakopoulos (2018) *Statistical and Machine Learning forecasting methods: Concerns and ways forward* | PLOS ONE 13(3):e0194889, DOI 10.1371/journal.pone.0194889 | 統計的単純手法が ML 手法を上回ること |
| 時系列予測 | Zeng, Chen, Zhang & Xu (2022) *Are Transformers Effective for Time Series Forecasting?* | arXiv:2205.13504（**AAAI 2023 掲載という情報は未確認**） | 1 層線形モデルが Transformer 群を上回ること |
| グラフ学習 | Shchur, Mumme, Bojchevski & Günnemann (2018) *Pitfalls of Graph Neural Network Evaluation* | arXiv:1811.05868（**NeurIPS 2018 ワークショップという情報は未確認**） | 分割・評価手続きの差が順位を変えること |
| グラフ学習 | Errica, Podda, Bacciu & Micheli (2019) *A Fair Comparison of Graph Neural Networks for Graph Classification* | arXiv:1912.09893（**ICLR 2020 掲載という情報は未確認**） | **共通条件に統一する型**。構造非依存ベースラインの追加 |
| 距離学習 | Musgrave, Belongie & Lim (2020) *A Metric Learning Reality Check* | arXiv:2003.08505（**ECCV 2020 掲載という情報は未確認**） | 公平な条件下では進歩がほぼ無いこと |
| ネットワーク枝刈り | Blalock, Gonzalez Ortiz, Frankle & Guttag (2020) *What is the State of Neural Network Pruning?* | arXiv:2003.03033（**MLSys 2020 掲載という情報は未確認**） | **論文ごとにデータ・尺度が異なり比較不能であることを示し、共通基盤（ShrinkBench）に統一する型** |
| LLM / AI エージェント | Wang et al. (2026) *Automated Benchmark Auditing for AI Agents and Large Language Models* | arXiv:2605.26079 | "benchmark audit" を明示的な研究形式として提示 |
| LLM 評価 | Siedler & Sassoon (2026) *Benchmarks Are Not Monolithic: Sample-Level Auditing and Orchestration for LLM Evaluation* | arXiv:2607.28801 | ベンチマークのサンプル単位監査 |
| 自動プログラム修復 | Wu et al. (2026) *Patch correctness in automated program repair: A five-dimensional evidence framework and cross-benchmark audit...* | arXiv:2611.10837 | 39 件のベンチマーク・評価成果物の遡及的監査。**"retrospective" の語は使っていない**（§2.3） |
| 臨床機械学習 | Kalhor (2026) *An exploratory four-gate evidence profile for assessing benchmark integrity in clinical machine learning* | Intelligence-Based Medicine 17:100558, DOI 10.1016/j.ibmed.2026.100558 | 本文未読（403）。WebSearch のスニペットでは "retrospective multi-dataset benchmark audit" の語を含むとされるが**未確認** |
| エージェント評価 | Zhang et al. (2026) *The Double Measurement Confound in Agent Benchmarks...* | arXiv:2609.09218 | 自ベンチマークの "retrospective self-audit" |

### 4.5 F. 臨床試験データの再解析

| 文献 | 書誌 | 本研究との関係 |
|---|---|---|
| Ebrahim, Sohani, Montoya, Agarwal, Thorlund, Mills & Ioannidis (2014) *Reanalyses of Randomized Clinical Trial Data* | JAMA 312(10):1024, DOI 10.1001/jama.2014.9646 | **RBA に構造が最も近い医学側の形式**。37 件の再解析を調べ、**13 件 (35%) が原著と異なる解釈に至った**。再解析者が完全に独立だったのは 5 件のみ。差の原因は多くが統計手法・アウトカム定義・欠測処理の選択であり、不正ではない |

### 4.6 多重遺伝子摂動予測の分野の関連ベンチマーク研究（§6・§7 の材料）

| 文献 | 書誌 | 条件の扱い（確認方法） |
|---|---|---|
| **Ahlmann-Eltze, Huber & Anders (2025)** *Deep-learning-based gene perturbation effect prediction does not yet outperform simple linear baselines* | Nat Methods 22(8):1657–1661, DOI 10.1038/s41592-025-02772-6 | **共通条件型**（Methods を本文確認済み。§6 で詳述） |
| Csendes, Sanz, Szalay & Szalai (2025) *Benchmarking foundation cell models for post-perturbation RNA-seq prediction* | BMC Genomics 26:393, DOI 10.1186/s12864-025-11600-2 | **未確認**（要旨・二次情報のみ）。4 つの Perturb-seq データで基盤モデルと単純ベースラインを比較 |
| Kernfeld, Yang, Weinstock, Battle & Cahan (2025) *A comparison of computational methods for expression forecasting* | Genome Biol 26:388, DOI 10.1186/s13059-025-03840-y | **未確認**（要旨・二次情報のみ）。11 データセット + 共通エンジンという記述から共通条件型と見られるが本文未読 |
| Viñas Torné, Wiatrak, Piran, Fan, Jiang, Teichmann, Nitzan & Brbić (2026) *Systema: a framework for evaluating genetic perturbation response prediction beyond systematic variation* | Nat Biotechnol 44(6):1050–1059, DOI 10.1038/s41587-025-02777-8 | **新しい評価枠組みを提案する型**（表題から明らか）。細部は未読 |
| Miller, Mejia, Leblanc, Swain, Wang & de Lima Camillo (2026) *Deep learning perturbation models can outperform baselines on calibrated metrics* | Nat Biotechnol, DOI 10.1038/s41587-026-03307-w（巻号未確定）。プレプリント: bioRxiv DOI 10.1101/2025.10.20.683304 | **新しい尺度（較正）を提案する型**。細部は未読 |
| Mejia, Miller, Leblanc, Wang, Swain & de Lima Camillo (2025) *Diversity by Design: Addressing Mode Collapse Improves scRNA-seq Perturbation Modeling on Well-Calibrated Metrics* | arXiv:2506.22641 | 同上 |
| Wenteler et al. (2024) *PertEval-scFM: Benchmarking Single-Cell Foundation Models for Perturbation Effect Prediction* | bioRxiv DOI 10.1101/2024.10.02.616248（**査読版の有無・最終掲載誌は未確認**） | **共通条件型**と見られるが本文未読 |
| Wu et al. (2024) *PerturBench: Benchmarking Machine Learning Models for Cellular Perturbation Analysis* | arXiv:2408.10609 | 共通ベンチマーク基盤型。細部未読 |
| Gaudelet et al. (2024) *Season combinatorial intervention predictions with Salt & Peper* | arXiv:2404.16907 | 加法ベースライン（SALT）と非線形補正（PEPER）。14_GenePert の原著が引用している |
| Peidli et al. (2024) *scPerturb: harmonized single-cell perturbation data* | Nat Methods 21(3):531–540, DOI 10.1038/s41592-023-02144-y | データの調和（harmonization）。条件統一の基盤側 |
| **Wang, Kuipers, Hugi, Platt & Beerenwinkel (2026)** *Reliable single-cell perturbations explain and improve model performance* | bioRxiv DOI 10.64898/2026.08.11.744177 | **各ベンチマークの原尺度を保存して再スコアリング**（本文確認済み）。ただし「著者公表の結果表を直接使用」し、**再実行はしていない**。§7 で詳述 |
| Shoeibi & Yousefi (2026) *Pre-Registered External Evaluation Yields a Consistent Partial-Replication Category across Three Transcriptomic Foundation Models* | arXiv:2608.26170 | **事前登録した外部評価**（要旨確認済み）。共通条件型で、**多重摂動は評価しておらず加法ベースラインも無い**。§7 で詳述 |
| Souza & Mehta (2026) *Simple models outperform single-cell foundation models on downstream benchmarks* | arXiv:2602.16696 | 細部未読 |
| Chen et al. (2026) *Harmonised benchmarking of foundation models for single-cell and spatial transcriptomics reveals context-dependent generalisation* | arXiv:2607.17227 | 表題のとおり調和（harmonised）= 共通条件型 |
| Xia et al. (2026) *AblateCell: A Reproduce-then-Ablate Agent for Virtual Cell Repositories* | arXiv:2604.19606 | 「再現してからアブレーション」という手順。細部未読 |
| Chen, Matthias, Yao, Zhao & Hicks (2026) *Publications as benchmarks: auditing AI agents on spatial transcriptomics alignment* | arXiv:2611.11796 | 「出版物をベンチマークとして使い、同時に出典ベンチマークを監査する」。対象は AI エージェント |

---

## 5. 本研究（RBA）の位置づけ

### 5.1 RBA の運用定義（本研究で実際に行っていること）

Phase 0–5 の実施内容（`docs/phase0_report.md`, `docs/phase5_report.md`, `docs/experiment_plan.md` v0.2）から、RBA は次の 5 要素の組合せである。

1. **各原著の評価条件を保存する。** データの前処理版・分割・尺度・反復数を原著ごとに別々に再現する（CLAUDE.md §1 禁止事項の筆頭が「各原著の実験条件を統一してはならない」）。
2. **各原著のベンチマークを計算として再現する。** 公開コード・公開分割で再実行する（Phase 2: 公式実装 7/17、最小修正 3/17、非公開部分の再実装 2/17）。
3. **欠けていたベースラインを追加する。** Additive-Single / Additive-Regression を、原著手法がアクセスできないテストデータを与えずに追加する。
4. **評価尺度・モデル選択・アブレーションを監査する**（Phase 4A/4B）。
5. **原著の主張がどこまで支持されるかを、分母を明示して判定する**（Phase 3 Claim Audit、Phase 5 §3 の分母の階層、E1/E2/E3 の分離）。

### 5.2 既存形式と同じ点（新規性を主張できない点）

- **要素 1 + 3 の組合せ自体は既にある。** 推薦システム分野の **Ferrari Dacrema et al. (2019)** は、本文 §2.2 で
  「原実装をリファクタリングして、**原著で使われたのと同じ評価手続きを適用できるようにする**」と述べ、
  全手法を共通環境で評価する選択肢を明示的に退けている（「それでは原著の報告内容を *厳密に* 再現できない」）。
  そのうえで単純なベースライン（TopPopular, UserKNN, ItemKNN 等）を追加している。
  **これは RBA の要素 1・2・3 とほぼ同一の設計であり、分野が違うだけである。** 名称こそ "benchmark audit" ではないが、
  研究形式としての新規性は RBA にはない。
- **要素 2（再現）+ 5（主張の検証）** は reproducibility / replication study の標準的要素である（Pineau et al. 2021、ReScience C）。
- **要素 3（欠けたベースラインの追加）** は分野横断で多数の先例がある（§4.4）。計算生物学でも Weber et al. (2019) の指針が
  「単純なベースラインを比較対象に含める」ことを明示的に推奨している。
- **要素 4（尺度の監査）** も先例がある。Kapoor & Narayanan (2023) はリークを、Nießl et al. (2022) は設計・解析選択の多重性を扱う。
- **要素 5 の「集計的に何 % の論文で結論が変わるか」を示す形** は、Ebrahim et al. (2014, JAMA) が臨床試験再解析で既に行っている
  （37 件中 13 件 = 35% が異なる解釈）。
- **自己評価バイアスという動機** も新しくない。Buchka et al. (2021) が「新手法の優位性は原著論文で大きく第三者評価で縮む」ことを定量している。

### 5.3 既存形式と異なる点

断定できるのは次の 2 点に限られる。

1. **「条件を保存する」型と「ベースラインを追加する」型の組合せが、多重遺伝子摂動予測の分野では行われていない。**
   §4.6 の既存ベンチマークは、本文を確認できた Ahlmann-Eltze et al. (2025) を含め、いずれも**共通条件に集約する型**か、
   **新しい尺度・枠組みを提案する型**である。唯一「原尺度を保存する」Wang et al. (2026) は**計算の再現をしていない**（§7.1）。
2. **監査単位が「手法」ではなく「論文のベンチマーク（評価設計 + 主張）」であり、判定の分母を論文単位で明示している。**
   Phase 5 §3 の「分母の階層」「E1/E2/E3 の分離」「適用可能部分集合と全テスト条件の分離」は、
   §4 で確認した文献には対応物が見つからなかった（ただし §1.5 の検索範囲の限界が及ぶ）。

### 5.4 新規性について主張できないこと（明記）

- **名称 "Retrospective Benchmark Audit" の新規性は主張できない**（§2.1）。"benchmark audit" は 2026 年前後の AI 評価分野で既に使われている。
- **研究形式としての新規性も主張できない。** Ferrari Dacrema et al. (2019) が別分野で実質的に同じ設計を行っている（§5.2）。
- 主張しうるのは「**この設計を、多重遺伝子摂動予測という分野に、17 論文の規模で、事前登録した判定基準のもとに適用した初めての研究である**」
  という限定された形のみであり、それも §1.5 の検索範囲の限界の範囲内でしか言えない。
- RBA を「新しい研究形式の提案」として打ち出す場合は、**Ferrari Dacrema et al. (2019) を先行形式として明示的に引用し、
  その一般化・形式化として位置づける**のが文献に忠実な書き方である。これは記述案であり、ユーザーの判断を要する（§8）。

---

## 6. 出発点 Ahlmann-Eltze et al. (2025) との関係

**結論: Ahlmann-Eltze et al. (2025) は共通条件での比較に近く、RBA ではない。**
根拠は Nature Methods 本文（PMC12328236, Methods）であり、以下は引用または引用の要約である。

| 観点 | Ahlmann-Eltze et al. (2025) | 本研究（RBA） |
|---|---|---|
| 二重摂動の分割 | **自分で設計した分割**。Norman データの「double perturbation の無作為な半分」を test とし、5 回繰り返す | 各原著の分割を原著環境で再生成（Phase 1: cell-gears 0.1.2 で seed 1–5 等） |
| 単独摂動の分割 | GEARS の "simulation" 分割手続きを使用（2 回繰り返し）。Adamson / Replogle は「GEARS が提供する通り」 | 同左の部分は原著に準ずるが、**論文ごとに版を変える**（GEARS 版・CPA 版・scFoundation 再処理版など 8 前処理版） |
| 評価対象の集合 | 「**全モデルから予測が得られた摂動に限定した**」= 共通の評価集合 | 原著ごとに評価集合が異なってよい。適用不能は「適用不能」として記録 |
| モデルの設定 | 「可能な限り各モデルを既定パラメータで使用した」= **条件を部分的には原著寄りに保つ** | 原著の設定を再現対象とする |
| 比較対象 | scGPT, scFoundation, GEARS, CPA（+ 線形デコーダを付けた scBERT / Geneformer / UCE） | **17 論文**（01–17）の原著手法とその比較手法 |
| 追加したベースライン | 二重摂動に "no change" と **"additive"**、単独摂動に "mean" と "linear model" | Additive-Single / Additive-Regression（独立した 2 手法として個別報告） |
| 再実行の有無 | **自分で再実行**（GEARS 0.1.2, scGPT 0.2.1 等のバージョンを明記、GEARS / scFoundation は 3 日の時間上限） | 自分で再実行 |
| 自己の位置づけ | 自らを **benchmark** と記述。"reproduction" / "audit" の語は使っていない | audit と記述 |
| 原著の主張の個別検証 | 行っていない。ただし「GEARS, scGPT, scFoundation を提示した論文」の比較が「たまたま特に『易しい』ものだった可能性がある」と指摘 | **これが中心（Claim Audit）** |

つまり Ahlmann-Eltze et al. は §3 の表の **B（neutral comparison study）に近く、E（benchmark critique）の性格も併せ持つ**が、
**C（各原著条件の再現）ではない**。RBA はその指摘（「原著の比較はたまたま易しかったのではないか」）を、
**原著の条件を保存したまま論文単位で検証する**形に組み替えたものと位置づけられる。この関係は論文化の際の最も重要な差分である。

補足: 同論文の著者は「原著者に連絡してコードのレビューを依頼した」と記しており、CPA については著者提案の修正が性能を悪化させたため採用しなかったと述べている。
これは neutral comparison study の慣行（Boulesteix らの「中立性」要件、Weber et al. の指針）に沿った実践である。

---

## 7. 本研究と重複する可能性のある先行研究

**該当は 2 件。いずれも研究中止を要する重複ではないが、論文化の際に必ず引用して差分を書く必要がある。**

### 7.1 Wang, Kuipers, Hugi, Platt & Beerenwinkel (2026), bioRxiv DOI 10.64898/2026.08.11.744177

本文を確認した結果、**「各ベンチマークの原尺度を保存して再スコアリングする」という点で RBA と部分的に重なる**。

- Methods に「**著者公表の結果表を直接使用した**」(we used the authors' published result tables directly) とある。
- 図 2c のキャプションに、Ahlmann-Eltze et al. の genetic combo panel については「**そのベンチマークのベースラインとして additive model**」を用いると明記。
- 尺度は各原著のものを保存している（例: ある研究では top 100 DEG、Ahlmann-Eltze et al. では対照で高発現の top 1,000 遺伝子）。
- ただし再学習解析のみは、全モデルを**共通の hold-out 集合**上で 5 尺度で評価している。

**差分（RBA が行っていて、この研究が行っていないこと）**
- 計算の再現を伴わない（公表済み結果表の再集計であり、原著コードの再実行ではない）。これは §3 の軸では **D（meta-research）に近い**。
- 監査対象が「**ベンチマーク研究**」（Ahlmann-Eltze et al. ら）であり、**原著の手法論文 17 本の個別主張**ではない。
- 加法ベースラインを自ら新規に追加してはいない（既存ベンチマークのベースラインを引き継いでいる）。
- 主眼は「摂動の信頼性（reliability）」であり、原著主張の Claim Audit ではない。

**未確認**: 本文の後半 25,300 文字（全 125,300 文字中）を読めていない。重複範囲の最終判断には全文確認が必要。

### 7.2 Shoeibi & Yousefi (2026), arXiv:2608.26170

**「事前登録した外部評価で原著主張の再現カテゴリを判定する」**点が RBA の Phase 3 Claim Audit と重なる。

- 3 つの転写学基盤モデル（Geneformer, scGPT, UCE）を対象に、結果規則・seed・分割・対照を**最終テスト前に固定**している。
- 3 モデルすべてに同一の事前登録カテゴリ「**partial-replication**」を付与している。

**差分**
- **共通条件型**である（モデル固有なのは埋め込み抽出のみ。分割・seed・対照・尺度は共通）。
- **多重（組合せ）摂動を評価していない**。対象は単独摂動の応答強度の弱ラベル予測。
- **加法ベースラインが無い**。比較対象は発現ベースラインと 2 種の対照（ガウス乱数特徴、行置換埋め込み）。
- 対象は 3 モデル・2 データセット（Replogle RPE1 / K562）であり、17 論文の監査ではない。

### 7.3 重複ではないと判断したもの

- Ahlmann-Eltze et al. (2025): §6 の通り共通条件型。加法ベースラインの追加という要素のみ重複。
- Kernfeld et al. (2025), Systema (2026), PerturBench (2024), PertEval-scFM (2024), Csendes et al. (2025),
  Miller et al. (2026), Souza & Mehta (2026), Chen et al. (2026 harmonised): いずれも共通条件型または新尺度提案型。
  ただし **本文を読んでいないものが多く、この判定は要旨・表題・二次情報に基づく（未確認）**。
- Xia et al. (2026) AblateCell: 「再現してからアブレーション」という手順は RBA の Phase 2 + 4B と形式的に似るが、
  対象が AI エージェントによる自動化であり、**本文未読のため重複の有無は未確認**。

---

## 8. 未確認事項

### 8.1 書誌が確認できず .bib に入れなかったもの

| 項目 | 状況 |
|---|---|
| `aiweekly.co` の "BenchBenchBench audits AI benchmark-authoring evaluators" | 二次情報のみ。対応する arXiv ID / DOI を特定できず。**.bib に入れない** |
| `entropyclinic.substack.com` "The Retrospective-Only Audit" | 学術文献ではない。**.bib に入れない** |
| GitHub issue `choruzo/Benchmancer#7` | 学術文献ではない。**.bib に入れない** |
| Kozłowski 2026, arXiv:2607.25589 | 書誌は確認できたが **著者により取り下げ済み（withdrawn）で、著者自身が旧版を引用しないよう明記**。**.bib に入れない**（§2.3 に記録のみ） |
| `kokitsuyuzaki/rba-experiments3`（GitHub） | 本研究者自身の別プロジェクト。査読文献ではない。**.bib に入れない** |
| Benchmarking the Benchmarks: A Validity Audit of Tool-Calling Evaluation（arXiv:2607.02577 とされる） | arXiv API で未照合。**.bib に入れない** |

### 8.2 掲載媒体・巻号が未確認のもの（.bib には arXiv ID のみで収録）

- Zeng et al. 2022（AAAI 2023 掲載？）、Shchur et al. 2018（NeurIPS 2018 ワークショップ？）、
  Errica et al. 2019（ICLR 2020？）、Musgrave et al. 2020（ECCV 2020？）、Blalock et al. 2020（MLSys 2020？）
  — いずれも会議掲載の事実を一次情報で確認していない。
- Pineau et al. 2021 — JMLR は DOI を持たず、巻 22・論文番号 20-303 は jmlr.org の掲載情報による。**ページ番号（164 とする二次情報あり）は未確認**。
- Wenteler et al. 2024（PertEval-scFM）— NeurIPS 2024 の掲載ページと ICML 2025 ポスターの両方が検索に現れた。**最終掲載媒体は未確認**。bioRxiv DOI のみ収録。
- Miller et al. 2026 Nat Biotechnol — Crossref に巻号・ページがまだ無い（オンライン先行と見られる）。
- Viñas Torné et al. Systema — Crossref の print 年は 2026、二次情報では 2025 年 8 月のオンライン公開。**オンライン公開日は未確認**。
  `docs/literature_audit.md` §7 の「Systema (Nat Biotechnol 2025)」という記載と年が食い違う可能性がある。
- Mallona et al. 2024（arXiv:2409.15472）— 査読版の有無は未確認。

### 8.3 設計（条件を統一するか否か）が未確認のもの

本文を読めていないため、§4.6 の表で「未確認」とした以下については、条件の扱いを断定していない:
Csendes et al. 2025, Kernfeld et al. 2025, Systema 2026, Miller et al. 2026, PertEval-scFM 2024, PerturBench 2024,
Souza & Mehta 2026, Chen et al. 2026（harmonised）, Xia et al. 2026（AblateCell）, Ferrari Dacrema et al. 2021（TOIS）,
Rendle et al. 2020, Kalhor 2026。

### 8.4 検索範囲に起因する未確認

- Google Scholar / Scopus / Web of Science / Dimensions を使用していないため、**用語の既存使用が無いことの確認は不完全**（§1.5, §2.1）。
- arXiv 本文全文のフレーズ検索ができていない。
- 書籍・学位論文・技術報告・非英語文献を体系的に検索していない。

---

## 9. ユーザーの判断が必要な事項

1. **名称をこのまま使うか。** §2.4 の通り、(a) 生物医学分野では "retrospective benchmark" が「過去データ上での評価」を意味し、
   (b) "benchmark audit" は AI 評価分野で既に使われている。名称を維持する場合、論文中で運用定義を明示する必要がある。
   **これは名称変更の提案ではなく、判明した事実の報告である。**
2. **Ferrari Dacrema et al. (2019) を先行形式として明示的に位置づけるか**（§5.2, §5.4）。文献に忠実に書くならば必要と考えるが、
   研究の打ち出し方に関わるためユーザー判断とする。
3. Wang et al. (2026) bioRxiv の**全文確認**（残り 25,300 文字）を行うか（§7.1）。
4. §8.3 の未読文献のうち、どこまで本文確認を行うか。とくに Kernfeld et al. 2025（Genome Biol）と Systema（Nat Biotechnol）は
   条件の扱いが位置づけの根拠になるため、本文確認の価値が高い。
5. `docs/literature_audit.md` §7 の「Systema (Nat Biotechnol 2025)」の年表記を、Crossref の値（巻 44, 2026, pp.1050–1059）と
   照合して修正するか（§8.2）。**本書では既存ファイルを書き換えていない。**

## 10. 次の作業の提案

- Phase 6 の他節（§1–§4 等）との整合をとったうえで、本書 §3 の比較表を論文の Discussion 用に圧縮する。
- §8.3 のうち上位 2–3 本（Kernfeld 2025, Systema 2026, Csendes 2025）の本文を読み、§4.6 の「未確認」を減らす。
- 名称について判断が出た場合、`docs/experiment_plan.md` の用語定義節に運用定義を追記する（統括エージェントが実施）。
