# 13 biolord — 主要比較と解析方針の事前指定（Baseline Audit 実行前、2026-12-10 記入）

本ファイルは biolord / GEARS / 加法モデルのいずれの数値も得る前に記入した（experiment_plan v0.3 §7.2–7.3, §8）。

## 主要比較（原著の主張の根拠）
- 図表: Extended Data Fig. 2b（Norman 2019, GEARS simulation split seed 1–5, 2 遺伝子摂動）と本文 Results 第 4 段落の数値。
- 尺度: top-20 non-zero DE 遺伝子の MSE を GEARS No-perturbation の同サブグループ平均 MSE で割った「正規化 MSE」（低いほど良い。平均の比）。
- サブグループ: combo_seen0（2 unseen of 2）/ combo_seen1（1 unseen of 2）/ combo_seen2（0 unseen of 2）。
- 主張 C1: biolord は 3 サブグループすべてで GEARS より正規化 MSE が低い（本文: 0.50 vs 0.53, 0.35 vs 0.39, 0.20 vs 0.28）。
- unseen_single（1 遺伝子）は多重摂動ではないため副次扱い（再現値のみ記録）。

## biolord の設定（事前指定）
- 主: `norman_optimal_config.py` の値 + `latent_lr = 0.1`（SI Table 12 と `utils/parameters_norman.py` が一致）+ `unknown_attribute_penalty = 1e4`（`parameters_norman.py`）。model seed 42。
- 副: `latent_lr = 0.01`（`norman_optimal_config.py` の値）。どちらが報告値を生んだかは未確認のため両方報告し、報告値に近い方を選んで主とすることはしない。

## Baseline Audit
- A = biolord（主設定）, B* = GEARS（原著唯一の比較手法、再現値）, D ∈ {Additive-Single, Additive-Regression}（別々に判定）。
- 学習情報範囲: 主 = GEARS train（biolord 表記 `train`）、副 = train+val（biolord 表記 `train`+`test`）。mode="set"（biolord・GEARS とも摂動の向きをモデル上区別しない。評価は原著の条件リストどおり `A+ctrl` と `ctrl+A` を別条件として行う）。
- 比較は D の適用可能条件集合上で、全手法を同じ集合で再集計。部分集合の正規化分母は本研究で再実行した GEARS no_perturb の同集合平均（原著 pickle は部分集合の値を持たないため）。全条件での値は原著分母で別に表示。
- 不確かさ: split が 5 → 各 split の集計値の差 Δ_s（M = −正規化 MSE、Δ = M(A) − M(D)）を単位とし、5 split 間の t 区間（95%）。biolord の model seed は 1 つ（原著どおり）。同じ test 条件が複数 split に現れることを記録する。
- 多重比較: 主要比較は combo_seen2（加法モデルが適用可能な唯一の 2 遺伝子サブグループと Phase 1 で判明）× 2 加法モデル × 2 情報範囲。seen0/seen1 は適用可能 0 件の見込み（→ 判定不能（加法比較不能））。

## §5.5 biolord の特殊性に関する解析（事前指定）
- 条件ごとに biolord の予測と Additive-Single（train / train+val）の予測の差（全遺伝子・DE 遺伝子の最大絶対差、予測間 MSE）を計算する。一致すると仮定しない。
- biolord の各単独効果の出所（train 単独の観測平均 / デコーダ予測）を条件ごとに記録する。
- 副解析: biolord の「モデル推定単独効果」（デコーダ出力）だけで加算した予測（ŷ_A^model + ŷ_B^model − ctrl）と、観測単独効果との差（train 単独での再構成誤差）を報告する。
