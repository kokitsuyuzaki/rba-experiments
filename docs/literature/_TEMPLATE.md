# [ID] [Method] — Literature Audit (Phase 0)

> Status: Phase 0 (desk research only; no code run, no data downloaded)
> Auditor: Claude Code subagent / Date: YYYY-MM-DD
> Rule: 確認できない情報は「未確認」と書き、推測で補完しない。各項目に出典（節・Figure・Table・Supplementary・コードのファイル名/行）を付す。

## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | | |
| Authors | | |
| Year / Venue | | |
| DOI | | |
| Preprint (if any) | | |
| Official code | | |
| Code license / last commit | | |

## 2. Method overview（提案手法の概要, 3–6行）

## 3. Original claims（原著の主要な主張、特に多重摂動予測に関するもの。可能なら原文を短く引用）

## 4. Multi-gene perturbation benchmark: target Figures / Tables
| Figure/Table | 内容 | データセット | 指標 | 比較手法 |
|---|---|---|---|---|

多重遺伝子摂動を定量評価していない場合は、その根拠をここに明記する（対象から削除はしない）。

## 5. Datasets
| Dataset | 取得元(URL/accession) | 摂動方式 | 細胞種/セルライン | 単独摂動数 | 多重摂動組合せ数 | 細胞数 | 推定サイズ | 出典 |
|---|---|---|---|---|---|---|---|---|

## 6. Preprocessing
- 遺伝子フィルタリング:
- 正規化・変換:
- HVG数 / 遺伝子数:
- その他:

## 7. Data split
- 方式（例: GEARS simulation split, combo seen0/1/2, cell-line split 等）:
- train/val/test の構成:
- 単独摂動がtrainに含まれるか（Additive-Single適用可能性に直結）:
- seed / 反復:

## 8. Baselines / comparison methods
| 手法 | 学習条件 / ハイパーパラメータ | 出典 |
|---|---|---|

## 9. Hyperparameters of the proposed method（設定・選択方法）

## 10. Metrics
| 指標 | 定義（対照・平均・DEG選択等） | 評価対象遺伝子 | 集計方法 | 出典 |
|---|---|---|---|---|

## 11. Replicates, seeds, statistical tests

## 12. Ablations
- 内容:
- 非加法効果を学習する構成要素を除いた比較の有無:

## 13. Additive model comparison
- 原著に加法モデル（単独効果の和 / no-perturbation / mean baseline 等）との比較はあるか:
- ある場合の結果:

## 14. Basis of superiority claim（原著が優位性を判断した根拠）

## 15. Availability
| 対象 | 公開状況 | URL | 推定サイズ |
|---|---|---|---|
| Code | | | |
| Processed data | | | |
| Pretrained weights | | | |
| Split files | | | |
| Reported raw numbers (source data) | | | |

## 16. Reproducibility assessment（Phase 0時点の見込み）
- 再現の見込み: 高 / 中 / 低 / 不明
- 主な障害:
- 必要計算資源の見積り（GPU VRAM, 学習時間, RAM, ストレージ）と根拠:
- 環境（Python / PyTorch / CUDA / 主要ライブラリのバージョン、原著指定）:

## 17. Additive baseline applicability（Phase 0時点の見込み）
- Additive-Single:
- Additive-Regression:
- 想定される適用不能条件:

## 18. Unconfirmed items（未確認事項）

## 19. Notes / candidate related papers / future research candidates

## 20. Sources consulted
