# Phase 4B Ablation Audit — 論文 10–17（後半コホート）

- 担当: Phase 4B 後半担当サブエージェント / 作成: 2026-12-22
- 事前登録: `docs/experiment_plan.md` §9.1, §9.3（11 項目・4 区分は変更していない）
- 共通規則: `docs/subagent_brief.md` §10, §11 / `CLAUDE.md` §2（全事実に出典）
- 成果物:
  - `results/phase4/ablation_audit/ablation_inventory_10_17.tsv`（論文 × 11 項目のマトリクス、列ごとの集計行つき）
  - `results/phase4/ablation_audit/ablation_evidence_10_17.tsv`（88 セルの根拠・注記・未確認事項）
  - 本ファイル（論文ごとの所見と追加アブレーション候補）
- 対象 8 本: 10 PertAdapt, 11 TxPert, 12 scLAMBDA, 13 biolord, 14 GenePert, 15 scGenePT, 16 SC-MAMBA2, 17 SAMS-VAE
- **GPU ジョブは投入していない。Phase 2/3 の出力は読み取りのみで、一切上書きしていない。追加アブレーションは提案のみで実行していない。**

## 1. 方法と判定規則

### 1.1 使用した一次資料
Phase 0 の文献監査（`docs/literature/10_PertAdapt.md`, `11_TxPert.md`, `docs/literature/candidates/C01,C02,C04,C05,C06,C07`）と
Phase 2/3 の監査報告（`docs/audits/10`–`17`）を出発点とし、本監査で次を新たに取得・検証した。

| 資料 | 取得・検証方法 |
|---|---|
| 10 PertAdapt bioRxiv v1 全文 | PDF を取得し `pdftotext -layout` で全文検索（§3.4, Table 3, Fig.4, Appendix C を精読。'additive' は 0 件） |
| 11 TxPert arXiv v1 全文 | 共有 raw の `/data/rba/raw/txpert_paper/paper.txt`（1,287 行）を全文検索（§2.6, §4.1.2–4.1.3, §4.2.3, Fig.4/7/12/13 のキャプション） |
| 12 scLAMBDA bioRxiv v1 全文 | PDF 取得 → 全文検索（L244–255 のアブレーション・埋め込み比較の記述を確認） |
| 13 biolord Nat Biotechnol 本文 | Europe PMC full text XML（PMC11554562）を取得してプレーン化し全文検索（**'ablation' が 0 件**） |
| 14 GenePert bioRxiv v1 全文 | PDF 取得 → 全文検索（L390, L477 の ablation 記述、L260 の λ 選択、runtime/FLOP は 0 件） |
| 15 scGenePT bioRxiv v1 全文 | PDF 取得 → 全文検索（**§5.3 の事前学習除去の明文**、§4.3 の baseline 定義、A.7 Table 31） |
| 16 SC-MAMBA2 bioRxiv v2 全文 | PDF 取得 → 全文検索（**'ablation' / 'baseline' / 'additive' がいずれも 0 件**） |
| 17 SAMS-VAE arXiv v2 全文 | PDF 取得 → 全文検索（§2.4, §4.1–4.2, Fig.9/10。'number of parameters' は 0 件） |
| 公開コード | ローカルに既存のクローンを読解: `/data/rba/raw/pertadapt_repo/repo`, `/data/rba/raw/txpert_repo/TxPert`, `/data/rba/raw/sclambda/repo`, `/data/rba/raw/scgenept_repo/repo`, `/data/rba/raw/sams_vae_repo/sams-vae`, `/data/rba/runs/16_SC-MAMBA2/work/SC-MAMBA2`, `/data/rba/processed/14_GenePert/src/GenePert`。13 biolord のコードはローカルに無く、Phase 0/2 の引用（`biolord_reproducibility` @16bfefc, `biolord` @247f205）に依拠した |

取得できなかったもの（§6 に再掲）: PertAdapt の Bioinformatics 版 Supplementary（A–K）、SC-MAMBA2 の Supplementary（bioRxiv の補足ページが 403）、
scLAMBDA の Supplementary Fig. 6/7/10 の図そのもの（本文の記述のみで判定）。**ログインが必要な取得元には一切アクセスしていない。**

### 1.2 4 区分の適用規則（本監査で明示的に固定した解釈）
事前登録の 4 区分（実施あり（結果付き）／実施あり（結果が本文にない）／実施なし／該当しない）を、次の規則で機械的に当てはめた。

1. **項目 1–8 は「原著自身の提案モデルから当該構成要素を除去・無力化・置換した変種」との比較を指す。**
   他手法（例: PCA 線形モデル、GEARS）が偶然その性質を持つことは、アブレーションとして数えない（根拠列に参考として記録した）。
2. **「該当しない」は、モデルがその構成要素を持たないため除去操作が定義できない場合**に限る（例: attention を持たない 12/13/16/17、事前学習を行わない 12/13/17）。
   「持っているが外していない」は実施なしとする。
3. **項目 3（遺伝子埋め込みの除去）は「埋め込みを外す、または情報を持たない表現（one-hot・乱数・名前のみ等）に置き換えた比較」**と定義した。
   情報を持つ埋め込み源どうしの比較（例: scLAMBDA の GenePT vs scGPT vs HyenaDNA vs DNABERT-2）はこれに当たらず「実施なし」とし、根拠列に記録した。
4. **項目 9 は「比較する手法・変種間でパラメータ数や計算量を揃えた、またはそれらを報告したうえで性能差を論じた比較」**と定義した。
5. **項目 11 は「アブレーション変種ごとにハイパーパラメータを探索し直したか」**。本文に記載が無く、コード上も変種別の設定が無い場合は「実施なし」とし、注記に「本文に記載なし」と書いた。
6. 判定に迷う根拠や、本監査で確認できなかった点は、4 区分とは別に evidence TSV の `unconfirmed` 列に記録した（区分の 5 番目のカテゴリは作っていない）。

**結論ありきの判定はしていない。** 11 TxPert と 15 scGenePT は該当項目を丁寧に検証しており、そのまま高く評価して記録した（§3）。

## 2. 11 項目 × 8 論文のマトリクス

凡例: ◎ = 実施あり（結果付き） / ○ = 実施あり（結果が本文にない） / × = 実施なし / — = 該当しない

| # | 項目 | 10 PertAdapt | 11 TxPert | 12 scLAMBDA | 13 biolord | 14 GenePert | 15 scGenePT | 16 SC-MAMBA2 | 17 SAMS-VAE | ◎/適用 |
|---|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|
| 1 | 深層学習部分の除去 | × | ◎ | × | × | — | × | × | × | 1/7 |
| 2 | 事前学習の除去 | ◎ | ◎ | — | — | × | ◎ | × | — | 3/5 |
| 3 | 遺伝子埋め込みの除去 | × | — | × | — | ◎ | ◎ | × | — | 2/5 |
| 4 | 遺伝子制御ネットワーク(GO/PPI/KG)の除去 | ◎ | ◎ | — | × | — | ◎ | — | — | 3/4 |
| 5 | Attention 機構の除去 | ◎ | × | — | — | — | × | — | — | 1/3 |
| 6 | 遺伝子間相互作用（摂動間の相互作用項）の除去 | × | × | × | — | × | × | × | — | **0/6** |
| 7 | 非線形性の除去 | × | × | × | × | — | × | × | × | **0/7** |
| 8 | ランダム埋め込みへの置換 | ◎ | × | × | — | × | × | × | — | 1/6 |
| 9 | パラメータ数・計算量を考慮した比較 | ◎ | ◎ | ◎ | × | × | × | × | × | 3/8 |
| 10 | 加法モデル（単独効果の和）との比較 | × | ◎ | × | × | × | × | × | ◎ | 2/8 |
| 11 | アブレーションごとのハイパーパラメータ再最適化 | × | ◎ | × | × | ○ | × | × | ○ | 3/8 |
| | **◎ の数 / 適用項目数** | 5/11 | 6/10 | 1/8 | 0/6 | 1/7 | 3/11 | **0/9** | 1/5 | |

全 88 セルの内訳: 実施あり（結果付き）17、実施あり（結果が本文にない）2、実施なし 48、該当しない 21。
**「該当しない」を除いた 67 セルのうち、実施ありは 19（28.4%）にとどまる。**

## 3. 論文ごとの所見

### 10 PertAdapt — アブレーションは体系的だが、非加法性に関わる項目は空白（◎ 5/11）
- bioRxiv §3.4 / Table 3 は 4 要素（FM, PA, AM, L_adapt）を 2 つの backbone × 2 データセットで評価しており、担当 8 本の中では PertAdapt と scGenePT が最も体系的である。
  キャプションに除去時の置換内容が明記されている点も良い: 「a randomized frozen FM, the backbone's original decoder for perturbation, no mask, or the backbone's original loss function」。
- **事前学習の除去（項目 2）とランダム表現への置換（項目 8）を同時に満たす**（ランダム初期化の凍結 FM）。
  本文: 「We further verify the necessity of the pretrained FM by replacing it with a randomized counterpart.」
- **GO 由来の attention mask（項目 4）と adapter 全体（項目 5）の除去も結果付き**。ただし GEARS 由来の GO グラフ GNN 摂動エンコーダは全変種で保持されるため、GO 情報の完全な除去ではない。
- 項目 9: Fig.4a の backbone 規模（AIDO.Cell 3M/10M/100M）比較に加え、Appendix C が GEARS 由来 GNN の hidden を「fixed to 512, **matching that of our model**」と明記している。
- **空白**: 項目 6（相互作用項）、7（非線形性）、10（加法モデル）、11（変種ごとの再最適化）。
  2 遺伝子の摂動埋め込みは p({j1,j2}) = p({j1}) + p({j2}) の和を `pert_fuse` MLP に通す構造（`gears/model_new.py` L200–214）であり、
  **非加法性を生むのはこの MLP と adapter だけなのに、そこを外した比較が無い**。
- **加法モデルとの比較は無い**（全文で 'additive' 0 件）。Ahlmann-Eltze et al. (2025) を引用しながら、同論文の additive baseline ではなく PCA 線形モデルのみを採用している。
  その Linear Model が seen 2/2 で MSE 0.122 / Pearson 0.877 と native FM 群（0.124–0.158）と同等以上であることは原著自身が報告し、§3.2 で「performs competitively」と認めている。

### 11 TxPert — 担当 8 本で最も丁寧。ただしアブレーションは全て単独摂動タスク（◎ 6/10）
- **グラフ priors の必要性（項目 4）の検証が突出している**: STRING エッジの 0–100% ランダム rewiring（Fig.4A, 12B）、ランダム downsampling（Fig.12A）、単一グラフ比較（Fig.4B）、統合戦略比較（Fig.4C）、段階的追加（Fig.4D, T 検定つき）。
  本文の結論も抑制的で、「while predictions can be made **without** biologically informed priors, incorporating accurate biological graph information substantially enhances model performance」と書いている。
- **項目 9（パラメータ数・計算量）は担当 8 本で唯一、変種間で容量を揃えている**: Fig.13「To ensure a fair comparison, we match model capacity by doubling the hidden size of the 1-layer GAT」。
- 項目 1: basal state encoder を外す変種（raw controls）があり、原著自身が「This resembles the formulation of the general baseline (Section 4.2.3) with a trained model predicting the delta instead of a hand-crafted heuristic」と記す（§4.1.2）。
- 項目 11: §4.2.1「Optimal hyperparameters for each model were selected based on the validation Pearson Δ」、§4.1.3 で basal/摂動エンコーダの選択肢を「treated as hyperparameters」としており、変種ごとにチューニングしている。
- **最大の限界: §2.6 / Appendix の全アブレーション（Fig.4, 7, 12, 13）は K562 の単独摂動または unseen cell line タスクであり、RBA の監査対象である二重摂動タスク（Fig.3B / Fig.11）では一切のアブレーションが無い。**
  Appendix A は「for double perturbations, the model effectively captures the complex non-linear effects」と主張するが、これを検証する非加法性の定量解析（GI 等）も層別も無い。
- 項目 10 は §4 を参照（加法ベースライン定義の問題）。

### 12 scLAMBDA — アブレーションは正則化項のみ。構造の必要性は未検証（◎ 1/8）
- Supplementary Fig. 6 の ablation は λ_MI = 0 / ε = 0 / 両方 0 の 3 構成のみで、本文の記述も 1 文（L244–246「the inclusion of mutual information regularization and adversarial training effectively improved prediction accuracy」）。
  **総合値のみで、2 遺伝子のカテゴリ別（0/2, 1/2, 2/2 seen）には分解されていない。**
- 埋め込み源の比較（Supplementary Fig. 7, L247–255）は GenePT / scGPT / HyenaDNA / DNABERT-2 の 4 種で、**いずれも情報を持つ埋め込みであり、乱数・one-hot の対照が無い**。
  そのため「LLM 埋め込みの意味内容が効いているのか、単に追加の自由パラメータが効いているのか」を区別できない。
- 項目 9 は Supplementary Fig. 10（計算時間・ピークメモリを GEARS/scGPT/GenePert と比較）と Supplementary Tables 1–3（ネットワーク規模）で満たす。
- **空白**: 2 遺伝子を p_a + p_b の埋め込み和として扱う設計（`model.py` L379–391）が本質であるのに、
  「出力空間で単独効果を足す」構成との比較（項目 6）も、非線形 encoder/decoder を線形に落とす比較（項目 7）も無い。
- 加法モデル・no-perturbation・train mean いずれとの比較も無い（項目 10）。Introduction で Ahlmann-Eltze et al. を引用し「foundation models ... have yet to demonstrate consistently better performance than simple baselines」と書きながら、自身は simple baseline を置いていない。
- 原著自身が 2/2 seen で PCC 0.850、1/2 seen 0.718、0/2 seen 0.593 と「組合せ中の既知単独効果が多いほど精度が上がる」ことを報告している（L238–243）。これは加法的寄与の大きさを示唆する原著由来の記述として記録する（著者はこの解釈を主張していない）。

### 13 biolord — アブレーション研究が存在しない。ただし手法自体が加法（◎ 0/6）
- **Nat Biotechnol 本文（Europe PMC full text XML）の全文検索で 'ablation' が 0 件**。Norman の 2 遺伝子評価について比較手法は GEARS のみで、アブレーションは一切無い。
- 適用項目が 6 と少ないのは、事前学習・遺伝子埋め込み・attention・相互作用項をいずれも持たないため（[SI] Note 3「we do not offer a specific module to model multi-gene perturbations」）。
- **検証されていない要素が 2 つ残る**:
  - 項目 4: GO essential graph 由来の順序属性 `perturbation_neighbors1`（155 次元）は、未観測遺伝子への汎化（seen1/seen0）の唯一の手段であるのに、除去・乱数化の比較が無い。
  - 項目 7: デコーダは非線形 MLP（width 32 / depth 2 / activation True）だが、線形版との比較が無い。
- 項目 9: Norman の学習は単独 pseudo-bulk 約 106 行 × 5,045 遺伝子で極めて小規模（RBA 実測: 5 split 1 run が CPU 12 分 / GPU 10 分）なのに対し、GEARS は全細胞と train の組合せを使う。
  **情報量と計算量が大きく異なる 2 手法を、規模を報告せずに比較している。**
- 構造上の重要な事実（§4 に再掲）: seen2 では biolord の予測がデコーダ出力を一切使わず観測単独平均の和になる。原著はこれを「深層部分を使わない予測」として提示していない。

### 14 GenePert — 線形手法ゆえ該当項目が少ない。埋め込みのアブレーションはあり（◎ 1/7）
- 項目 3 は満たす: L390「Full GenePT embeddings outperform the ablated version with gene names only on most datasets」（Table 2、2 重摂動を含む Table 3 にも名前のみ列がある）。
- 項目 1・7 は該当しない（ridge 回帰そのもの）。むしろ逆向きに kNN と 2 層 MLP を試し、ridge より劣ったと記載している（§2.2 末尾）。
- 項目 6: コードに要素積の相互作用特徴を加えるオプション `interaction` があるが既定 False で、公開コード内で有効化した呼び出しが無く、論文でも言及されていない（`GenePertExperiment.py` L140, L180–188, L251–252）。
  **現状の 2 重予測には組合せ固有の項が一切無い。**
- 項目 8: 乱数単位ベクトルは「アブレーション」ではなく埋め込み欠損時の fallback として使われ、しかも seed 指定が無い（L165–169, L195–200）。
  Norman では RHOXF2BB（GPT-3.5 では KIAA1804 も）と `ctrl` が該当する。
- 項目 11 は「実施あり（結果が本文にない）」: λ∈{0.1,1,10} とモデル族（ridge/kNN/mean/median）が行ごとに選ばれるが、
  **選択は外側の test fold の成績で行われ（入れ子 CV ではない）、RMSE と correlation で別々に選ばれ、選ばれた値は論文に記載が無い**（`utils.get_best_overall_mse_corr` L8–52）。
  RBA の再現では Norman・Wessels とも ridge λ=0.1（格子の端）が選ばれた。
- 項目 9: runtime / training time / FLOP の記載が全文で 0 件。GEARS は再実行されず報告値の引用のみ。
- 項目 10 は §4 を参照（「additive assumption」の意味の問題）。

### 15 scGenePT — 事前学習と埋め込み源のアブレーションは体系的（◎ 3/11）
- **項目 2 の明文がある**: §5.3「we kept the scGPT model architecture, but **removed the biologically-learned representations (gene tokens, gene counts and learned attention) from scGPT pre-training**」（Tables 12–15, 27–30, Fig.10 の genePT_X、Table 19–20 の scGPT(−counts)/(−tokens)）。
  コード上は `train.py` L236–240 で `no_attention` 系 model_type のとき `load_param_prefixs` を `encoder`, `value_encoder` に限定し、transformer_encoder を乱数初期化にする。
  **この `no_attention` という名前は attention 機構の除去ではなく事前学習重みの除外であり、項目 5 と混同してはならない**（本監査で確認した命名上の落とし穴）。
- 項目 3・4 も満たす: `utils/data_loading.py` の `get_embs_to_include` が token / counts / genePT / GO 埋め込みを個別に on/off でき、言語埋め込み無し（scGPT）から言語のみ（genePT_X）まで網羅している。
  ただし GO はテキスト注釈として LLM 埋め込み経由で使われ、グラフ構造としては使われていない。
- **空白で最も重いのは項目 8**: 全文検索で乱数埋め込みの対照が 0 件。言語埋め込みを同次元・同ノルムの乱数に置き換えた対照が無いため、
  **Table 3/5 の改善（例: seen 2/2 で scGPT 0.844 → GO-all 0.874）がテキストの意味内容由来か、追加パラメータ・正則化効果由来かを区別できない。**
  未一致遺伝子の埋め込みは定数 0.1 初期化（`create_embs_w(..., init_value=0.1)`）で、カバレッジは例えば GO-C で 2,945/5,045 遺伝子。
- 項目 11: §3「We kept most of the hyperparameters the same as in scGPT, because we wanted to make the comparison as close as possible」。全変種で同一設定であり、変種ごとの再最適化は無い。
- 項目 9: パラメータ数・計算量の比較は無い（H100 使用の記載のみ）。言語埋め込み行列により checkpoint は scGPT の 205 MB に対し 954 MB（RBA 実測）。
- 原著の誠実さとして記録すべき点: §5.4 / §8 が「predicting the effect of a random perturbation from the training set, or the non-ctrl-mean obtains values similar to GEARS」「often times the results that obtained the highest metrics on the entire set of genes were random perturbation or non-ctrl-mean」と自ら認めている。

### 16 SC-MAMBA2 — 摂動予測についてアブレーション・ベースラインがともに存在しない（◎ 0/9）
- **bioRxiv v2 全文の検索で 'ablation' 0 件、'baseline' 0 件、'additive' 0 件**（v1 でも同様）。担当 8 本で唯一、摂動予測に関する構成要素の検証が皆無である。
- 核心的な novelty（5,700 万細胞の事前学習、双方向化 BiMamba の "Smart Flip"、重み共有）のいずれについても、摂動予測タスクでの寄与が検証されていない。
  Smart Flip は `scmamba2/model/model.py` L61–79 でハードコードされており、片方向に落とす切り替えすら用意されていない。
- 項目 5・4 は該当しない（attention を持たず Mamba2 の状態空間モデルで置換、GO/PPI/KG も使わない）。
- 項目 9 は特に問題: Abstract が「delivering superior accuracy and **enhanced computational efficiency**」と主張する一方、
  全文に FLOP / throughput / memory の定量比較が無く、**報告パラメータ数「over 625 million」は公開重み（RBA 実測 72,075,393 パラメータ, Mamba 24 層）とも `args.json`（nlayers=12）とも一致しない**（v1 では 150M / 30M と記載）。
- なお Phase 2 では、公式実装の最小限の修正による 3 学習 seed の再現値が報告値を大きく下回り、再現できなかった（`docs/audits/16_SC-MAMBA2.md` §5.4）。本項目の空白はその解釈にも影響する。

### 17 SAMS-VAE — 疎性と推論族のアブレーションは明快。非線形性だけが未検証（◎ 1/5）
- 適用項目が 5 と最も少ない（事前学習・外部埋め込み・GRN・attention・相互作用項をいずれも持たない）。
- 疎マスクの除去（CPA-VAE, §2.4, Algorithm 2）と推論族（mean-field / correlated の E, z^b）のアブレーションは Fig.4 / Fig.10 / Table 1 に結果付きで示されており、主張も抑制的である
  （§4.2「SAMS-VAE and CPA-VAE both achieve strong performance ... often within 1 standard deviation of one another」）。
- 項目 6 は該当しないが、**逆向きの検証（組合せ固有パラメータの追加 = `encode_combos_as_unique=True` / SVAE+）は結果付きで行われている**（Fig.4: SVAE+ の未学習組合せ ATE-Pearson は −0.08〜0.01）。原著の主張の中心はこの「合成機構の有用性」であり、RBA の加法モデルの結果とも矛盾しない。
- **唯一にして最大の空白が項目 7**: SAMS-VAE で非加法性を生むのはデコーダの非線形性（および softmax 正規化、NB サンプリング後の log 変換、z^b についての周辺化）**だけ**であるのに、
  線形デコーダとの比較が無い。grid は `decoder_n_layers ∈ {1,2,4}` のみで、`use_activation` は config から露出していない（`sams_vae/models/utils/mlp.py` `get_likelihood_mlp`）。
  **これは Phase 3 の中心的所見（ATE-Pearson で加法モデルが SAMS-VAE を Δ ≈ −0.14〜−0.22 で上回る）と直結する空白である。**
- 項目 11 は「実施あり（結果が本文にない）」: 同一の grid を各モデル・各アブレーション変種に適用し validation で選択しているが（`configs/sweep_*_hvg.yaml`, `figures.ipynb` cell 4–5）、各変種の探索結果は本文に無い。
- 項目 10 は §4 を参照（Fig.9 の naive linear model）。

## 4. 加法モデルとの比較（項目 10）の精査

本研究の中心項目なので、8 本すべてについて原著の linear / additive / mean 系ベースラインの**定義**をコードまで降りて確認した。

| 論文 | 原著が置いた線形・加法・平均系の参照 | 定義（確認済み） | RBA の Additive-Single / -Regression との違い |
|---|---|---|---|
| 10 PertAdapt | No-Change、PCA-based Linear Model [Ahlmann-Eltze 2025] | No-Change = 入力の対照細胞そのもの。Linear Model は PCA 空間の線形回帰で、**2 重摂動への適用方法が論文・コードとも未記載**（実装もリポジトリに無い） | 単独効果の和ではない。No-Change は RBA の参照モデルと同義 |
| 11 TxPert | **General baseline（= 両 single 既出時は Additive Baseline）**、Batch only、Experimental reproducibility | §4.2.3 と脚注 2 の定義は ȳ_ctrl(test, batch-matched) + Δ_A + Δ_B。コード `gspp/models/baselines.py` `MeanBaseline.apply_baseline` L257–329 | **構成 single が train に無い場合は global 平均 Δ で代替する**点が異なる（§5 の所見 1） |
| 12 scLAMBDA | なし（比較は GEARS / scGPT / GenePert のみ） | — | 加法・no-change・train mean のいずれも無い |
| 13 biolord | なし（比較は GEARS のみ。GEARS no_perturb は正規化分母としてのみ使用） | **biolord の 2 遺伝子予測そのものが出力空間の加法**: Δ(g1+g2) = Δg1 + Δg2（[SI] Note 4） | biolord は 2 つのガイド向きラベルのうち `condition.cat.categories` で先に来る 1 つの観測平均だけを使う（§5 の所見 2） |
| 14 GenePert | Mean expression of training data（train 条件平均の平均）。PCA 線形モデルは Adamson/Replogle のみで 2 重には未適用 | **原著が「simple additive assumption in (2)」と呼ぶのは埋め込み空間の和**（§5 の所見 3） | 出力空間の単独効果の和との比較は無い。no-change も無い |
| 15 scGenePT | random perturbation、non-ctrl-mean | §4.3: non-ctrl-mean = 「an average of all the perturbation responses from training data」（= Train Mean 相当）。random = train から無作為に選んだ 1 摂動の応答 | **どちらも加法でも no-change でもない。** 対照平均（No-Change）は無い |
| 16 SC-MAMBA2 | なし（'baseline' の語が全文に 0 件） | — | 参照モデルが一切無い |
| 17 SAMS-VAE | **naive linear model（Fig.9, A.6 の 4 例のみ）**、SVAE+ | 「a naive linear model that predicts the sum of each perturbation independently」 | 単独効果を data と model のどちらから取ったか、split/seed、空間が未記載。主尺度（IWELBO, ATE-Pearson）では未評価 |

**→ 8 本中、加法ベースラインを置いたのは 11 TxPert（主結果の図に配置）と 17 SAMS-VAE（Supplement の 4 例のみ）の 2 本だけ。** 残り 6 本は単独効果の和との比較を一切していない。

## 5. 原著のベースライン定義の取り違え・注意すべき定義（01 CPA の linear = 平均 と同型の問題の探索）

指示どおり、01 CPA の `linear` が「2 つの単独効果の**平均**」だった件と同型の取り違えを担当 8 本で探索した。**3 件見つかった。**

1. **11 TxPert の「Additive Baseline」は純粋な加法ではない。**
   §2.4 脚注 2 は Additive Baseline を ȳ_ctrl + Δ_A + Δ_B と定義するが、実装（`baselines.py` L282–304）は構成 single が train に無い場合に **global 平均 Δ** で代替する。
   Phase 3 の再現（`docs/audits/11_TxPert.md` §5.2, §6.5）で、GEARS simulation split seed 1 の combo_seen2 19 件のうち 4 件がこの代替に当たり、
   全 19 件での General = 0.836 に対し、真に両 single が train にある 15 件では 0.921 であることを確認済み。
   さらに単一 batch 対照での感度解析では、**両 single が train にある条件に限れば General = Additive-Single が条件ごとに完全一致**することを数値で確認した。
   → 原著の「TxPert（0.843）が Additive Baseline（0.832）を上回る」という比較は、加法側に加法でない 4 件を含んだ値との比較である。
2. **13 biolord の 2 遺伝子予測は「加法」だが RBA の Additive-Single とは別物。**
   seen2 では予測がデコーダ出力を使わず観測単独平均の和になるが、
   **2 つのガイド向きラベル（`A+ctrl` / `ctrl+A`）のうち `adata.obs['condition'].cat.categories` で先に来る 1 つの観測平均だけを使う**（`base_experiment_norman.py` L74–92, L215–216）。
   RBA の Additive-Single（`mode="set"`）は両向きの細胞をプールする。Phase 3 では obs+obs の 64 条件-split すべてで予測が異なり（全遺伝子での最大絶対差の中央値 0.116）、
   「先頭ラベルの観測平均の和 − ctrl」で biolord の予測を最大差 1.0e-5 で再構成できることを確認済み（`docs/audits/13_biolord.md` §6.3）。
   → 原著は（そう名乗らずに）「片方の向きのみを使う加法予測 > GEARS」を報告している。
3. **14 GenePert の「additive assumption」は埋め込み空間の加法であって出力空間の加法ではない。**
   §3 本文「We also evaluated the effectiveness of the simple additive assumption in (2)」の式(2)は x̃_AB = (g_A + g_B)/‖g_A + g_B‖ であり、
   出力空間では ŷ(AB) − b = c_AB[(ŷ(A) − b) + (ŷ(B) − b)]、c_AB = 1/√(2 + 2cos∠(g_A,g_B))（埋め込みが単位ノルムのとき。RBA が実測で単位ノルムを確認済み）となる。
   cos が正に大きいと c_AB → 0.5 に近づき、**「モデル自身の単独予測効果の平均」に近い劣加法**になる。01 CPA の linear と同じ型の取り違えが起こりうる箇所である。
   なお scLAMBDA（12）も Fig.6b–c でこの性質を独立に指摘しており（GenePert の GI magnitude が理論値 ≈0.819 に集中する）、本監査の整理と整合する。

関連して、取り違えではないが混同されやすい定義として記録する:
- **15 scGenePT の non-ctrl-mean は Train Mean 相当であって No-Change ではない**（§4 の表）。seen 0/2 では non-ctrl-mean 0.741 / random 0.771 が全 scGenePT 変種（最大 0.662）を上回ることを原著自身が報告している。
- **15 scGenePT のコードの `no_attention` は attention 機構の除去ではなく事前学習重みの除外**（§3 の 15 の項）。
- **17 SAMS-VAE / 12 scLAMBDA / 11 TxPert の「additive/compositional design」は潜在空間の加算**であり、出力空間の加法ではない（17 は C07 §17.1、12 は C01 §19 に既述）。

## 6. 未確認事項

1. **10 PertAdapt**: Bioinformatics 版 Supplementary Sections A–K（baseline の詳細、95% CI、計算コストの Table 12、data efficiency）は未取得。Table 4（= bioRxiv Table 3）以外のアブレーションが追加されているかは未確認。
2. **10 PertAdapt**: Fig.3 の GI 指標の計算で Δ_i, Δ_j に予測値と実測値のどちらを使うかは未確認（項目 6 の評価の位置づけに関わる）。Linear Model の 2 重摂動への適用方法も未確認。
3. **12 scLAMBDA**: Supplementary Fig. 6（ablation）・Fig. 7（埋め込み比較）・Fig. 10（計算時間・メモリ）の図そのものは本監査では未確認。判定は本文の記述（L244–255）に基づく。Supp. Fig. 7 に乱数対照が含まれる可能性を完全には排除できない。
4. **13 biolord**: Supplementary Notes 1–4 は Phase 0 で読解済みでアブレーションは無いと記録されているが（C02 §12）、本監査では SI PDF を再取得していない。ハイパーパラメータ選択に test 指標を使った可能性（wandb sweep ログ非公開）も未確認のまま。
5. **14 GenePert**: Table 3 が `utils.get_subset_by_perturbation_type` で作られたか、± の定義は未確認（論文用スクリプトが無い）。
6. **15 scGenePT**: 埋め込みの射影・正規化方法の探索（§8 / A.2）に val と test のどちらを使ったかは記載が無い。
7. **16 SC-MAMBA2**: bioRxiv の Supplementary は 403 で取得できず、数値表・計算コスト表・追加のアブレーションの有無は未確認。Fig.4a を生成したスクリプト・重み・epoch も未確認（Phase 2 から継続）。
8. **17 SAMS-VAE**: Fig.9 の "naive linear model" の正確な定義（単独効果の出所、split/seed、評価空間）と計算コードは未確認（公開リポジトリに該当箇所が無い）。
9. **13 biolord**: 公開コード（`biolord` / `biolord_reproducibility`）をローカルに保持していないため、本監査のコード引用は Phase 0/2 の記録に依拠している（行番号の再検証はしていない）。

## 7. 追加アブレーションの候補（計画 §9.3.2。**実行はしていない。ユーザー承認が必要**）

分類: **(a) = 推論時に構造を変えるだけ（再学習なし。既存の学習済みモデルを使う）** / **(b) = 構造を変えて再学習する**。
所要時間は Phase 2/3 の実測値（各 `docs/audits/NN_*.md` の計測節）から換算した。**GPU ジョブは統括エージェントが順番を管理するため、ここでは見積もりのみを示す。**

### 7.1 優先度の高い候補（H4「複雑なモデルが非加法的効果を学習できていない」の直接検証）

| # | 論文 | 区分 | 内容 | 対応する項目 | 所要見積もり | 根拠 |
|---|---|---|---|---|---|---|
| P1 | 17 SAMS-VAE | (a) | 既存 100 run の best checkpoint で、**組合せの ATE をモデル自身の単独 ATE の和に置換**して公式 `get_ate_metrics` で再評価（潜在加算 → 出力加算）。「潜在空間での加算 + 非線形デコーダ」の付加価値を直接測る | 6, 7 | ATE 評価 89 s/run × 3 条件 × 25 run ≈ **1.9 GPU h**（f=0 と 0.75 のみなら 0.8 h） | `docs/audits/17_SAMS-VAE.md` §1 実測（評価 89 s/run）、`eval.py` L114–123 |
| P2 | 15 scGenePT | (a) | 既存 15 run（3 モデル × 5 seed）で、**片方の摂動フラグのみを立てた 2 予測を出力空間で足した予測**を公式評価関数に通す（= 加法制約下の scGenePT）。原著モデルの非加法成分の寄与を測る | 6 | test 評価 450–465 s × 2 回 × 10 run ≈ **2.6 GPU h** | `docs/audits/15_scGenePT.md` §2 計測表（test 評価 449/464 s） |
| P3 | 16 SC-MAMBA2 | (a) | 既存 3 seed の checkpoint で **Smart Flip（双方向）を片方向に落として**評価（`model.py` L61–79 の 1 行改変、推論のみ） | 5 相当（SSM の双方向性） | 評価のみ ≈ 0.25 GPU h × 3 seed ≈ **0.75 GPU h** | `docs/audits/16_SC-MAMBA2.md` §5.2.2（全体 4,233 s のうち学習 3,300 s） |
| P4 | 17 SAMS-VAE | (b) | **線形デコーダ版**（`get_likelihood_mlp` に `use_activation=False` を渡す改変が必要。config からは露出していない）で再学習。softmax 正規化と NB 尤度は残るため完全な線形化ではない点を明記する | 7 | 学習 1,065 s + 評価 89 s = 0.32 h/run。f ∈ {0, 0.75} × 5 split = 10 run ≈ **3.2 GPU h**（全 25 run なら 8.0 h） | `results/17_SAMS-VAE/timing.tsv`（n=100 の実測） |
| P5 | 16 SC-MAMBA2 | (b) | **事前学習重みを読み込まない（乱数初期化 BiMamba 24 層）**で `[PS]` 設定のまま再学習。事前学習の寄与（項目 2）を測る | 2 | 1.2 GPU h/run × 3 seed ≈ **3.6 GPU h** | `docs/audits/16_SC-MAMBA2.md` §5.2.2（1 run 4,233 s） |
| P6 | 12 scLAMBDA | (a) | 既存 10 split のモデルで、**組合せ予測を単独摂動予測の出力空間での和に置換**（p_a + p_b の埋め込み和を経由しない）。scLAMBDA の非加法成分の寄与を測る | 6 | 予測のみ 66–125 s × 10 split × 3 条件 ≈ **0.35–1.0 GPU h** | `docs/audits/12_scLAMBDA.md` §2 実測（予測 66–125 秒） |

### 7.2 埋め込み・GRN の寄与（項目 3・4・8 の空白を埋める）

| # | 論文 | 区分 | 内容 | 項目 | 所要見積もり |
|---|---|---|---|---|---|
| P7 | 12 scLAMBDA | (b) | GenePT 埋め込みを**同次元・同ノルムの乱数ベクトル**（seed 固定）に置換して 10 split 再学習。LLM 埋め込みの意味内容の寄与を測る（原著 Supp. Fig. 7 に乱数対照が無い） | 8 | 学習 412–750 s + 予測 66–125 s/split × 10 ≈ **1.8–2.1 GPU h** |
| P8 | 15 scGenePT | (a) | 既存 checkpoint で**言語埋め込みの射影出力を 0 にする / 乱数ベクトルに差し替える**（推論時のみ）。学習時に獲得した重みとの整合は崩れるため、(b) の代替ではなく上限の見積もりとして扱う | 3, 8 | test 評価 0.13 h × 10 run ≈ **1.3 GPU h** |
| P9 | 15 scGenePT | (b) | **乱数テキスト埋め込み**（同次元・同ノルム）または**遺伝子ラベルをシャッフルした埋め込み**で 5 seed 再学習（1 モデルぶん） | 8 | 2.0–2.4 h/run × 5 seed ≈ **10–12 GPU h** |
| P10 | 13 biolord | (b) | GO 由来の順序属性 `perturbation_neighbors1` を (i) 除去、(ii) 乱数ベクトルに置換して 5 split 再学習 | 4, 8 | 1 構成 = 5 split で **CPU 12 分 / GPU 10 分**。2 構成でも 0.4 GPU h 未満（CPU のみでも可） |
| P11 | 13 biolord | (b) | デコーダの非線形性を外した版（activation 無効・depth 0）で 5 split 再学習 | 7 | 同上（**CPU 12 分/構成**） |
| P12 | 14 GenePert | (b) | (i) `interaction=True`（要素積の相互作用特徴）、(ii) 乱数単位ベクトル埋め込み、(iii) one-hot 遺伝子指示変数の ridge、(iv) λ 格子の拡張（1e-3〜1e2）と入れ子 CV（test 選択の是正） | 6, 8, 11 | **CPU のみ。1 構成あたり 40 秒程度**（`docs/audits/14_GenePert.md` §1 実測）。4 構成でも数分 |

### 7.3 学習済みモデルが無い 2 本（10 PertAdapt, 11 TxPert）

- **10 PertAdapt**: Phase 2 でユーザー判断により本学習を実施していない（seed 1 で約 97 GPU 時間、5 seed で約 485 GPU 時間。`docs/audits/10_PertAdapt.md` §5.3）。
  アブレーション 1 構成あたり同額（**約 97 GPU h/seed**）が必要なため、**追加アブレーションの実行は推奨しない**。
  実行可能なのは原著 Table 3 の報告値に加法モデルを並置する整理（Phase 3 §6.3 で実施済み）までである。
- **11 TxPert**: 公開コードに学習ループが無く、二重摂動タスクの config・checkpoint・前処理済みデータもいずれも非公開（`docs/audits/11_TxPert.md` §5.1）。
  可能なのは次の 2 つで、いずれも**原著モデルのアブレーションではない**ことを明記して扱う必要がある。
  - (a) 原著 General baseline の定義のアブレーション（val 側 single を global Δ で代替する規則の有無を切り替える）: **CPU 6–9 分/run**（Phase 2 実測）。§5 の所見 1 を 5 split すべてで分解できる。
  - (a) 公開 K562 単独摂動 checkpoint（STRING/GO）での推論時グラフ除去（エッジ 0%）: 技術的には可能だが、**単独摂動タスクであり RBA の主対象（二重摂動）ではない**。

### 7.4 実行順序の提案（統括エージェント向け）
1. まず **CPU のみで完結する P10–P12（13 biolord, 14 GenePert）と 11 TxPert の baseline 定義アブレーション**を行う（合計 1 時間未満、GPU 不要）。
2. 次に **推論時のみの (a) 群 P1, P3, P6, P8（合計 ≈ 4.3 GPU h）**。H4 の検証に最も直結し、既存の学習済みモデルを再利用するため費用対効果が高い。
3. 再学習が必要な (b) 群は P4（3.2 h）→ P5（3.6 h）→ P7（2.1 h）→ P9（10–12 h）の順。P9 は単独で 10 GPU h を超えるため、必要性を再検討してから。
4. 上記をすべて実施した場合の合計は **約 25–27 GPU 時間**（P9 を除けば約 15 GPU 時間）。Phase 2/3 の実績 259.9 GPU 時間に対して約 1 割。

## 8. 次の作業（提案）
1. 統括エージェントによる 01–09 担当分との統合（`docs/phase4b_ablation_audit.md`）と、11 項目の判定規則（§1.2）の整合確認。
2. §7 の追加アブレーション候補についてユーザー承認を得る（実施する場合は 7.4 の順序を提案）。
3. §6 の未確認事項のうち、追加取得で解消しうるもの（10 の Bioinformatics Supplementary、16 の bioRxiv Supplementary、12 の Supplementary Fig. 6/7/10）の再取得可否の判断。
