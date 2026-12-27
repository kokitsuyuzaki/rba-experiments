# Phase 3 報告書 — Baseline Audit と暫定 Claim Audit

最終更新: 2026-12-21
対象: 監査コホート 17 論文
判定基準: `docs/experiment_plan.md` v0.3 §5（加法モデルの適用）, §7（不確かさ）, §8（判定基準）— いずれも実験前に事前登録
論文別の詳細と出典: `docs/audits/NN_<Method>.md`、数値表: `results/NN_<Method>/{baseline_audit*,claims*}.tsv`

本報告書は **RQ2（加法モデル追加による順位の変化）** と **RQ3（原著の優位性の主張が維持されるか）** に対応する。
計画 §8.3 のとおり、Phase 3 時点の Claim Audit は**暫定**である（15 scGenePT と 06 GeneCompass のみ、追加実行の余地がないため確定と記載）。

---

## 1. 判定の前提（計画 §8.1）

- A = 原著の提案手法（原則として**再現値**。再現できていない場合は判定不能とし、報告値との比較は副次に回す）
- B\* = 原著の比較手法のうち再現値で最良のもの
- D ∈ {Additive-Single, Additive-Regression} — **2 種を独立に判定する**。test 上で良い方を選ばない
- 比較は D の適用可能条件集合の上で行い、**A と B\* も同一の部分集合で再集計する**
- 主解析の学習情報範囲は train、train+val は感度解析
- 同等性マージンは設定していないため、「統計的に明確な差がない」ことを「同等」とは書かない

## 2. 加法モデルの適用可能性（RQ2 の前提）

Additive-Single は「両方の単独摂動が学習範囲で観測されており、かつ学習範囲に対照がある」条件にのみ適用できる。
GEARS 系の simulation 分割を使う論文では、これは実質的に **combo_seen2（2/2 seen）サブグループに限られる**。

| # | 手法 | 適用可能な評価単位 | 適用条件数 / 全条件数（train） |
|---|---|---|---|
| 01 | CPA | OOD 組合せ全体 | **131 / 131（100%）** |
| 02 | GEARS | combo_seen2 のみ | 9–15 / split（seen1・seen0 は 0 件） |
| 03 | AttentionPert | seen 2/2 のみ | 72 / 96 |
| 04 | scGPT | combo_seen2 のみ | 14 / 116（全 test 条件の 12%） |
| 05 | scFoundation | combo_seen2 のみ | 9 / 14（combo_seen2 内） |
| 06 | GeneCompass | seen2 のみ | 15 / 71 |
| 07 | AIDO.Cell | 0/2 Unseen 列のみ | 9 / 14 |
| 08 | Scouter | seen2（Single）、seen2/1/0（Regression） | Single 71/71・0/48・0/6、Regression 71/71・44/48・4/6 |
| 09 | scLong | Seen2/2 のみ | 14 / 18 |
| 10 | PertAdapt | seen2 のみ | 9 / 14 |
| 11 | TxPert | combo_seen2 のみ | 64 / 90 |
| 12 | scLAMBDA | 2/2 seen のみ | 157 / 193 |
| 13 | biolord | seen2 のみ | 64 / 90 |
| 14 | GenePert | Norman 全体 | Single 91/131（fold0 の 23 件は対照が test 側）、Regression 129/131 |
| 15 | scGenePT | seen 2/2 のみ | 14 / 18 |
| 16 | SC-MAMBA2 | Seen2 のみ | 14 / 18 |
| 17 | SAMS-VAE | 全評価単位 | **33 / 33（100%）** |

**この偏りは RQ2 の主要な所見である。** 多重摂動予測のベンチマークで最も注目されるサブグループ（片方または両方の単独摂動が未観測の組合せ = seen 0/2・1/2、unseen single）には、定義上 Additive-Single を適用できない。
17 論文中、全テスト条件に加法モデルを適用できたのは **01 CPA と 17 SAMS-VAE の 2 本のみ**である。
計画 §8.3 のとおり、適用できない条件に恣意的な値（未知遺伝子の効果 0 など）は代入していない。

## 3. 暫定 Claim Audit（計画 §8.3 の判定）

各論文の**主要な評価単位**における判定。サブグループ別・尺度別の全判定は `results/NN_*/claims*.tsv` を参照。

| # | 手法 | 主要評価単位 | Additive-Single | Additive-Regression |
|---|---|---|---|---|
| 01 | CPA | OOD 組合せ・DEG R²（中央値集計） | **逆転** | **逆転** |
| 02 | GEARS | Fig.2f 0/2 unseen (combo_seen2) の適用可能部分集合・正規化 MSE<sup>†</sup> | **逆転** | **逆転** |
| 03 | AttentionPert | seen 2/2・MSE と ρΔ | 評価尺度によって異なる | **逆転** |
| 04 | scGPT | combo_seen2・Pearson_delta (+de) | **逆転** | **逆転** |
| 05 | scFoundation | combo_seen2・MSE top20DE と frac_in_range | **逆転** | **逆転** |
| 06 | GeneCompass | C1–C4 | 判定不能（再現不能） | 判定不能（再現不能） |
| 07 | AIDO.Cell | Table 4 の 0/2 Unseen 列 | **逆転** | **逆転** |
| 08 | Scouter | seen2・NormMSE と 1−PCC | 明確な差なし | 明確な差なし |
| 09 | scLong | Seen2/2 | 判定不能（再現未完了） | 判定不能（再現未完了） |
| 10 | PertAdapt | Overall・seen2 | 判定不能（再現未完了） | 判定不能（再現未完了） |
| 11 | TxPert | Fig.3B/11 Both | 判定不能（再現不能） | 判定不能（再現不能） |
| 12 | scLAMBDA | 2/2 seen・PCC と W2 | 評価尺度によって異なる | 評価尺度によって異なる |
| 13 | biolord | seen2・nMSE | 明確な差なし | **逆転** |
| 14 | GenePert | Norman・RMSE と r | 評価尺度によって異なる | **逆転** |
| 15 | scGenePT | seen 2/2・Pearson ΔTop20 | **逆転** | **逆転** |
| 16 | SC-MAMBA2 | Seen2 | 判定不能（再現不能） | 判定不能（再現不能） |
| 17 | SAMS-VAE | ATE-Pearson（全 f） | **逆転** | **逆転** |

### 3.1 判定の内訳

| 判定 | Additive-Single | Additive-Regression |
|---|---|---|
| 逆転 | 7（01, 02, 04, 05, 07, 15, 17） | 10（01, 02, 03, 04, 05, 07, 13, 14, 15, 17） |
| 優位性維持 | 0 | 0 |
| 優位性縮小 | 0（主要単位として。12 の W2 では該当） | 0（同左） |
| 明確な差なし | 2（08, 13） | 1（08） |
| 評価尺度によって異なる | 3（03, 12, 14） | 1（12） |
| 判定不能 | 5（06, 09, 10, 11, 16） | 5（同左） |
| **合計** | **17** | **17** |

内訳（初期 11 / 追加 6 の別）:
- 初期 11（01–11）: Single は 逆転 5・明確な差なし 1・尺度による 1・判定不能 4、Regression は 逆転 6・明確な差なし 1・判定不能 4。
- 追加 6（12–17）: Single は 逆転 2・明確な差なし 1・尺度による 2・判定不能 1、Regression は 逆転 4・尺度による 1・判定不能 1。

**判定不能 5 本の理由は再現の不成立であり、加法モデルの性能とは無関係である**（06・11 は非公開、09・10 は計算資源によりユーザー判断で未学習、16 は実行したが再現できず）。分母 17 から除外していない。

### 3.2 計画 §8.3 の但し書きに従った留保

- 「単一指標で加法モデルが勝ったことだけを理由に、原著の全主張が否定されたとは判定しない」に従い、以下は**原著の主張全体が否定されたとは判定していない**:
  - **17 SAMS-VAE**: 原著の主根拠である Relative IWELBO は決定論的な加法予測に定義できないため「判定不能（評価尺度が加法モデルに定義不能）」。ATE-Pearson の 8 セルがすべて逆転でも、C1 全体の否定とはしない。
  - **04 scGPT・05 scFoundation・15 scGenePT・16 SC-MAMBA2**: 判定できたのは test 条件の 12%（04）、combo_seen2 のみ（05・15・16）であり、原著が主張した pooled 全条件での優位性そのものは加法比較不能。
  - **02 GEARS**（<sup>†</sup> 2026-12-27 追記、Phase 6 §3.1）: 判定できたのは Fig. 2f の 3 サブグループのうち 0/2 unseen（combo_seen2）のみ、かつその中の Additive-Single 適用可能部分集合（train 範囲で 5 split 合計 90 条件中 64 条件 = 71.1%、split あたり 47–94%）である。1/2 unseen・2/2 unseen は加法モデルを定義できず（適用 0 件）、**原著の主張の中心である未観測遺伝子を含む汎化そのものは加法比較不能**。機械可読な出力（`results/02_GEARS/claim_audit_provisional.tsv`）はすべて combo_seen2 上であり、これが正。初版の「Fig.2f 0/2 unseen・正規化 MSE」という記載は、Phase 2 の再現対象（Fig. 2f 全体）と Phase 3 の判定単位（combo_seen2 の適用可能部分集合）を同じ欄に書いたもので、判定単位を実際より広く読ませるものだった（`docs/phase6/gears_normalized_mse.md` §8.1）。
  - **07 AIDO.Cell**: 判定できたのは Table 4 の 4 列中 1 列・109 条件中 9 条件のみ。「AIDO.Cell が GEARS を上回る」という主張自体は再現値でも 4 列すべてで成立している。
- **01 CPA**: 原著は Norman で CPA の優位性を主張していない（linear と「on par」）。したがって「主張が覆った」のではなく、原著が「同程度」と評価した位置づけが、効果の和を取る加法モデルを並べると「CPA が劣る」に変わる、という結果である。原著の `linear` は 2 つの単独効果の**平均**であり、和より一貫して弱いことも記録した。
- **08 Scouter・13 biolord（Single）**: CI が 0 を含むため「明確な差なし」とした。同等性マージンを設定していないので「同等」とは書いていない。点推定での順位逆転は別欄に記録している（08 は Regression の 6 単位中 4 単位で順位逆転・非有意）。

## 4. 主要な数値（適用可能条件上、A・B\* も同一部分集合で再集計）

| # | 尺度（向き） | A（再現値） | B\*（再現値） | Additive-Single | Additive-Regression |
|---|---|---|---|---|---|
| 01 | DEG R² ↑ | CPA 0.915 | linear 0.938 | 0.974 | 0.983 |
| 02 | 正規化 MSE ↓<sup>‡</sup> | GEARS 0.220 | — | 0.078 | 0.059 |
| 03 | MSE ↓ / ρΔ ↑ | AttentionPert 0.122 / 0.690 | — | 0.068 / 0.909 | 0.042 / 0.901 |
| 04 | Pearson_delta +de ↑ | scGPT 0.876 | GEARS 0.796 | 0.967 | 0.970 |
| 05 | MSE top20DE ↓ | scFoundation 0.0784 | GEARS 0.0929 | 0.0321 | 0.0184 |
| 06 | Top20 DE MSE ↓ | （未実行） | GEARS 0.175 | 0.043 | 0.047 |
| 07 | MSE ↓ | AIDO.Cell 0.078 | GEARS 0.212 | 0.032 | 0.018 |
| 08 | NormMSE ↓ (seen2) | Scouter 0.065 | — | 0.089 | 0.066 |
| 09 | MSE ↓ (Seen2/2) | （未実行） | — | 0.058 | 0.028 |
| 10 | MSE ↓ (seen2) | （未実行） | — | 0.033 | 0.019 |
| 11 | Pearson Δ ↑ | （未実行） | General 0.918 | 0.918 | 0.914 |
| 12 | PCC_HVG ↑ / W2_HVG ↓ | scLAMBDA 0.867 / 13.26 | — | 0.897 / 16.89 | 0.907 / 16.84 |
| 13 | nMSE ↓ (seen2) | biolord 0.0964 | GEARS（劣） | 0.0906 | 0.0674 |
| 14 | RMSE ↓ / r ↑ | GenePert 3.73 / 0.871 | — | 4.16 / 0.886 | 3.46 / 0.904 |
| 15 | Pearson ΔTop20 ↑ | scGenePT 0.879 / 0.891 | scGPT 0.826 | 0.967 | 0.970 |
| 16 | pearson_delta / de ↑ | SC-MAMBA2 0.604 / 0.740 | — | 0.908 / 0.967 | 0.901 / 0.970 |
| 17 | ATE-Pearson ↑ | SAMS-VAE 0.670–0.714 | CVAE 0.689–0.720 | 0.885 | 0.834–0.885 |

↑ は大きいほど良い、↓ は小さいほど良い。06・09・10・11・16 の A 列は再現値が無いため判定不能であり、これらの行は**比較ではなく参考値**である。

<sup>‡</sup> 2026-12-27 追記（Phase 6 §3.1）: 02 の正規化 MSE は、`mse_top20_de_non_dropout`（評価遺伝子 `adata.uns['top_non_dropout_de_20']`）を、**再現した No-Perturb 5 run の全 combo_seen2 条件平均 0.6478**（原著 Fig. 2f と同一の定数）で割り、split ごとに条件単位平均を取ってから 5 split 平均したものである。正規化 MSE は `cell-gears` パッケージには存在せず、作図側（`GEARS_misc/paper/Fig2f.ipynb` セル 11–13）にのみ定義される。本研究側の規約は `scripts/papers/02_GEARS/analyze.py` L99–105・L258–262 と `docs/audits/02_GEARS.md` §6.3 に記録されている。評価遺伝子 3 通り × 分母 3 通り × 集計順序 2 通りの全組合せの検証は `docs/phase6/gears_normalized_mse.md`、機械可読な値は `results/phase6/02_GEARS/norm_mse_all_combinations.tsv`。**この 3 値は元データから再現でき、修正は不要である**（再計算値 0.220115 / 0.078104 / 0.059194、最大相対差 0.33% = 丸め）。

### 4.1 Additive-Single が負けた例

加法モデルが常に勝つわけではない。以下は原著手法のほうが点推定で良かった箇所である:
- **08 Scouter** seen2 NormMSE: Scouter 0.065 < Additive-Single 0.089（ただし CI は 0 を含む）
- **12 scLAMBDA** W2_HVG: scLAMBDA 13.26 < 加法 16.84–16.89（Wasserstein-2 距離では原著手法が明確に良い）
- **14 GenePert** RMSE: GenePert 3.73 < Additive-Single 4.16（r では加法が上回り、尺度によって判定が割れる）
- **03 AttentionPert** MSE: Additive-Single の優位は非有意（CI [−0.113, 0.006]）
- **13 biolord** seen2: Additive-Single との差は −0.006 [−0.016, 0.004] で明確な差なし

## 5. 不確かさについての留保（計画 §7）

- CI は条件単位の対応付き bootstrap を主とし、遺伝子クラスター bootstrap を感度解析として併記した。
- **05 scFoundation**: train 範囲（n=9）の遺伝子クラスター bootstrap CI は 0 をまたぐ。条件数が少ないことによる不確かさとして記録した。
- **14 GenePert**: Regression の有意性は条件 bootstrap では有意、遺伝子クラスター bootstrap では非有意。
- **16 SC-MAMBA2**: seed SD が 0.05–0.13 と大きく、再現値自体の信頼性が低い。
- **15 scGenePT**: single と seen 0/2 では、原著の主張する差より seed SD のほうが大きい。
- **07 AIDO.Cell・05 scFoundation・04 scGPT**: CI は学習乱数や split の変動を含まない（1 split あるいは少数 seed）。
- 多重比較補正は論文内で適用した箇所のみ記載している（17 SAMS-VAE は Holm 補正後 p ≤ 0.0009）。

## 6. ユーザー判断として記録した事項

| 日付 | 事項 | 判断 | 影響 |
|---|---|---|---|
| 2026-12-10 | コホートを 17 論文に拡大 | 承認 | 分母 17 |
| 2026-12-10 | 非商用学術ライセンスへの同意、ログイン要の取得元を使わない | 方針確定 | 03 の補助ファイルを公式コードで再生成 |
| 2026-12-11 | 06 GeneCompass 埋め込みの独自再生成 | 実施しない | 06 は判定不能（再現不能）で確定 |
| 2026-12-11 | 11 TxPert を公開 KG で再学習 | 実施しない | 11 は判定不能（再現不能）で確定 |
| 2026-12-11 | 12 scLAMBDA 条件での GEARS・scGPT 再実行 | 実施しない | B\* は GenePert 再実装のまま |
| 2026-12-12 | 05 scFoundation 本学習を原著設定どおり実施（約 94 GPU h） | 実施 | 96.5 GPU h で完了 |
| 2026-12-16 | 09 scLong 本学習（≈173–860 GPU h） | 実施しない | 09 は判定不能（再現未完了） |
| 2026-12-16 | 10 PertAdapt 本学習（≈97–485 GPU h） | 実施しない | 10 は判定不能（再現未完了） |

統括エージェントの判断として記録した未実施項目（GPU 時間優先）: 07 の scFoundation+GEARS 行（約 35 h）と残り 3 ハイパーパラメータ設定（各約 35 h）、15 の残り 4 変種（約 46 h）、16 の 30 epoch 単一 GPU 再実行（約 27 h）、03 の CPA/GEARS 再実行。いずれも理由を論文別報告書に記録した。

## 7. ユーザーの判断が必要な事項

1. Phase 4（Metric Audit / Ablation Audit）および Phase 5（統合解析）を実施するか。本指示では Phase 4 を実施しないと明記されているため着手していない。
2. `docs/phase2_report.md` §6 の未確認事項のうち、追加計算で解消しうる 2 件（07 の対照細胞割り当て乱数の切り分け ≈2.2 GPU h、16 の 30 epoch 再実行 ≈27 GPU h）を実施するか。
3. 実験が完了したため、AWS 費用の後始末（EBS 縮小 → S3 退避 → インスタンス終了）に着手してよいか。各操作は実施時に改めて承認が必要。

## 8. 次の作業の提案

- ChatGPT によるレビューを受け、`docs/revision_notes.md` に反映する。
- Phase 5 の集計項目（計画 §10）のうち、本報告書では §3.1 の判定別内訳までを示した。再現状況別の内訳は `docs/phase2_report.md` §3 にある。残りの集計（原著で加法比較があった割合など）は Phase 5 で行う。
