# Literature Audit — Cross-paper Summary

> **2026-12-10 更新: 監査コホートは 17 論文**（初期 01–11 + 追加 12 scLAMBDA, 13 biolord, 14 GenePert, 15 scGenePT, 16 SC-MAMBA2, 17 SAMS-VAE）。
> 以下 §1–6 は初期 11 論文の Phase 0 横断まとめ。追加 6 論文は §7a と `docs/candidate_screening.md`、個別監査は `docs/literature/candidates/`。

Date: 2026-12-10 / Status: Phase 0 desk research（コード実行・データ取得なし）
論文ごとの詳細（全 20 項目、出典付き）は `docs/literature/NN_<Method>.md`、機械可読の一覧は `docs/audit_registry.tsv`。
本書は 11 本の監査結果を横断的にまとめたものであり、記載事項の出典は各論文別ファイルに記録されている。
「未確認」は推測で補完していない。

---

## 1. 原著の特定

| ID | 手法 | 原著 | 掲載 | DOI | 公式コード |
|---|---|---|---|---|---|
| 01 | CPA | Lotfollahi et al. | Mol Syst Biol 19:e11517 (2023) | 10.15252/msb.202211517 | facebookresearch/CPA（論文時コード）, theislab/cpa-reproducibility |
| 02 | GEARS | Roohani, Huang, Leskovec | Nat Biotechnol 42:927 (2024; online 2023) | 10.1038/s41587-023-01905-6 | snap-stanford/GEARS, yhr91/GEARS_misc |
| 03 | AttentionPert | Bai et al. | Bioinformatics 40(Suppl_1):i453 (2024) | 10.1093/bioinformatics/btae244 | BaiDing1234/AttentionPert |
| 04 | scGPT | Cui et al. | Nat Methods 21:1470 (2024) | 10.1038/s41592-024-02201-0 | bowang-lab/scGPT; Zenodo 10466117 |
| 05 | scFoundation | Hao et al. | Nat Methods 21:1481 (2024) | 10.1038/s41592-024-02305-7 | biomap-research/scFoundation (`GEARS/`) |
| 06 | GeneCompass | Yang et al. | Cell Res 34:830 (2024) | 10.1038/s41422-024-01034-y | xCompass-AI/GeneCompass |
| 07 | AIDO.Cell | Ho et al. | bioRxiv (2024); NeurIPS 2024 workshop | 10.1101/2024.11.28.625303 | genbio-ai/ModelGenerator（モデルは GB.Cell に改名） |
| 08 | Scouter | Zhu & Li | Nat Comput Sci 6:21 (2025) | 10.1038/s43588-025-00912-8 | PancakeZoy/scouter |
| 09 | scLong | Bai, Mo, Zhang et al. | Nat Commun (2026) | 10.1038/s41467-026-69102-y | BaiDing1234/scLong |
| 10 | PertAdapt | Bai, Song, Xing | Bioinformatics 42(Suppl_1) btag307 (2026) | 10.1093/bioinformatics/btag307 | BaiDing1234/PertAdapt |
| 11 | TxPert | Wenkel et al. | arXiv 2505.14919 (2025)（査読版未確認） | 10.48550/arXiv.2505.14919 | valence-labs/TxPert |

- PertAdapt は同名の論文が 1 本のみで、特定に曖昧さはない（類似名の別論文は 10_PertAdapt.md §19）。
- 04 scGPT・05 scFoundation は本文（Results/Methods）が有料で、統括エージェント・サブエージェントともに全文を読めていない。
  Supplementary・bioRxiv・コード・Peer Review File 等で補ったが、本文でしか確定しない項目は「未確認」。

## 2. 多重遺伝子摂動の定量評価の有無

| 判定 | 論文 | 根拠 |
|---|---|---|
| yes（組合せ別の定量結果あり） | 01 CPA, 02 GEARS, 03 AttentionPert, 05 scFoundation, 08 Scouter, 09 scLong, 10 PertAdapt, 11 TxPert | 各ファイル §4 |
| partial | 04 scGPT | Norman の結果は単独+組合せを**合算した 1 値**（Supp Table 6）。combo_seen0/1/2 別の値はコードでログされるが論文に未報告 |
| partial | 06 GeneCompass | 二重摂動を分けた図（Fig. 5e/f, Supp Fig. S9）はあるが数値表・seen0/1/2 別結果なし。比較は GEARS のみ |
| partial | 07 AIDO.Cell | Norman の Table 4（MSE on DEGs、4 列各 1 値）のみ。分割・DEG 定義の記載なし |

**定量評価が皆無と判定された論文はない。** 11 本すべてを監査対象に残す（削除はユーザー判断事項）。

## 3. ベンチマーク条件の横断比較

### 3.1 データセット
- 多重摂動データは **11 本すべてが Norman et al. 2019（K562 CRISPRa）** を使用。GEARS のみ Replogle 2020 の 2 遺伝子データも使用。
- ただし Norman の版は論文ごとに異なる:
  GEARS 前処理版（91,205 cells, 5,045 genes; 02/03/08/09/11 等）、CPA 版（108,497 cells, 5,000 HVG）、
  scFoundation 再処理版（84,986 cells, 19,264 genes; 05, 07 は推定）、PertAdapt 版（84,986 cells, 101 singles / 125 doubles）、
  GeneCompass 再処理版（3,040 genes、非公開）、TxPert（94 singles / 110 doubles と記載）。
- 注: 「Norman のみ」は原著側の選択の結果であり、RBA の対象縮小ではない。RBA は各原著の版・前処理をそれぞれ再現する。

### 3.2 データ分割
| 分割方式 | 論文 |
|---|---|
| GEARS simulation split（遺伝子の 75% を seen、seen0/1/2 サブグループ） | 02, 03, 04, 05, 09, 10, 11（GEARS 定義済み split を読み込み）, 06（コード上。論文記述と不一致の可能性）, 07（記載なし、scFoundation 踏襲と推定） |
| 組合せを約 10 件ずつ hold-out（13 分割で全 131 組合せを網羅） | 01 CPA |
| 独自 `subgroup()` 分割（GEARS とは test 組合せが異なる） | 08 Scouter（比較手法 GEARS/biolord は GEARS split で評価され、**同一 test 集合での比較ではない**） |

- GEARS 系分割では train から validation を再分割（0.9/0.9）するため、**seen2 組合せの構成単独摂動が validation 側に入る場合がある**（02, 04, 05, 09, 10 で指摘）。
- 反復: 5 split×複数 run（03）、5 seeds（02, 09, 10; 内容は論文ごとに異なり一部未確認）、単一 run（04, 05, 07）。

### 3.3 評価尺度
| 系統 | 論文 |
|---|---|
| top-20 DE 遺伝子の MSE（GEARS 由来。`mse_top20_de_non_dropout` と `mse_de` の 2 変種が混在） | 02, 03, 05, 06, 07, 09, 10 |
| Pearson delta（全遺伝子 / top-20 DE） | 02, 03, 04, 08（1−Pearson delta）, 11（batch-matched control） |
| 生発現値の Pearson / R²（delta ではない） | 01（R²）, 09（delta か生値か未確認）, 10（生値 Pearson; No-Change でも 0.73） |
| 正規化 MSE（対 control） | 02, 03, 08 |
| GI 指標（magnitude, precision@10 等） | 02, 05, 06(×), 09, 10 |

- top-20 DE 遺伝子は多くの論文で **test 条件を含む全データ**から計算されている（02, 05, 10 で確認）。これは原著手法と加法モデルに同一に適用されるため、RBA では原著どおり踏襲する（experiment_plan §5.0）。

### 3.4 原著における加法モデルとの比較
| 状況 | 論文 | 内容 |
|---|---|---|
| あり | 09 scLong | Ahlmann-Eltze et al. の additive linear model（ALM）と No-Change を比較。Seen 2/2 で ALM MSE 0.135 / Pearson 0.846 vs scLong 0.123 / 0.884。ただし未見遺伝子カテゴリの ALM の計算法が不明で ALM コードは非公開 |
| あり | 11 TxPert | "General baseline" が両単独既知の場合に control+Δ_A+Δ_B に一致（§2.4 脚注 2）。Fig. 3B で TxPert ≈0.83 vs 加法 ≈0.82（目視、数値・検定なし） |
| 部分的 | 01 CPA | "Linear" baseline は 2 単独の**平均**（和ではない）。原著自身が「baseline は CPA と同程度」と記述 |
| 部分的 | 02 GEARS | 主図 Fig. 2f には無し。Extended Data Fig. 6a（leave-one-out、加法予測から乖離の大きい遺伝子を選択）でのみ比較 |
| 部分的（暗黙） | 08 Scouter | 比較手法 biolord の組合せ予測が単独効果の和（≒ Additive-Single）。加法モデルとしては明示されていない |
| なし | 03, 04, 05, 06, 07, 10 | 10 PertAdapt は PCA ベースの Linear model（Ahlmann-Eltze 由来）を比較するが、二重摂動の扱いが未記載で加法モデルとは確認できない |

集計（分母 11）: 明示的な加法比較 2/11、部分的 3/11、なし 6/11。

### 3.5 非加法成分のアブレーション
- 非加法モジュールを除いたアブレーションがあるのは **03 AttentionPert のみ**（NA-bias β=0。差は報告 SD 程度）。
- 02 GEARS は "No cross-gene" アブレーションがあるが、組合せ演算を純加法に置き換える比較はない。
- 01 CPA はコードに線形 decoder 版があるが結果未報告。他 8 本は該当アブレーションなし。
- 複数の手法（03, 08, 09, 10, 11）は二重摂動を**単独摂動埋め込みの和 → 非線形 decoder**で表現している。

## 4. 加法ベースラインの適用可能性（Phase 0 見込み）

GEARS simulation split では seen0/seen1 の組合せ・未見単独摂動の遺伝子は train に存在しないため、
**Additive-Single・Additive-Regression ともに seen2（両遺伝子既知）サブグループに限定される**。

| ID | Additive-Single | Additive-Regression | 注記 |
|---|---|---|---|
| 01 | ほぼ全組合せ（単独は train に残る。ラベル向きは要確認） | split2–14 で可 | |
| 02 | combo_seen2 のみ | combo_seen2 のみ | val 側に入った単独の扱いが要判断 |
| 03 | seen2/2 可、seen1/2 片側のみ、seen0/2 不可 | seen2/2, seen1/2 | **原著の最大の主張は seen0/2（適用不能）** |
| 04 | combo_seen2 のみ | 同左 | 原著は合算 1 値 → サブグループ再集計が必要 |
| 05 | seen2（test 14 組合せ）のみ | 同左 | |
| 06 | combo_seen2（分割が未確定） | 既知遺伝子のみ | |
| 07 | "0/2 Unseen" 列のみ（列対応は未確認） | 同左 | |
| 08 | seen2 可、seen1 部分、seen0 不可 | 既知遺伝子で概ね可 | |
| 09 | Seen 2/2 のみ | 同左 | |
| 10 | seen 2/2 のみ | 同左 | |
| 11 | Fig. 3B（両単独既知）で可 | 見込み可 | 原著コードに加法実装あり（再利用可能） |

含意（事実の整理であり、判定ではない）:
- 多くの原著で、新規性の主張は未見遺伝子を含むサブグループ（seen0/seen1）に置かれている。そこは加法モデルの適用範囲外であり、
  RBA の Claim Audit はその部分について「判定不能（加法適用不能）」を正しく記録する必要がある（experiment_plan §7.2）。
- 適用可能な seen2 サブグループは split あたりの test 組合せ数が少ない（例: 05 で 14、03 の seen0/2 は 2–10）。不確かさの評価が重要。

**Phase 1 実測（`docs/gears_split_check.md`）**: cell-gears 0.1.2 + GEARS 版 Norman で seed 1–5 の分割を公式コードで再生成した。
combo_seen2 は 16–19 条件/seed。そのうち train のみの情報で Additive-Single/Regression を適用できるのは 9–15 条件（47–94%）で、
残りは構成遺伝子が第 2 段階の分割で validation に移り、**train には全く現れない**（GEARS 定義の「seen2」と実際の学習データの観測状況が一致しない）。
train+val では 100%。combo_seen0/1・unseen_single は全 seed で 0%。
また 03 AttentionPert の Supp Table 2（Split 1: 9/52/18）と cell-gears 0.1.2 seed 1（9/43/19）が一致せず、
**同じ「GEARS simulation split」でも版・データ・GO フィルタで test 集合が変わる**ことを確認した。分割は論文ごとに原著環境で再生成する。

## 5. 再現性の見込み

| 見込み | 論文 | 主な障害 |
|---|---|---|
| 中〜高 | 02 GEARS | 図の生数値が非公開 wandb。torch seed 未設定 |
| 中 | 01 CPA | Fig 5D の分割は保存済み h5ad の split 列が必要（16.3 GB tarball 内か未確認） |
| 中 | 03 AttentionPert | 補助ファイルが失効した SharePoint のみ。第三者が報告値に届かない報告あり |
| 中 | 04 scGPT | 本文未読。内部チェックポイントと公開重みの一致未確認。旧依存環境 |
| 中 | 05 scFoundation | 計算コスト大（L40S で約 8 h/epoch の第三者報告）。単一 seed |
| 中 | 08 Scouter | 論文とコードで分割・埋め込みが不一致 |
| 中 | 09 scLong | 重みが SharePoint のみ。原著は 4 GPU 分散 |
| 中 | 10 PertAdapt | ベースラインコードなし。4×80GB 級 GPU が必要な可能性 |
| 低〜中 | 07 AIDO.Cell | AIDO.Cell+GEARS 統合コード非公開（再実装が必要） |
| 低 | 06 GeneCompass | GEARS 用埋め込みと生成スクリプト（768→64 次元）非公開 |
| 低 | 11 TxPert | 学習ループなし、Norman 設定・データ・チェックポイント非公開、最良モデルは非公開 KG が必要 |

## 6. 論文横断で判明した注意点

1. **GEARS の分割名の反転**: コードの `combo_seen2` は論文の「0/2 unseen」。後続論文の表記もまちまち（03/05/07/09/10）。
2. **top-20 DE MSE の 2 変種**（`mse_de` と `mse_top20_de_non_dropout`）。論文ごとにどちらを使ったか確認が必要（03 は後者と著者確認済み）。
3. **生発現 vs delta**: 01（R²）、10（Pearson）は生発現値で評価し、No-Change でも高値になる。RQ4 の重要な論点。
4. **乱数**: 02, 03, 05 等で対照細胞のランダムな対応付けに seed がなく、数値の完全一致は期待しにくい → 再現判定は experiment_plan §6 の許容範囲で行う。
5. **ライセンス**: 11 TxPert（Recursion 非商用 EULA）、05 scFoundation 重み（非商用、中国法準拠）、03/06/09/10 は LICENSE ファイルなし。
6. **ホスティングの不安定性**: SharePoint/OneDrive 経由（03, 09, 10, 05）、Google Drive（04）。

## 7a. 追加 6 論文の横断要点（正式コホート）

| ID | 手法 | 個別監査 | 多重摂動ベンチマーク | 分割 | 原著の加法比較 | 特記 |
|---|---|---|---|---|---|---|
| 12 | scLAMBDA | candidates/C01 | Fig. 5（Norman） | GEARS 型、10 run | なし | 評価スクリプト非公開 |
| 13 | biolord | candidates/C02 | Extended Data Fig. 2b | GEARS 5 split | 暗黙（組合せ = モデル推定単独効果の和） | 構造的に加法の特殊例（plan v0.3 §5.5） |
| 14 | GenePert | candidates/C04 | Table 3（Norman, Wessels） | 条件単位 5-fold | なし | λ を test fold で選択、対照が test fold に入りうる |
| 15 | scGenePT | candidates/C06 | Table 5/17, 3/16 | cell-gears 0.0.2 seed 1 | なし | seen 0/2 で mean/random が上回る（原著値） |
| 16 | SC-MAMBA2 | candidates/C05 | Fig. 4a（図のみ） | cell-gears 0.0.2 seed 1 | なし | 公開コードがそのままでは動かない見込み（除外しない） |
| 17 | SAMS-VAE | candidates/C07 | Fig. 4 左 | 33 組合せ hold-out、5 split | 部分的（Fig. 9） | IWELBO は加法モデルに定義不能 |

集計（分母 17）: 原著で明示的な加法比較 2/17（09, 11）、部分的・暗黙 5/17（01, 02, 08, 13, 17）、なし 10/17。

## 7. 追加監査候補（Phase 1 で調査済み → 6 件を正式採用）

Phase 1 で 4 つの採用基準により調査した。結果と採否案は `docs/candidate_screening.md`、個別監査は `docs/literature/candidates/`。
採用推奨: scLAMBDA, biolord（特殊例）, GenePert, scGenePT, SAMS-VAE。保留: SC-MAMBA2。情報不足: scELMo, GeneMamba。除外: GenBio FM 論文, GPerturb。
**2026-12-10 ユーザー承認により、採用推奨 5 件と SC-MAMBA2 の計 6 件を正式採用（コホート 17）。** scELMo, GeneMamba, GenBio FM 論文, GPerturb は採用しない。

関連する批判的ベンチマーク研究（監査対象ではなく文脈資料）。書誌は 2026-12-27 に Crossref / arXiv API で再照合した
（Phase 7 §3、`docs/phase7/references_fixes.md`）:

| 文献 | 確定した書誌 | 出典 |
|---|---|---|
| Ahlmann-Eltze et al. | Nat Methods 22(8):1657–1661, 2025, doi 10.1038/s41592-025-02772-6 | Crossref |
| Csendes et al. | BMC Genomics 26(1):393, 2025, doi 10.1186/s12864-025-11600-2 | Crossref |
| PertEval-scFM | bioRxiv preprint, doi 10.1101/2024.10.02.616248（2024-10-03 投稿）。査読版は未確認 | Crossref |
| Viñas Torné et al., *Systema* | **Nat Biotechnol 44(6):1050–1059, 2026**, doi 10.1038/s41587-025-02777-8（オンライン公開 2025-08-25、誌面 2026 年 6 月号）。著者 8 名 | Crossref（`published-print` 2026-06、`published-online` 2025-08-25） |
| "Deep learning perturbation models can outperform baselines on calibrated metrics" | Nat Biotechnol, doi 10.1038/s41587-026-03307-w（オンライン公開 2026-10-01）。巻号頁は 2026-12-27 時点で未付与 | Crossref |
| *Diversity by Design* (Mejia, Miller, Leblanc, Wang) | arXiv:2506.22641（2025-06-27 投稿）。査読版は未確認 | arXiv API |

旧記載「Systema (Nat Biotechnol 2025)」はオンライン公開年であり、正式な巻号・掲載年は **2026** である（2026-12-27 修正）。
04, 05 §19 に残る未確認の書誌は本表の対象外。

## 8. 将来の研究候補（記録のみ）
- 非線形 decoder が出力空間で実際に非加法成分を生んでいるか（予測の加法残差 vs 真の残差）— 03, 09, 11 §19。
- GI 指標（magnitude score 等）が加法予測で退化する問題（05: 加法予測では定数 √2）。
- 同一 test 組合せ上での Scouter split vs GEARS split の比較（08）。
- モデル選択基準（生 Pearson vs delta）の影響（04）。
これらは RBA 本体の範囲外であり、ユーザー承認なしには実施しない。
