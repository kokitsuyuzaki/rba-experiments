# Phase 7 §4 Notebook の最終確認（再実行と既存結果との突合）

- 作業日: 2026-12-27（UTC 01:24–02:05）
- 担当: サブエージェント（**CPU のみ。GPU は使用していない**）
- 起点コミット: `17bc1fc`
- 作業前バックアップ: `/data/tmp/phase7_backup/`（`metric_audit_before/` 555 MB ほか、Notebook の実行前コピーを含む）
- 突合用ハッシュ表（`results/phase4/metric_audit` の出力 50 件、サイズ・生 md5・内容 md5・行数）:
  - `docs/phase7/notebook18_before.tsv` — 実行前（= コミット `17bc1fc` の状態）
  - `docs/phase7/notebook18_after.tsv` — 通し実行の直後（復元前）
  - `docs/phase7/notebook18_final.tsv` — 本作業の最終状態（§3.3 の復元・差し替え後）

---

## 0. 結論（先に要点）

1. **`notebooks/18_MetricAudit.ipynb` は上から順に通し実行でき、未実行セルは 0 件になった**（実行時間 377 秒 / 50 コードセル、
   `execution_count` は 1〜50 の連番、エラー出力 0）。DE 軸の 3 セルが作る集計表は**既存の結果と内容が完全一致**した。
2. ただし通し実行には **Notebook のコード 1 行分の修正が必要だった**（§4）。修正前は 3 セルを実行すると後続の図セルが
   `TypeError` で停止する。**つまりこの 3 セルは「実行記録が無い」だけでなく、保存時の状態では上から順に実行できなかった。**
   `docs/phase4a_metric_audit.md` 冒頭の「上から順に実行可能」という記述は、この修正によって初めて正しくなった。
3. **コミット済みの図 2・図 3（`results/phase4/metric_audit/figures/fig{2,3}_*.png/.svg`）が古いことが判明した**（§3.3）。
   これは本作業で見つかった唯一の実質的な不整合であり、**再生成した図に差し替えた**。
   この 2 枚は Supplementary Figure の出典になっている（`manuscript/supplementary_figure_legends.md`）ため、
   **Supplementary Figure の束（`manuscript/supplementary_figures.pdf` など）は作り直しが必要**である。
4. 原稿が引用している「退化条件が 19,264 遺伝子空間で 15 → 0、5,045 遺伝子空間で 8 → 0」
   （`manuscript/supplementary_methods.md` S10.4）は**再現した**（§3.2）。
5. `tests/test_phase6.py::test50` は設計どおり**落ちるようになった**（未実行セル 3 件を固定しているため）。**修正は統括エージェントに委ねる。**
6. **既存の `results/` は壊していない。** 内容が一致したファイルはすべてコミット時点のバイト列に戻した。
   意図的に残したのは §3.3 の図 2・図 3 の 4 ファイルのみ。

---

## 1. 実施した作業と実施しなかった作業

### 1.1 実際に実行して出力を突合したもの（6 本）

| Notebook | kernel | 所要時間 | コードセル | 結果 | 出力の一致 |
|---|---|---|---|---|---|
| `18_MetricAudit.ipynb` | rba-additive | **377.3 s** | 50 / 50 | 完走（§4 の修正後） | 50 ファイル中 **42 一致 / 8 不一致**（§3） |
| `20_NonAdditiveEffect.ipynb` | rba-additive | 42.3 s | 47 / 47 | 完走 | 58 ファイル中 **41 一致 / 17 不一致**（§5.1） |
| `21_NoiseCeiling.ipynb` | rba-additive | 28.9 s | 32 / 32 | 完走 | 45 ファイル中 **39 一致 / 6 不一致**（SVG のみ） |
| `22_LearningCurve.ipynb` | rba-additive | 44.5 s | 54 / 54 | 完走 | 70 ファイル中 **65 一致 / 5 不一致**（SVG のみ） |
| `23_Simulation.ipynb` | rba-additive | 4.4 s | 11 / 11 | 完走 | 70 ファイル中 **69 一致 / 1 不一致**（SVG のみ） |
| `24_IntegratedAnalysis.ipynb` | rba-additive | 2.8 s | 28 / 29 | **最終セルで失敗**（§5.2） | 35 ファイル中 **30 一致 / 5 不一致**（SVG のみ） |

実行には `nbclient` を用い（スクリプトは `/data/tmp/phase7_backup/tools/run_nb.py` に保存）、
出力先 Notebook は `/data/tmp/phase7_backup/<NN>_*.rerun*.ipynb` とした。ログは同ディレクトリの `nb<NN>_run*.log`。

**重要な限定（20〜23）**: この 4 本は中間結果のキャッシュ（`/data/rba/processed/phase4c`, `/data/rba/processed/phase4d`,
`/data/rba/cache/phase4e`）を読む作りで、`RBA_4E_RECOMPUTE` も既定（= 0）のままである。
したがってこの再実行が検証したのは**集計・判定・作図の経路**であって、**重い計算そのものの再現ではない**。
重い計算まで再現するには `RBA_4E_RECOMPUTE=1` と `force=True` が必要で、本作業の時間枠では実施していない（**未実施**）。

### 1.2 実行しなかったもの

| Notebook | 理由 |
|---|---|
| `00_additive_validation.ipynb` | 最初のセルが `pytest -q tests/` を実行して出力を Notebook に埋め込む。**現在テストは 4 件落ちている**（うち 1 件は本作業が意図的に落としたもの、3 件は並行作業によるもの。§6）。この状態で再実行すると失敗ログが Notebook に固定されてしまう。**テストが 140 passed に戻ってから統括エージェントが実行するのが適切**と判断した。静的検査のみ実施。 |
| `01`–`17`（論文別 17 本） | GPU・論文別 Conda 環境・長時間学習が必要（Phase 2 の実績で GPU 259.9 時間）。本作業は CPU のみの指示であり、対象外。静的検査のみ実施。 |
| `19` | 存在しない（欠番）。 |

---

## 2. Notebook 18 を実行する前に確認したこと

- `/data` のマウント確認: `findmnt /data` → `/dev/nvme1n1 ext4 rw`（OK）。
- **Notebook が既存の `results/` を上書きするか**: 上書きする。コードセルを読んだところ、
  `results/phase4/metric_audit/` 直下の TSV・`.tsv.gz`・`figures/*`・`de_axis/*.npz`・`official_crosscheck.py` を
  すべて書き直す（入力は `preds/*.npz`・`frag/*` と各論文の h5ad のみ）。
  とくに `metric_inventory.tsv` は**セル 3 が列の少ない版で上書きし、セル 64 が派生列 `nan_to_zero_in_official_eval` を足し直す**
  という二段構えなので、**途中で止めると不完全な状態がディスクに残る**（実際に §6 の事故が起きた）。
- そのため実行前に `rsync` で `/data/tmp/phase7_backup/metric_audit_before/` に全体を退避し、
  `docs/phase7/notebook18_before.tsv` にサイズ・生 md5・**内容 md5**・行数を記録した。
  内容 md5 は `.gz` を展開後、`.npz` を配列ごとのバイト列から計算したもので、
  **gzip のタイムスタンプや zip のタイムスタンプの影響を受けない**。
- 入力が実行の前後で変わっていないことも確認した: `preds/*.npz` 18 件すべて `md5sum -c` で OK。

---

## 3. Notebook 18 の突合結果

### 3.1 一致したもの（42 / 50）

依頼で名指しされた 4 種類はすべて**内容が完全一致**した。

| ファイル | 一致 |
|---|---|
| `primary_axis_index.tsv` | ✅ 内容 md5 一致 |
| `primary_axis_reaggregation.tsv` | ✅ 内容 md5 一致（724 行） |
| `primary_axis_winner_comparison.tsv` | ✅ 内容 md5 一致（96 行、`winner_changes_with_axis` はすべて False） |
| `de_axis/*.npz` 6 件 | ✅ 配列の内容 md5 一致（04, 05, 07, 10, 15, 16） |

Notebook に新しく保存された 3 セルの出力も、既存の集計表と同じ値を印字している:

```
主軸 top_non_dropout_de_20 のインデックスを書き出した pack
  04_scGPT / 15_scGenePT / 16_SC-MAMBA2 : n_matched=116 n_conditions=116 n_degenerate=0  (var/gene_id, Ensembl ID)
  05_scFoundation / 07_AIDO.Cell / 10_PertAdapt : n_matched=109 n_conditions=109 n_degenerate=0  (var/_index, 遺伝子記号)
再集計の行数: 724 | pack: 6 本
勝敗が軸の入れ替えで変わった組合せ: 0 / 96
```

### 3.2 原稿が引用している退化条件の数値（指示 3）

`manuscript/supplementary_methods.md` S10.4 の
「swapping the DE list takes the count of degenerate conditions from 15 to 0 in the 19,264-gene space
and from 8 to 0 in the 5,045-gene space」は**再現した**。出典ファイルはいずれも内容 md5 一致。

| 空間 | `rank_genes_groups_cov_all[:20]`（`degenerate_de_scan.tsv`） | `top_non_dropout_de_20` |
|---|---|---|
| 19,264 遺伝子（05, 07, 10） | **15 / 109**（3 本とも） | **0 / 109**（`degenerate_de_nondropout_19264.tsv`、3 本とも） |
| 5,045 遺伝子（04, 15, 16） | **8 / 116**（3 本とも） | **0 / 116**（`primary_axis_index.tsv`、3 本とも） |

### 3.3 一致しなかったもの（8 / 50）とその原因

| ファイル | 差の内容 | 原因 | 最終的な扱い |
|---|---|---|---|
| `distribution_baseline_per_condition.tsv` | `W2_paper_definition` が 119 行中 **2 行**だけ変化。**max&#124;Δ&#124; = 5.3e-15、最大相対差 3.7e-16**。他の 3 列は完全一致 | 最適輸送のコスト行列 `X @ Y.T` の BLAS の加算順序（スレッド数が元の実行と異なる） | **コミット時点のバイト列に復元** |
| `official_vs_own_crosscheck.tsv` | `max_abs_diff` / `max_rel_diff` が 42 行中 **1 行**だけ変化。**&#124;Δ&#124; ≤ 8.2e-16**（値自体が 1e-15 規模なので相対では 17%）。判定列 `agree_1e-5` は **42/42 True で不変** | 同上（公式評価関数との差が元々機械イプシロン規模） | **復元** |
| `figures/fig1_synthetic_metric_behaviour.svg` | SVG のみ不一致。**PNG は画素まで完全一致** | matplotlib が SVG に書く `<dc:date>` と乱数由来の要素 ID（`clipPath` 等） | **復元** |
| `figures/fig4_w2_vs_mean_mse.svg` | 同上（PNG 画素一致） | 同上 | **復元** |
| `figures/fig2_nochange_ratio_by_metric.{png,svg}` | **画素が異なる**（キャンバス寸法 1235×853 は同一） | **コミット済みの図が古い（下記）** | **再生成した図を採用** |
| `figures/fig3_additive_loses_by_metric.{png,svg}` | **画素が異なる**（1233×915 は同一） | 同上 | **再生成した図を採用** |

**図 2・図 3 が古いと判断した根拠**（すべてバックアップした実ファイルの mtime と Notebook のコードによる）:

1. コミット済みの図 2・図 3・図 4 の mtime は **2026-12-22 03:13:49**、図 1 だけが **03:47:29** と新しい。
2. 図 2 が描く `prop`（= `nochange_discrimination.tsv.gz`）の mtime は **03:44:04**、
   図 3 が描く `adv`（= `additive_advantage_by_metric.tsv.gz`）の mtime は **03:46:50**。
   どちらも図より**後**に書かれている。これは `docs/phase4a_metric_audit.md` §1 の
   「訂正: 提案手法判定のバグ修正（14 GenePert・15 scGenePT が判定 2・判定 3 の集計から脱落していた）」に対応する再実行である。
3. すなわち **表は修正後、図は修正前**の状態でコミットされていた。
4. なぜ図だけ取り残されたかも再現できた: 最後の実行は図 1（03:47:29）を書いた直後に、**図 2 のセルで `TypeError` で停止する**（§4）。
   本作業の 1 回目の通し実行でも、まったく同じ位置で同じ例外が起きた。
5. 今回の再実行では、表（`nochange_discrimination.tsv.gz` と `additive_advantage_by_metric.tsv.gz`）が
   **コミット時点と内容 md5 まで一致**している。同じ入力表から描けば図は ID と日付を除いて一致するはずなので、
   コミット済みの図はこの表から描かれていない。

したがって**再生成した図 2・図 3 のほうが現在の表と整合する**。判定の数値そのもの（表）は変わっていないので、
**Phase 4A の結論・原稿の本文の数値は変わらない**。変わるのは図の見た目のみである。

差し替えを取り消したい場合は `git checkout HEAD -- results/phase4/metric_audit/figures/`、
または `/data/tmp/phase7_backup/metric_audit_before/figures/` から戻せる（古い 4 枚をそのまま保存してある）。

> **統括エージェントへの確認事項**: この 2 枚は `manuscript/supplementary_figure_legends.md` が
> Supplementary Figure の出典として挙げており、`scripts/phase7/build_supplementary_figures.py`（並行作業で追加中）が
> 読み込んでいる。**Supplementary Figure の束を作り直す必要がある。**

---

## 4. Notebook 18 に加えたコードの修正（1 箇所）

**修正しないと 3 セルを実行済みにできなかった**ため、最小限の改名を行った。

- 場所: コードセル索引 43（= Notebook のセル索引 74、「原著手法 vs 加法モデルの勝敗が、軸の入れ替えで変わるか」）
- 内容: ループ内のローカル変数 `prop` を `prop_methods` に改名（3 行）＋ 理由のコメント 3 行
- なぜ必要か: 上流のコードセル索引 20（セル 35）が `prop = nochange_df[nochange_df["is_proposed_method"]]` として
  **同名 `prop` に DataFrame** を束縛している。セル 74 がモジュール水準の `prop` を**リスト**で上書きするため、
  後続のコードセル索引 46（セル 78、図 2）の `prop["metric"]` が
  `TypeError: list indices must be integers or slices, not str` で落ちる。
- 計算への影響: **なし**。`prop_methods` はそのループ本体の中だけで使われ、出力表の値は変わらない
  （実際、`primary_axis_winner_comparison.tsv` は修正前の 1 回目の実行でも修正後の 2 回目の実行でも、
  コミット時点と内容 md5 が一致した）。

差分は `git diff notebooks/18_MetricAudit.ipynb` の 6 行追加・3 行削除のみ（出力の更新を除く）。

### 4.1 保存した Notebook の状態

| 項目 | 値 |
|---|---|
| コードセル数 | 50 |
| 未実行セル | **0**（修正前は 3） |
| `execution_count` | **1〜50 の連番**（単調増加） |
| エラー出力を含むセル | 0 |
| kernel | `rba-additive`（変更なし） |
| ファイルサイズ | 584 KB（実行前 548 KB）。10 MB の目安を大きく下回るため、出力の間引きは行っていない |

---

## 5. 他の Notebook の突合結果

### 5.1 `20_NonAdditiveEffect`：TSV 3 件の差は表記のみで、数値は一致

17 件の不一致のうち 14 件は SVG（§3.3 と同じ日付・乱数 ID のみ）。残る 3 件は実体のある差に見えたので追跡した。

| ファイル | 差 |
|---|---|
| `eps_zero_null_percondition.tsv` | 956,121 → 912,749 バイト（行数は 3,757 で同じ） |
| `eps_zero_null_summary.tsv` | 末尾 1〜2 桁の違い |
| `eps_zero_null_vs_observed.tsv` | 同上 |

**数値は一致している**（`eps_zero_null_percondition.tsv` を pandas で読み直して列ごとに比較）:

```
eps_obs_l2     max|diff|=4.441e-16  max rel=2.301e-16  完全一致 3750/3756 行
他の数値列 8 列  max|diff|=0          完全一致 3756/3756 行
文字列列 4 列    完全一致
```

**原因**: このセルは中間結果 `/data/rba/processed/phase4c/eps_zero_null.tsv` があればそれを読む作りで、
キャッシュは**コミット済み出力とバイト単位で同一**（md5 `59a18d48…`）である。
初回（Phase 4C）はメモリ上の DataFrame から書いたのに対し、今回はキャッシュを `read_csv` して `to_csv` で書き直した。
この往復で float64 の表記桁数が落ちる。実際に `read_csv` → `to_csv` を単独で試すと、**出力は 912,749 バイト**、
すなわち今回の出力と完全に同じ大きさになった（pandas 2.2.3 / numpy 1.26.4）。
要するに**数値ではなく文字列化の差**である。コミット時点のバイト列に**復元した**。

`eps_zero_null_summary.tsv` と `eps_zero_null_vs_observed.tsv` の末尾桁の違いは、
この桁落ちした値を読み直して平均・ブートストラップした結果であり、差は 1e-16〜1e-17 規模である（判定は変わらない）。

### 5.2 `24_IntegratedAnalysis`：最終セルだけが失敗する

- 集計表・PNG は **30 ファイルすべて内容一致**。SVG 5 件のみ日付・乱数 ID の差（復元済み）。
- **最終セルが失敗する**: このセルは `pytest -q tests/` を走らせて
  `assert "passed" in r.stdout and "failed" not in r.stdout` を課している。
  実行時点のテストは `2 failed, 138 passed` で、この assert が `AssertionError` になった。
  **Notebook のコードの不具合ではなく、リポジトリの現在の状態による失敗**である（§6）。
  このため `notebooks/24_IntegratedAnalysis.ipynb` は**上書きしていない**（失敗ログを固定しないため）。

### 5.3 すべての SVG 差分の正体

全 Notebook を通じて、SVG の不一致は例外なく次の 2 つだけだった:

1. `<dc:date>` の生成時刻
2. matplotlib が毎回振り直す要素 ID（`clipPath` の `p<16進10桁>`、グリフの `m<16進10桁>`、`image<…>`）

これを正規化すると差分は 0 行になる。SVG に埋め込まれた PNG（`base64`）も**バイト単位で一致**した
（`22_LearningCurve` の `dataset_coverage.svg` 1 枚、`lowrank_sensitivity.svg` 5 枚で確認）。
PNG ファイル本体は画素まで一致している。**したがって図の中身は再現している。**
SVG はすべてコミット時点のバイト列に復元した（§3.3 の図 2・図 3 を除く）。

---

## 6. 作業中に起きた問題

### 6.1 `tests/test_phase6.py::test50` は意図どおり落ちる

```python
unexecuted = [i for i, c in enumerate(code) if not c.get("execution_count")]
assert len(unexecuted) == 3, f"未実行セルの数が変わった: {unexecuted}"
```

未実行セルが 0 件になったため、この assert は成立しない。**修正は統括エージェントが行う**（指示どおり本作業では触っていない）。

### 6.2 並行して別の作業が同じリポジトリを編集していた

本作業の開始時刻（01:24:58）より後の 01:26–01:28 に `manuscript/manuscript.md` などが書き換わっており、
作業中も `manuscript/`・`docs/claim_evidence_matrix.tsv`・`manuscript/references.bib`・`tests/test_phase6.py`・
`scripts/phase7/`・`manuscript/figures/` が継続的に更新されていた。原稿の推敲が並行して進んでいると見られる。
**`manuscript/` には一切手を入れていない**（唯一の例外は 6.3 の復旧）。

作業終了時点のテストは次のとおり:

| 落ちているテスト | 原因 |
|---|---|
| `test50_the_unexecuted_metric_audit_cells_have_their_outputs_on_disk` | **本作業**（§6.1）。統括が修正 |
| `test04_source_tables_named_in_the_matrix_exist_on_disk` | 並行作業。`docs/claim_evidence_matrix.tsv` の C70/C73/C75/C77 の根拠ファイルが未作成 |
| `test31_verification_table_records_a_status_for_every_bib_entry` | 並行作業。`perturbench_wu_2024` が `.bib` に無い |
| `test44_supplementary_tables_match_their_sources_byte_for_byte` | 並行作業。S10 の出典 `docs/claim_evidence_matrix.tsv` が編集中で `table_S10.tsv` と一致しない |

本作業の開始前（コミット `17bc1fc` の状態）には
`test35_manuscript_states_the_single_dataset_limitation` も落ちていたが、これも並行作業による原稿の書き換えが原因であり、
作業終了時点では解消している。

### 6.3 Notebook 18 の実行中に `manuscript/tables/table_S6.tsv` が壊れた（復旧済み）

§2 に書いたとおり、`metric_inventory.tsv` は Notebook の途中では派生列 `nan_to_zero_in_official_eval` を欠いた状態になる。
その最中に並行作業が `table_S6.tsv` を生成し直したため、**列の足りない版が `table_S6.tsv` に入ってしまった**。
Notebook 完走後に `metric_inventory.tsv` はコミット時点と md5 一致（`48bd167d…`）まで戻っているので、
`git checkout HEAD -- manuscript/tables/table_S6.tsv` で復旧した（復旧後、`test44` の S6 に関する失敗は消えている）。

> **統括エージェントへの申し送り**: 重い Notebook の再実行と原稿ビルドを同時に走らせると、
> この種の「途中状態を拾う」事故が起きる。今後は順番に実行するのが安全である。

---

## 7. 静的検査の結果（実行していない Notebook を含む全 24 本）

実行とは別に、全 Notebook について次を機械的に確認した（`ast.parse` と JSON の検査）。

| 確認項目 | 結果 |
|---|---|
| コードセルが構文上有効 | 24 / 24 本で問題なし |
| `execution_count` が上から下へ単調増加 | 24 / 24 本で成立 |
| kernel が記録されている | 24 / 24 本で記録あり |
| 未実行のコードセル | **18 のみ 3 件 → 本作業で 0 件。他の 23 本は元から 0 件** |

**静的検査は「上から順に実行できる」ことを保証しない。** 実際、`18_MetricAudit` は静的検査を通っていたのに
通し実行では `TypeError` で停止した（§4）。実行による確認（§1.1）と静的検査（§7）は別物として扱うこと。

---

## 8. 未確認事項

1. **20〜23 の重い計算そのものは再現していない**（§1.1）。キャッシュを消して `RBA_4E_RECOMPUTE=1` で回した場合に
   同じ値になるかは**未確認**。所要時間の見積もりも取っていない。
2. **論文別 Notebook 01–17 は実行していない**（GPU と論文別環境が必要）。静的検査のみ。
3. **`00_additive_validation` は実行していない**（§1.2）。テストが 140 passed に戻った後に実行するのが適切。
4. 図 2・図 3 が「修正前の表から描かれた」ことは mtime・コードの依存関係・例外の再現から導いた推論である。
   **当時の実行ログは残っていないため、作業者が実際にどの順で実行したかは未確認。**
5. `distribution_baseline_per_condition.tsv` と `official_vs_own_crosscheck.tsv` の 1e-15 規模の差を
   BLAS のスレッド数に帰属させたが、**元の実行時のスレッド数は記録されていないため、そこまでは確認できていない**。
   今回は BLAS のスレッド数を制限せずに実行した（単一プロセスのため。CLAUDE.md §12）。

---

## 9. 統括エージェントの判断が必要な事項

1. **`tests/test_phase6.py::test50` の書き換え**（未実行セル 3 件 → 0 件）。
2. **Supplementary Figure の作り直し**（§3.3）。図 2・図 3 が差し替わったため。
3. `00_additive_validation` と `24_IntegratedAnalysis` を、テストが通る状態に戻してから実行し直すか。
4. `docs/phase4a_metric_audit.md` 冒頭の「上から順に実行可能」に、
   §4 の修正を経て初めて成立した旨の注記を入れるか。
5. 重い計算まで含めた完全な再現（§8.1）を Phase 7 の範囲で行うか。

---

## 10. 最終的な作業ツリーの状態（本作業に由来する差分のみ）

```
M notebooks/18_MetricAudit.ipynb                                   3 セルの実行記録と出力を追加 + §4 の改名
M results/phase4/metric_audit/figures/fig2_nochange_ratio_by_metric.png/.svg   §3.3 で差し替え
M results/phase4/metric_audit/figures/fig3_additive_loses_by_metric.png/.svg   §3.3 で差し替え
? docs/phase7/notebook_rerun.md, notebook18_{before,after,final}.tsv           本報告書とハッシュ表
```

`results/` のこれ以外のファイルは、すべてコミット `17bc1fc` の時点とバイト単位で同一である
（`results/phase4/{metric_audit,learning_curve,noise_ceiling,nonadditive,ablation_audit}`、`results/phase5` を確認）。
`manuscript/`・`tests/`・`scripts/` への変更は本作業によるものではない（§6.2。ただし §6.3 の `table_S6.tsv` の復旧を除く）。

---

## 11. 追加実行（2026-12-27 02:10 頃）— 図 2 のラベル変更にともなう 2 回目の通し実行

統括エージェントが `18_MetricAudit.ipynb` のコードセル索引 46（図 2）のラベル文字列を 1 箇所変更したため、
同じ手順・同じ環境（kernel `rba-additive`、`nbclient`、CPU のみ）で**もう一度通し実行**した。

```
- ax.axhline(0.90, color="crimson", ls="--", label="pre-registered threshold 0.90")
+ ax.axhline(0.90, color="crimson", ls="--", label="threshold 0.90, set in advance")
```

（変更の理由は Phase 7 指示 §2.8。本研究の解析計画は外部の事前登録サービスに登録していないため、"pre-registered" を使わない。）

### 11.1 実行結果

| 項目 | 値 |
|---|---|
| 所要時間 | **375.3 s**（1 回目は 377.3 s） |
| コードセル | 50 / 50 完走、エラー出力 0 |
| `execution_count` | **1〜50 の連番** |
| 未実行セル | 0 |
| §4 の `prop` → `prop_methods` の改名 | **そのまま残っている**（確認済み） |
| ファイルサイズ | 584 KB |

### 11.2 「ラベル以外に変化が無い」ことの確認

1 回目の通し実行の直後の出力（`docs/phase7/notebook18_after.tsv`）と、2 回目の直後の出力を内容ハッシュで突合した。

- **50 件中 45 件が内容ハッシュ完全一致。**
  TSV・`.tsv.gz`・`de_axis/*.npz` は**すべて一致**した。
  §3.3 で 1e-15 規模の差があった `distribution_baseline_per_condition.tsv` と `official_vs_own_crosscheck.tsv` も、
  **2 回目は 1 回目とハッシュまで完全一致**している（同じ計算機・同じスレッド構成なら再現することを確認した）。
- 不一致 5 件の内訳:

| ファイル | 差 | 判断 |
|---|---|---|
| `figures/fig2_nochange_ratio_by_metric.{png,svg}` | **ラベルの描画のみ** | **採用（今回の目的）** |
| `figures/fig1_...svg`, `figures/fig3_...svg`, `figures/fig4_...svg` | `<dc:date>` と乱数要素 ID のみ（正規化すると差分 0 行。対応する PNG は画素まで一致、`fig3` の PNG も 1 回目と画素一致） | **復元** |

図 2 の PNG を 1 回目と画素単位で比較すると、**変化した画素は y 55–95 / x 814–1200 の凡例の箱の中の 3,702 画素だけ**で、
箱ひげ図・軸・閾値の破線・その他の描画はいっさい変わっていない。目視でも確認した。

| | 凡例の表示 |
|---|---|
| 変更前 | `--- pre-registered threshold 0.90` |
| 変更後 | `--- threshold 0.90, set in advance` |

### 11.3 復元の方針（1 回目と同じ）

- 機械イプシロン規模の差しかない TSV 2 件 → **コミット時点のバイト列に復元**
- 日付・乱数 ID だけが違う SVG（`fig1`, `fig4`）→ **コミット時点に復元**
- `fig3` の SVG → **1 回目に採用した版に復元**（PNG は 1 回目と画素一致なのでそのまま）
- gzip のタイムスタンプだけが違う `.tsv.gz` 8 件 → **コミット時点に復元**
- 内容が実際に変わった `fig2` の PNG / SVG → **残す**

結果として、`results/phase4/metric_audit` の 50 件のうちコミット時点と内容が違うのは次の 4 件だけである。

```
figures/fig2_nochange_ratio_by_metric.png / .svg   ラベルの変更（§11）
figures/fig3_additive_loses_by_metric.png / .svg   古い図の差し替え（§3.3）
```

### 11.4 併せて見つかったこと：`22_LearningCurve` にも同じラベルが残っている

作業ツリーの `notebooks/22_LearningCurve.ipynb`（本作業の変更ではない）に、同じ趣旨の未コミット変更が入っている。

```
- ax.text(62, 0.055, "pre-registered\nthreshold +0.05", ...)
+ ax.text(62, 0.055, "threshold +0.05,\nset in advance", ...)
```

**この図（`results/phase4/learning_curve/coverage_shape.{png,svg}`）はまだ再生成されていない**ので、
現物には古い文字列が描かれたままである。

注意すべき点として、**この図は通常の通し実行では再生成されない**。生成関数 `fig_coverage_shape()` の呼び出しが
`if RECOMPUTE:`（= 環境変数 `RBA_4E_RECOMPUTE=1`）で囲まれているためである（コードセル索引 40）。
`RBA_4E_RECOMPUTE=1` を立てると重い再計算も一緒に走るので、図だけを作り直すなら
その 1 行のガードを外すか、`fig_coverage_shape()` を直接呼ぶ必要がある。
**本作業では `22` には手を入れていない**（統括エージェントが編集中のため）。
