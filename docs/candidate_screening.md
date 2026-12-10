# 追加監査候補の調査結果（Phase 1）

Date: 2026-12-10 / 正式コホート（11 論文）は変更していない。**採否はユーザー承認待ち。**

採用基準（experiment_plan v0.2 §3）:
1. 同一細胞に対する 2 遺伝子以上の摂動を扱う。
2. 未学習の摂動組合せを予測する。
3. トランスクリプトームを予測対象とする。
4. 原著において実測データによる定量評価を行っている。
後続研究で多重摂動予測に転用されただけの手法は採用しない。

個別監査ファイル: `docs/literature/candidates/`
- C01 scLAMBDA, C02 biolord, C04 GenePert, C05 SC-MAMBA2, C06 scGenePT, C07 SAMS-VAE（共通テンプレート 20 項目）
- C03 `C03_screening_others.md`（スクリーニング表。C05/C07 の項目は後の完全監査で一部訂正済み — 完全監査を優先）

## 1. 採否案

| 候補 | 原著 | 基準 1/2/3/4 | 採否案 | 根拠 |
|---|---|---|---|---|
| **scLAMBDA** | Wang et al., bioRxiv 2024, 10.1101/2024.12.04.626878（査読版なし） | ✓/✓/✓/✓ | **採用を推奨** | 原著 Fig. 5（Norman、GEARS 型分割 0/2・1/2・2/2 seen、10 run）で GEARS・scGPT・GenePert と比較。加法比較なし |
| **biolord** | Piran et al., Nat Biotechnol 2024, 10.1038/s41587-023-02079-x | ✓/✓/✓/✓ | **採用を推奨（特殊例として明記）** | Extended Data Fig. 2b（Norman, GEARS 分割 5 seed）で GEARS と比較。組合せ予測は**出力空間での和**（ŷ_A + ŷ_B − 対照）で、両単独が train にある 0-unseen では Additive-Single と同一式。原著の「GEARS より良い」は 0-unseen では事実上「加法が GEARS より良い」 |
| **GenePert** | Chen & Zou, bioRxiv 2024, 10.1101/2024.10.27.620513（査読版なし） | ✓/✓/✓/✓ | **採用を推奨（注意点あり）** | Table 3（Norman・Wessels の二重摂動、条件単位 5-fold CV）。λ を test fold の集計値で選択、GEARS は報告値の引用のみ、Wessels データの出典未確認 |
| **scGenePT** | Istrate, Li, Karaletsos, bioRxiv 2024, 10.1101/2024.10.23.619972（査読版なし） | ✓/✓/✓/✓ | **採用を推奨** | Table 5/17（Norman、cell-gears 0.0.2 分割、seen 0/2・1/2・2/2、5 seed）。加法比較なし。seen 0/2 では non-ctrl-mean・random が scGenePT を上回る（原著値） |
| **SC-MAMBA2** | Zhao et al., bioRxiv 2024, 10.1101/2024.09.30.615775（査読版なし） | ✓/✓/✓/✓ | **採用は保留を推奨（再現性リスク大）** | Fig. 4a（棒グラフのみ、数値表なし、Supplement 取得不可）。公開コードはそのままでは動かないと判断（import 不整合・未定義関数）。数値生成コード・重みが特定できない |
| **SAMS-VAE** | Bereket & Karaletsos, NeurIPS 2023, 10.52202/075280-0001 | ✓/✓/✓/✓ | **採用を推奨（尺度に注意）** | Fig. 4 左（Norman sc-pert 版、33 組合せ hold-out、5 split）。主要尺度 IWELBO は決定的な加法予測には定義できない。ATE-Pearson は計算可能 |
| scELMo | Liu et al., bioRxiv 2023 | 一部/未確認/✓/一部 | 情報不足（除外寄り） | GEARS に埋め込みを追加するのみ。Norman は 4 データセット合算の検定のみ。Scouter による組合せへの利用は後続研究での転用 |
| GeneMamba | — | ✓/未確認/✓/一部 | 情報不足 | Norman は Appendix D のみ、分割記載なし |
| GenBio "Foundation Models Improve Perturbation Response Prediction" | bioRxiv 10.64898/2026.02.18.706454 | ✗/✗/✓/✗ | 除外 | Norman の単独 105 摂動のみ使用と明記 |
| GPerturb | Nat Commun 2025 | ✓/✗/✓/一部 | 除外 | 細胞をランダム分割しており test 組合せはすべて学習済み |

## 2. 必要な計算資源（概算、出典は各個別監査 §15–16）

| 候補 | データ | 重み | GPU |
|---|---|---|---|
| scLAMBDA | Norman h5ad 2.52 GB + GenePT 埋め込み 0.79 GB | 公開なし（再学習） | 小（200 epoch ≈ 7 分の記録） |
| biolord | figshare 2.19 GB | 公開なし | 非常に小 |
| GenePert | Norman 0.17–0.37 GB、GenePT 埋め込み 0.57 GB | 不要（ridge） | 不要（CPU） |
| scGenePT | S3 14.4 GB（Norman 165 MB、チェックポイント 954 MB/個） | seed 42 のみ公開 | 必要（原著 H100）。7 モデル × 5 seed の fine-tune |
| SC-MAMBA2 | Norman 169 MB（取得済みと同一ファイル） | 288 MB（事前学習） | 必要。mamba-ssm の L40S ビルド可否未確認 |
| SAMS-VAE | 1.6 GB（S3、AWS ログイン要） | — | 小〜中（約 100 run × 30k step） |

## 3. RBA 上の留意点
- **biolord** は組合せ予測が構造的に加法であるため、Baseline Audit では「原著手法と Additive-Single が 0-unseen で一致すること」自体が確認事項になる。
  1/2-unseen では biolord が未知遺伝子の単独効果を予測して加算する。
- **GenePert** の二重摂動予測は埋め込み和の正規化により、予測単独効果のスカラー倍の和（純粋な和ではない）。分割は条件単位 5-fold で、
  ctrl が test 側に入る fold がある（その fold での対照平均の扱いはユーザー判断が必要）。
- **SAMS-VAE** の IWELBO のように加法モデルに定義できない尺度について、v0.2 の判定語彙に該当がない（`docs/phase1_report.md` §11-4）。
- **scGenePT / SC-MAMBA2** は cell-gears 0.0.2（GO フィルタなし）の分割を使う。04 scGPT・03 AttentionPert と同じ分割である可能性が高い（未確認）。
- 6 候補とも原著で加法モデルとの比較をしていない（SAMS-VAE の Fig. 9 は手選びの 4 組合せのみの定性的比較）。

## 4. コホートを拡大する場合の影響
- 採用すると分母が 11 → 最大 17 になる。Phase 5 の集計では初期 11 と追加分を区別して報告する案。
- 追加候補はいずれも Norman を使用し、GEARS 系の分割が多い。GPU 負荷は scGenePT 以外は小さい。
