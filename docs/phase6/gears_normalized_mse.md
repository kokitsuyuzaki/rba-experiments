# Phase 6 §3.1 — 02 GEARS 正規化 MSE の集計値の不一致の解消

作成: 2026-12-27 / 担当: Phase 6 §3.1 サブエージェント / CPU のみ（GPU 未使用、再学習なし）
補助コード: `scripts/papers/02_GEARS/phase6_norm_mse.py`（新規）
出力: `results/phase6/02_GEARS/`（`norm_mse_all_combinations.tsv`, `norm_mse_per_seed.tsv`, `norm_mse_vs_documented.tsv`, `claim_recheck.tsv`, `unit_terminology.tsv`, `unit_terminology_trainval.tsv`, `combo_seen2_single_missing.tsv`, `final_values.json`）

---

## 0. 結論（先に要約）

1. **`docs/phase3_report.md` §4 の 3 値（0.220 / 0.078 / 0.059）は元データから再現できる。** 規約を 3 軸（評価遺伝子 3 通り × 正規化分母 4 通り × 集計順序 2 通り = 24 組合せ）に分解して全列挙したところ、**評価遺伝子と分母の組合せはただ 1 通り（`top_non_dropout_de_20` × Fig.2f の定数）だけが 3 値を同時に再現する**（最大相対差 0.33%、丸め誤差のみ。集計順序はこの分母が定数であるため「比の平均」「平均の比」どちらでも同じ値になる）。
2. Phase 5 §8.1 の 2 で「3 値を同時に再現する組合せは無かった」となったのは、**列挙した分母の候補に公式規約（Fig.2f の定数）が入っていなかった**ことと、**Phase 5 の再計算コードが `pivot_table` の既定 `aggfunc='mean'` により train と trainval の 2 つの情報範囲を黙って平均していた**ことの 2 つが原因である（§4）。規約自体は `scripts/papers/02_GEARS/analyze.py` と `docs/audits/02_GEARS.md` §6.3 に記録されていた。
3. したがって**旧報告値の修正は不要**である。本報告では規約を 3 軸すべてについて明示したうえで、同じ値を最終報告値として採用する（§5）。
4. **判定（逆転）は変わらない。** 評価遺伝子 3 通り × 生／正規化 × train／train+val × 加法モデル 2 種の **24 行すべてで 95% t 区間が 0 を含まず、5 split すべての per-split 差が同符号**である（§6）。
5. 「0/2 unseen と combo_seen2 は両方の摂動遺伝子が既知という意味で対応する」というユーザーの指摘は、**原著の分割ラベルの水準（= train ∪ val の遺伝子集合）では厳密に成り立つ**。しかし **train のみを学習範囲としたときは 90 条件中 26 条件（28.9%）で成り立たない**（構成遺伝子の単独摂動が val にある）。この 3 つの水準は別物であり、混同していないことを件数で確認した（§7）。

---

## 1. 原著 GEARS の公式評価関数

### 1.1 インストール済みパッケージ（本監査が実行したもの）
- 環境: `/data/conda/envs/rba-gears`、`cell-gears` **0.1.1**（`gears/version.py` の `__version__ = '0.1.1'`）。
- `mse_top20_de_non_dropout`（Fig. 2f の実体）: `gears/inference.py` の **`non_dropout_analysis`（L229–356）**。
  - 評価遺伝子: **L261** `de_idx = [geneid2idx[i] for i in adata.uns['top_non_dropout_de_20'][pert2pert_full_id[pert]]]`（条件ごとに 20 遺伝子）。
  - 値: **L352–354**（`metric2fct` の `mse` 分岐）`val = mse(pred.mean(0)[de_idx] - ctrl[0][de_idx], truth.mean(0)[de_idx] - ctrl[0][de_idx])` → `pert_metric[pert]['mse_top20_de_non_dropout']`。ctrl が両辺で打ち消すため、delta の MSE と生の発現値の MSE は同値。
  - **条件内平均 → 条件間平均**の順である点が重要（細胞単位ではなく条件単位の平均）。
- サブグループ集計: `gears/gears.py` **L634–656**（`## deeper analysis` ブロック）。`subgroup['test_subgroup'][name]` の条件リストについて `out_non_dropout[pert][m]` を集め（**L650**）、**L654** `np.mean(...)`（条件数による重み付けのない単純平均）。これが wandb の `test_combo_seen2_mse_top20_de_non_dropout` になる（**L656**）。
- `mse_de`: `gears/inference.py` の **`compute_metrics`（L63–119）**。評価遺伝子は `batch.de_idx`、すなわち `gears/pertdata.py` **L576–577** の `adata_.uns['rank_genes_groups_cov_all'][...][:num_de_genes]` の**上位 20**（`num_de_genes = 20` は L557）。dropout 除外なし。
- `mse`: 同じく `compute_metrics`、**全遺伝子（Norman で 5,045）**。

### 1.2 正規化 MSE は原著パッケージには無い
- **`cell-gears` 0.1.1 のソースには、No-Perturb（あるいは何らかの基準）で MSE を割る処理は存在しない。** `gears/*.py` 全体に対して `normal` を検索しても、該当するのは `nn.init.xavier_normal_`（`model.py` L98, 99, 108, 109）と前処理の `normalize_total` のみで、評価の正規化はない。
- 正規化は**図を作る側のコード**にある。`GEARS_misc/paper/Fig2f.ipynb`（ローカル: `/data/rba/cache/02_GEARS/src/GEARS_misc/paper/Fig2f.ipynb`）が論文 Fig. 2f を生成したことは Phase 2 で確認済み（`docs/audits/02_GEARS.md` §2）。その**セル 11–13** が定義である:

```python
# cell 11
normalize = dict(out[out.method == 'No-Perturb'].groupby('category')['Top 20 DE MSE'].agg(np.mean))
# cell 12
norm = []
for i in out[['category', 'Top 20 DE MSE']].values:
    norm.append(i[1]/normalize[i[0]])
# cell 13
out['Normalized MSE of Top 20 DE Genes'] = norm
```

  - 分子は `test_<subgroup>_mse_top20_de_non_dropout`（セル 7 の `metrics`）、すなわち §1.1 の run 単位・サブグループ単位の値。
  - 分母は **`No-Perturb` の 5 run についてのサブグループ別平均**。サブグループごとに**定数が 1 つ**であり、run ごとには変わらない。
  - run ごとに比を取り（セル 12）、その後 `sns.pointplot`（セル 15）が run 間平均を取る。分母が定数なので「比の平均」と「平均の比」は数学的に一致する。
- 論文側の定義: Phase 0 文献監査（`docs/literature/02_GEARS.md` §10）は SI Table 1 に「上記 MSE を No-perturb の MSE（カテゴリ別・seed 平均）で除算」と記録している。これは上のコードと整合する。**ただし SI PDF は本作業時点でディスク上に無く、本作業では SI Table 1 の文言を再検証していない（未確認）。** 本報告が一次資料として確認したのは Fig2f.ipynb のコードである。
- 本文の記述は改善率（`-32.4 / -47.2 / -53.8 %`）としてのみ現れ、正規化 MSE の絶対値は本文・SI に数表として示されていない（Fig. 2f は図のみ。`docs/audits/02_GEARS.md` §5.2 の「報告値は図の目視読み取り」）。

### 1.3 本研究側のコード
- `scripts/papers/02_GEARS/analyze.py`:
  - **L99–105 `fig2f_table`**: 上記 Fig2f.ipynb と同一の規約で `norm`（サブグループ別定数）を作る。docstring に "exactly as GEARS_misc/paper/Fig2f.ipynb" と明記。
  - **L258–262**: 適用可能部分集合上の値を `norm` の定数で割る。コメント「normalised with the Fig. 2f constant (mean No-Perturb MSE over the full subgroup, reproduced runs)」。出力が `results/02_GEARS/reported_reference_additive.tsv`。
- `docs/audits/02_GEARS.md` §6.3 L115 にも「正規化 MSE は Fig. 2f の定数（全 combo_seen2 の No-Perturb 平均 0.648）で割った値」と書かれている。
- **すなわち規約は記録されていた。** Phase 5 §8.1 の 2 の「報告書にもコードにも記録されていない」という記述は誤りである（§4 で原因を述べる）。

---

## 2. 3 軸の分解と全組合せ

`scripts/papers/02_GEARS/phase6_norm_mse.py` で、以下の 3 軸を独立に振って全組合せを計算した。入力は既存の予測・評価結果のみ（`/data/rba/runs/02_GEARS/{gears,no_perturb}_seed{1..5}/test_metrics_per_condition.tsv` と `results/02_GEARS/additive/`）。再学習は行っていない。

### 軸 1: 評価対象遺伝子（原著コードに実在するもののみ）
| 記号 | 遺伝子集合 | 列名 | 出典 |
|---|---|---|---|
| G1 | `adata.uns['top_non_dropout_de_20']`（条件別 20 遺伝子） | `mse_top20_de_non_dropout` | `inference.py` L261, L352–354 |
| G2 | `adata.uns['rank_genes_groups_cov_all'][:20]`（条件別 20 遺伝子、dropout 除外なし） | `mse_de` | `pertdata.py` L557（`num_de_genes = 20`), L576–577 → `inference.py` L63–119 |
| G3 | 全遺伝子（5,045） | `mse` | `inference.py` L63–119 |

`deeper_analysis` の `de_idx_50/100/200`（`inference.py` L393–395）は MSE を出力しない（`mse` を含むキーが存在しない）ため、MSE の評価遺伝子としては実在しない。

### 軸 2: 正規化の分母
| 記号 | 定義 | 値（G1） |
|---|---|---|
| **D1** | **Fig.2f の公式規約**: No-Perturb 5 run × **全 combo_seen2 条件**のサブグループ平均の、run 間平均（サブグループごとの定数） | **0.647798** |
| D2 | 適用可能部分集合上の No-Perturb（**seed ごと**に変わる） | seed 依存 |
| D3 | 適用可能部分集合上の No-Perturb の 5 seed 平均（定数） | 0.680426 |
| D4 | 全 combo_seen2 条件上の No-Perturb（**seed ごと**） | seed 依存 |

- 「真の Δ の二乗和で割る」形式の分母は、**原著コードにも本研究のコードにも存在しない**（`cell-gears` 0.1.1 と `analyze.py` を検索して確認）。推測で追加していない。
- 「control の MSE で割る」は、GEARS では No-Perturb（= 予測が対照細胞そのもの）がまさにそれに当たるため、D1–D4 がこれを兼ねる。

### 軸 3: 集計順序
- **比の平均 (mean-of-ratios)**: seed ごとに（分子 ÷ 分母）→ 5 seed 平均。
- **平均の比 (ratio-of-means)**: 分子の 5 seed 平均 ÷ 分母の 5 seed 平均。
- 分母が定数（D1, D3）のときは両者が一致する。

分子の条件集合は、`docs/phase3_report.md` §4 と `docs/audits/02_GEARS.md` §6.3 と同じ「combo_seen2 の加法モデル適用可能部分集合（train 範囲、seed ごとに 15/15/9/12/13 条件）」で固定した。

### 2.1 旧報告値 3 値（0.220 / 0.078 / 0.059）との照合

`results/phase6/02_GEARS/norm_mse_vs_documented.tsv`（24 行）。最大相対差の小さい順に上位を示す。

| 評価遺伝子 | 分母 | 集計順序 | GEARS | Add-Single | Add-Regression | 最大相対差 | 1% 以内 |
|---|---|---|---|---|---|---|---|
| **G1 `top_non_dropout_de_20`** | **D1 Fig.2f 定数** | **比の平均** | **0.220115** | **0.078104** | **0.059194** | **0.33%** | **○** |
| G1 | D1 Fig.2f 定数 | 平均の比 | 0.220115 | 0.078104 | 0.059194 | 0.33% | ○ |
| G1 | D4（全 seen2・seed 別） | 平均の比 | 0.220115 | 0.078104 | 0.059194 | 0.33% | ○ |
| G1 | D4 | 比の平均 | 0.220718 | 0.077647 | 0.057881 | 1.90% | × |
| G1 | D3（部分集合・定数） | 比の平均 = 平均の比 | 0.209560 | 0.074359 | 0.056355 | 4.75% | × |
| G1 | D2（部分集合・seed 別） | 平均の比 | 0.209560 | 0.074359 | 0.056355 | 4.75% | × |
| G1 | D2 | 比の平均 | 0.214610 | 0.074777 | 0.055271 | 6.32% | × |
| G2 `rank_genes_groups_cov_all[:20]` | D1 | 比の平均 | 0.222658 | 0.080049 | 0.054564 | 7.52% | × |
| G2 | D1 | 平均の比 | 0.222658 | 0.080049 | 0.054564 | 7.52% | × |
| G2 | D4 | 平均の比 | 0.222658 | 0.080049 | 0.054564 | 7.52% | × |
| G2 | D4 | 比の平均 | 0.222205 | 0.080382 | 0.053711 | 8.96% | × |
| G2 | D3 / D2 | （3 通り） | 0.2132–0.2149 | 0.0762–0.0767 | 0.0516–0.0523 | 11.4–12.5% | × |
| G3 全遺伝子 | D1–D4 | （各通り） | 0.5622–0.6220 | 0.2063–0.2282 | 0.1673–0.1851 | 156–214% | × |

- **G1 × D1 の 1 通りだけが 3 値を同時に 1% 以内（実際には 0.33% 以内）で再現する。** 0.220115 → 0.220、0.078104 → 0.078、0.059194 → 0.059 であり、差は小数第 3 位への丸めだけである。
- D4 の「平均の比」は数値が D1 と一致するが、これは偶然ではない。分母が定数 D1 の場合の「平均の比」と、seed 別分母 D4 の「平均の比」は、どちらも（分子の seed 平均）÷（No-Perturb の全 seen2 条件・seed 平均）になるため同一式になる。したがって規約として区別すべきは D1（公式）であり、D4 は同じ値を別の書き方で得たものにすぎない。
- G1 の生の値も `docs/audits/02_GEARS.md` §6.3 L121 と一致する: GEARS 0.142590（報告 0.143）、Additive-Single 0.050596（0.051）、Additive-Regression 0.038345（0.038）、No-Perturb 0.680426（0.680）。

---

## 3. 旧報告値と修正値の対照表

| 指標 | 旧報告値（`docs/phase3_report.md` §4 / `docs/audits/02_GEARS.md` §6.3） | 本作業の再現値（採用値） | 差 | 修正の要否 |
|---|---|---|---|---|
| 正規化 MSE, GEARS | 0.220 | 0.220115 | +0.000115（+0.05%） | **不要**（丸め） |
| 正規化 MSE, Additive-Single | 0.078 | 0.078104 | +0.000104（+0.13%） | **不要**（丸め） |
| 正規化 MSE, Additive-Regression | 0.059 | 0.059194 | +0.000194（+0.33%） | **不要**（丸め） |
| 正規化 MSE, No-Perturb | 1.050 ± 0.241 | 1.050367 | +0.000367 | 不要 |
| 生 `mse_top20_de_non_dropout`, GEARS | 0.143 | 0.142590 | −0.00041 | 不要（丸め） |
| 生, Additive-Single | 0.051 | 0.050596 | −0.00040 | 不要（丸め） |
| 生, Additive-Regression | 0.038 | 0.038345 | +0.00035 | 不要（丸め） |
| Fig.2f 正規化定数（combo_seen2） | 0.648 | 0.647798 | −0.0002 | 不要（丸め） |

**旧報告値に数値の誤りはない。修正すべきは数値ではなく「規約が報告書 §4 の表に書かれていなかった」という記載上の欠落であり、§5 がそれを補う。**

一方、**修正を要するのは Phase 5 側の記述である**（`docs/phase5_report.md` §8.1 の 2、および `results/phase5/t13b_02gears_normalised_mse_variants.tsv`）。同ファイルの 12 行はいずれも規約として不適切な計算の産物であり、最終報告値として採用してはならない。訂正文案は §8.2 に示す。

---

## 4. Phase 5 で再現できなかった原因

`notebooks/24_IntegratedAnalysis.ipynb` の該当セル（`t13b_02gears_normalised_mse_variants.tsv` を生成するセル）を読み、Phase 5 の 4 通りの数値を本作業で完全に再現したうえで、原因を 2 つ特定した。

**原因 A: 分母の候補に公式規約（D1）が無かった。**
Phase 5 は入力として `results/02_GEARS/baseline_audit_subset_values.tsv` だけを読んだ。このファイルは**適用可能部分集合上の値しか持たない**ため、そこから作れる分母は D2・D3 に限られる。Fig.2f の定数 D1 は全 combo_seen2 条件が必要で、`results/02_GEARS/fig2f_per_seed.tsv` 側にある。なお、D1 で正規化した 3 値そのものは **`results/02_GEARS/reported_reference_additive.tsv` に機械可読な形で保存済み**（0.22011475572994038 / 0.07810409891928882 / 0.059193558591152017）であり、このファイルを参照していれば一致は即座に確認できた。

**原因 B: `pivot_table` が train と trainval を黙って平均した。**
Phase 5 のコードは

```python
piv = m.pivot_table(index=["additive_model", "seed"], columns="method", values="value")
```

としており、`scope` を index にも絞り込みにも入れていない。`baseline_audit_subset_values.tsv` は `scope ∈ {train, trainval}` の両方を含むため、`pivot_table` の既定 `aggfunc='mean'` が **2 つの情報範囲の値を平均した 10 行**を作っている（本来は 20 行）。さらに GEARS 列については `block = piv`（`additive_model` で絞らない）としているため、Additive-Single ブロックと Additive-Regression ブロックの両方にまたがる平均にもなっている。

この 2 点から、Phase 5 の 4 値は次のように正確に再現できる（本作業で数値一致を確認）:

| Phase 5 の値 | 本作業での再現 | 内容 |
|---|---|---|
| GEARS 比の平均 0.2312 | 0.2312 | D2、train と trainval を平均した 10 行 |
| GEARS 平均の比 0.2283 | 0.2283 | 同上 |
| Add-Single 比の平均 0.0747 | 0.0747 | 同上 |
| Add-Regression 比の平均 0.0543 | 0.0543 | 同上 |

（参考: scope を分離して train のみにすると D2 比の平均は GEARS 0.2146 / Single 0.0748 / Regression 0.0553 になる。`results/phase6/02_GEARS/norm_mse_all_combinations.tsv` 参照。）

**所見**: Phase 5 §8.1 の 2 は「本研究自身の報告書にも規約の曖昧さが混入していた」と結論したが、実際には**規約は記録されており（§1.3）、曖昧だったのは §4 の表の脚注だけで、食い違いの実体は Phase 5 側の再計算の誤り**である。Phase 4A が指摘した「論文間で正規化 MSE の分母の規約が揃っていない」という横断的な問題そのものは有効であり、本件はその例ではない。

---

## 5. 最終報告値と採用した規約（3 軸すべて明記）

**最終報告値**（combo_seen2、加法モデル適用可能部分集合、train 範囲、5 split 平均）:

| 手法 | 正規化 MSE（採用値） | 生 `mse_top20_de_non_dropout` |
|---|---|---|
| GEARS | **0.2201** | 0.1426 |
| Additive-Single | **0.0781** | 0.0506 |
| Additive-Regression | **0.0592** | 0.0383 |
| No-Perturb | 1.0504 | 0.6804 |

**採用した規約**:

1. **評価対象遺伝子**: `adata.uns['top_non_dropout_de_20']`（条件ごとに 20 遺伝子。著者が全データで計算したものを全手法に同一に適用）。出典: `gears/inference.py` L261（`non_dropout_analysis`, L229–356）。値の定義は同 L352–354。
2. **正規化の分母**: Fig.2f の定数。**再現した No-Perturb 5 run それぞれについて、combo_seen2 の全 test 条件（19/16/19/18/18）の単純平均を取り、その 5 run 平均**を取る。combo_seen2 では **0.647798**。適用可能部分集合ではなく全 combo_seen2 条件で計算する点が本質である。出典: `GEARS_misc/paper/Fig2f.ipynb` セル 11–13、`scripts/papers/02_GEARS/analyze.py` L99–105, L258–262。
3. **集計順序**: 分子は **split（seed）ごとに、適用可能条件について条件単位の単純平均**（`gears/gears.py` L654 のサブグループ平均と同じ重み付け）。これを定数の分母で割り、**最後に 5 split 平均**を取る。分母が定数のため「比の平均」と「平均の比」は一致する（本作業で 1e-15 の桁まで一致を確認）。

**留保**:
- 分子の条件集合は原著と異なる（原著 Fig. 2f は全 combo_seen2 条件、本値は加法モデル適用可能部分集合）。**分母は原著と同じ定数に固定している**ので、`docs/audits/02_GEARS.md` §5.2 の全条件値（GEARS 0.248）とは別物として扱う必要がある。この区別は §6.3 L116 に既に書かれている。
- 原著 Fig. 2f の報告値 0.23 は図の目視読み取りであり（§1.2）、報告値との厳密比較は原理的にできない（既出の未確認事項）。
- 正規化定数は「再現した No-Perturb の値」であって原著の No-Perturb の値ではない（原著の No-Perturb 正規化定数は非公開 wandb run にあり未確認）。

---

## 6. 判定への影響の再確認

Phase 3 の判定は、per-split（seed 1–5）の Δ = M(GEARS) − M(加法)（M は「大きいほど良い」向き、MSE は符号反転）に対する df=4 の 95% t 区間で下している（`docs/audits/02_GEARS.md` §7、`results/02_GEARS/claim_audit_provisional.tsv`）。

**元データから再計算した結果**（`results/phase6/02_GEARS/claim_recheck.tsv`、24 行）:

| 範囲 | 加法モデル | 評価遺伝子 | 尺度 | Δ 平均 [95% CI] | CI が 0 を除く | 5 split の符号 |
|---|---|---|---|---|---|---|
| train | Additive-Single | G1 | 生 | −0.0920 [−0.1236, −0.0604] | ○ | 全て負 |
| train | Additive-Single | G1 | 正規化(D1) | −0.1420 [−0.1908, −0.0932] | ○ | 全て負 |
| train | Additive-Regression | G1 | 生 | −0.1042 [−0.1301, −0.0784] | ○ | 全て負 |
| train | Additive-Regression | G1 | 正規化(D1) | −0.1609 [−0.2008, −0.1211] | ○ | 全て負 |
| train | 両方 | G2 | 生/正規化 | −0.077〜−0.168（4 行） | ○（4/4） | 全て負 |
| train | 両方 | G3 全遺伝子 | 生/正規化 | −0.0030〜−0.437（4 行） | ○（4/4） | 全て負 |
| train+val | 両方 | G1/G2/G3 | 生/正規化 | −0.0031〜−0.465（12 行） | ○（12/12） | 全て負 |

- **生の尺度での Δ と CI は `docs/audits/02_GEARS.md` §7 の値（−0.092 [−0.124, −0.060] / −0.104 [−0.130, −0.078]）と完全に一致した**（G1、train）。Phase 3 の判定計算そのものは元データから再現できる。
- 正規化は split を通じて同一の定数で割るだけなので、Δ の CI は 1/0.647798 倍されるだけで**符号も有意性も変わらない**。
- **評価遺伝子を G2（`rank_genes_groups_cov_all[:20]`）や G3（全遺伝子）に変えても、情報範囲を train+val に変えても、24 行すべてで CI が 0 を含まず、加法モデル側が良い。**

**結論: 02 GEARS の判定「逆転」（Additive-Single・Additive-Regression とも、0/2 unseen の適用可能部分集合上）は、本件の規約の明確化によって変わらない。** `docs/phase3_report.md` §3 の判定欄（逆転 / 逆転）と §3.1 の内訳、`docs/phase5_report.md` §4 の集計は修正不要である。

ただし既出の留保は維持する: 「逆転」は **0/2 unseen の適用可能部分集合（train 範囲で 47–94%、64/90 条件）** に限られ、GEARS の主張の中心である 1/2・2/2 unseen では加法モデルが定義できないため比較していない（`docs/audits/02_GEARS.md` §7 注記）。

---

## 7. 評価単位の用語の整理（ユーザー指示の後半）

次の 3 つの水準を分けて集計した（`results/phase6/02_GEARS/unit_terminology.tsv`, `unit_terminology_trainval.tsv`, `combo_seen2_single_missing.tsv`）。

### 7.1 水準 1: 原著の分割ラベル上の表記
`gears/data_utils.py` の `get_simulation_split`（L231–289）が、第 1 段階で選んだ遺伝子集合 `train_gene_candidates`（L244、`train_gene_set_size=0.75`）に対して

- **L262–263** `combo_seen1` = 2 遺伝子のうち **ちょうど 1 つ**が `train_gene_candidates` にある組合せ
- **L269–271** `combo_seen2` = 2 遺伝子の**両方**が `train_gene_candidates` にあり、`combo_seen2_train_frac=0.75` の抽選で train に入らなかった組合せ
- **L281–283** `combo_seen0` = 2 遺伝子の**どちらも** `train_gene_candidates` に無い組合せ

と定義する。対応は `combo_seen2 = 0/2 unseen`（= Fig2f.ipynb の `'2/2 Seen'`）、`combo_seen1 = 1/2 unseen`（`'1/2 Seen'`）、`combo_seen0 = 2/2 unseen`（`'0/2 Seen'`）。
**注意**: Fig2f.ipynb の `metrics_name_map`（セル 7）は「Seen」の側から数え、論文本文と `docs/` は「unseen」の側から数える。同じものを逆向きに読んでいるだけで矛盾はないが、`0/2` という字面は正反対の意味になりうる。

**ここで重要なのは、ラベルが `train_gene_candidates` に対して定義されていることである。** `split_data`（`data_utils.py` L157–163）は `get_simulation_split` を 2 回呼び、1 回目の戻り値 `train` を 2 回目で `train` と `val` に割る。したがって `train_gene_candidates` に対応するのは **train ∪ val** であって train ではない。

### 7.2 水準 2: 実際の単独摂動の観測状況（5 split 合計）

| 分割ラベル | 論文表記 | 条件数 | **train のみ**: 単独 0 欠 / 1 欠 / 2 欠 | **train+val**: 0 欠 / 1 欠 / 2 欠 |
|---|---|---|---|---|
| combo_seen2 | 0/2 unseen | 90 | **64 / 25 / 1** | **90 / 0 / 0** |
| combo_seen1 | 1/2 unseen | 254 | 0 / 230 / **24** | 0 / **254** / 0 |
| combo_seen0 | 2/2 unseen | 32 | 0 / 0 / 32 | 0 / 0 / **32** |

（「k 欠」= 2 つの摂動遺伝子のうち k 個について、その単独摂動条件が当該情報範囲に存在しない。対照 `ctrl` は 376 条件すべてで train にある。）

- **train+val では、ラベルと欠損数が完全に一致する（90/254/32 が対角線上にそろう）。** ユーザーの指摘「0/2 unseen と combo_seen2 は両方の摂動遺伝子が既知であるという意味で対応する」は、**この水準でのみ厳密に成り立つ**。
- **train のみに絞ると、combo_seen2 の 90 条件中 26 条件（28.9%）でラベルより欠損が 1 つ多い**（25 条件で 1 欠、1 条件で 2 欠）。combo_seen1 でも 254 条件中 24 条件（9.4%）でラベルより 1 つ多い。
- 理由（`data_utils.py` L157–163）: 第 2 段階の `get_simulation_split(train, 0.9, 0.9, seed)` が train の遺伝子のさらに 10% を外し、その遺伝子の単独摂動条件を val へ移す。遺伝子集合としては既知（= 第 1 段階で選ばれている）でも、**単独摂動の観測は val にあって train に無い**という状態が生じる。
- 該当 26 条件の明細は `results/phase6/02_GEARS/combo_seen2_single_missing.tsv`（seed 別: 4 / 1 / 10 / 6 / 5 件。`docs/audits/02_GEARS.md` §4 L55 の「4/1/10/6/5 件」と一致）。**26 条件すべてが train+val では適用可能になる**（`applicable_in_trainval = True`）ことを確認した。欠損の理由は全件 `single_missing` であり、対照の欠如や遺伝子そのもののデータ欠如ではない。

### 7.3 水準 3: train のみを学習範囲としたときの Additive-Single 適用可能部分集合

Additive-Single が適用可能なのは「2 つの単独摂動と対照がすべて学習範囲にある」条件である（`scripts/rba_additive.py` の規約、CLAUDE.md §2）。

| 分割ラベル | 条件数 | 適用可能（train, 主解析） | 適用率 | 適用可能（train+val, 感度解析） | 適用率 |
|---|---|---|---|---|---|
| combo_seen2 | 90 | **64** | 71.1% | 90 | 100% |
| combo_seen1 | 254 | 0 | 0% | 0 | 0% |
| combo_seen0 | 32 | 0 | 0% | 0 | 0% |

seed 別は 15/15/9/12/13（`docs/audits/02_GEARS.md` §6.2 の 15/15/9/12/13 と一致）。

### 7.4 混同していないかの確認結果

本研究が実際に使ってきた数値は、**水準 3（train 範囲の適用可能部分集合、64/90 条件）で、GEARS・No-Perturb も同じ 64 条件に再集計したもの**である（`analyze.py` の `subset_comparison`、`docs/audits/02_GEARS.md` §6.3 L114）。これは

- 水準 1（ラベル上の 90 条件）でもなく、
- 水準 2（train で両単独が観測されている条件 = 偶然 64 条件で一致するが、定義が異なる）でもない。

水準 2 と水準 3 が 64 条件で一致するのは、対照 `ctrl` が全 split で train にあるため、「両単独が train にある」⇔「Additive-Single 適用可能」となるからである。**条件数が一致するだけで定義は別物**であり、対照が train に無い論文では両者は一致しない（CLAUDE.md §2「対照が学習範囲に無い場合 Additive-Single は適用不能」）。

**混同は見つからなかった。** Phase 2/3 の出力（`applicability.tsv`, `baseline_audit_subset_values.tsv`, `claim_audit_provisional.tsv`）は一貫して水準 3 に基づいており、`docs/audits/02_GEARS.md` §4 L55 と §6.2 は水準 2 と水準 3 を区別して記録している。問題があるのは `docs/phase3_report.md` §3 の表の 1 セルの文言だけである（§8.1）。

---

## 8. 既存報告書への訂正文案（本作業では既存ファイルを書き換えていない）

### 8.1 `docs/phase3_report.md` §3 の表、02 GEARS 行

現行:

```
| 02 | GEARS | Fig.2f 0/2 unseen・正規化 MSE | **逆転** | **逆転** |
```

訂正案:

```
| 02 | GEARS | Fig.2f 0/2 unseen (combo_seen2) の適用可能部分集合・正規化 MSE | **逆転** | **逆転** |
```

さらに §3.2 の「計画 §8.3 の但し書きに従った留保」の箇条書きに、04/05/15/16 と同じ趣旨の 1 項を加えることを提案する:

> - **02 GEARS**: 判定できたのは Fig. 2f の 3 サブグループのうち 0/2 unseen（combo_seen2）のみ、かつその中の Additive-Single 適用可能部分集合（train 範囲で 90 条件中 64 条件、47–94%/split）である。1/2 unseen・2/2 unseen は加法モデルを定義できず（適用 0 件）、原著の主張の中心である unseen 遺伝子を含む汎化そのものは加法比較不能。

理由: 現行の文言は Phase 2 の再現対象（Fig. 2f 全体、3 サブグループ）と Phase 3 の判定単位（combo_seen2 の適用可能部分集合）を同じ欄に書いたもので、**判定単位を実際より広く読ませる**。機械可読な出力（`results/02_GEARS/claim_audit_provisional.tsv`）はすべて combo_seen2 上であり、これが正。なお Phase 5 はこの点を既に `applicable_unit = "combo_seen2 のみ"` として台帳に反映済みである（`docs/phase5_report.md` §8.1 の 1）。

### 8.2 `docs/phase3_report.md` §4 の表、02 GEARS 行

数値（0.220 / 0.078 / 0.059）は正しいので変更不要。表の脚注に規約を 1 行加えることを提案する:

> 02 の正規化 MSE は、`mse_top20_de_non_dropout`（`top_non_dropout_de_20` 上）を、再現した No-Perturb 5 run の全 combo_seen2 条件平均（0.6478、Fig. 2f と同一の定数）で割り、split ごとに条件単位平均を取ってから 5 split 平均したもの。規約の根拠と全組合せの検証は `docs/phase6/gears_normalized_mse.md`。

### 8.3 `docs/phase5_report.md` §8.1 の 2

現行は「元データから厳密に再現できない」「規約が報告書にもコードにも記録されていない」「未確認のままとする」としているが、いずれも誤りである。訂正案:

> 2. **`docs/phase3_report.md` §4 の 02 GEARS 行の正規化 MSE（0.220 / 0.078 / 0.059）は、元データから再現できる（Phase 6 §3.1 で解消済み）。** Phase 5 の時点で再現できなかった原因は 2 つある: (a) 列挙した分母の候補に原著 Fig.2f の公式規約（全 combo_seen2 条件の No-Perturb 平均という定数）が入っていなかったこと、(b) 再計算コードの `pivot_table(index=["additive_model","seed"])` が既定の `aggfunc='mean'` により train と trainval の 2 つの情報範囲を黙って平均していたこと。規約自体は `scripts/papers/02_GEARS/analyze.py` L99–105・L258–262 と `docs/audits/02_GEARS.md` §6.3 に記録されており、D1 で正規化した 3 値は `results/02_GEARS/reported_reference_additive.tsv` に機械可読な形で保存されていた。正しい規約（`top_non_dropout_de_20` × Fig.2f 定数 0.6478 × 条件単位平均→split 平均）で再計算すると 0.220115 / 0.078104 / 0.059194 となり、報告値と丸め誤差（最大 0.33%）の範囲で一致する。判定（逆転）は変わらない。詳細は `docs/phase6/gears_normalized_mse.md`。
> なお `results/phase5/t13b_02gears_normalised_mse_variants.tsv` の 12 行は上記 (b) の影響下で計算されており、最終報告値として引用してはならない。

---

## 9. 未確認事項（本作業で解消していないもの）

1. **GEARS SI Table 1 の正規化 MSE の文言を本作業では再検証していない。** SI PDF（`41587_2023_1905_MOESM1_ESM.pdf`）はディスク上に無い。`docs/literature/02_GEARS.md` §10 の Phase 0 記録（「No-perturb の MSE（カテゴリ別・seed 平均）で除算」）に依拠している。これは Fig2f.ipynb のコードと整合するが、SI 本文の一次確認は未実施。
2. **論文 Fig. 2f の正確な数値は依然として未確認**（図の目視読み取り 0.23 / 0.33 / 0.41）。原著の No-Perturb 正規化定数も非公開 wandb run にあり未確認。既出の未確認事項（`docs/audits/02_GEARS.md` §8）であり、本作業で変化はない。
3. **Fig. 2f を生成したコード版は未確認**（同上 §2）。本作業の再現値は「`fig2_train.py` + cell-gears 0.1.1」による。
4. **不確かさの区間は split 間の条件重複と遺伝子共有のため楽観的になりうる**（同上 §8）。本作業は Phase 3 と同じ df=4 の t 区間をそのまま再計算しただけで、遺伝子クラスター bootstrap は実施していない。
5. 評価遺伝子 G2・G3 での結果（§6）は**副解析**である。原著の主尺度は G1 であり、主解析は G1 のままとする（CLAUDE.md §2「原著の評価尺度による結果が主解析」）。

## 10. ユーザーの判断が必要な事項

- §8 の訂正文案（`docs/phase3_report.md` §3・§4、`docs/phase5_report.md` §8.1 の 2）を既存報告書に反映してよいか。本作業では既存ファイルを一切書き換えていない。
- `results/phase5/t13b_02gears_normalised_mse_variants.tsv` を残すか（監査の記録として残し、§8.3 の訂正文で「引用不可」と明記する案を推奨）。

## 11. 次の作業の提案

1. 統括エージェントによる §8 の訂正の反映と commit。
2. Phase 4A が挙げた「正規化 MSE の分母の規約が論文間で揃っていない」問題について、**本件で確立した 3 軸（評価遺伝子 / 分母 / 集計順序）の記述形式を、05 scFoundation・07 AIDO.Cell・08 Scouter・13 biolord の正規化系尺度にも適用して棚卸しする**ことを提案する（それらの論文では分母の選択で No-Change との優劣が反転しうると Phase 4A が報告している）。
