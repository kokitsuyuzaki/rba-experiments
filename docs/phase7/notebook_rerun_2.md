# Phase 7 追加確認（2 回目）— Notebook 24 の通し実行、Notebook 18 の退行確認、Notebook 20–23 のキャッシュパス整合

- 作業日: 2026-12-27（UTC 04:08–04:30）
- 担当: サブエージェント（**CPU のみ。GPU・AWS 操作・データ削除は行っていない**）
- 起点コミット: `9175964`（`git rev-parse HEAD`。作業中も変わっていない。commit・push は行っていない）
- 前回の報告: `docs/phase7/notebook_rerun.md`（**本作業では書き換えていない**）
- バックアップ: `/data/tmp/phase7b_backup/`
  - `phase5_before/`（`results/phase5/` 全 35 ファイル、888 KB、rsync）
  - `phase5_before.md5`（35 ファイルの md5）
  - `24_IntegratedAnalysis.before.ipynb`（実行前の Notebook）
  - `24_IntegratedAnalysis.rerun1.ipynb` / `.rerun2.ipynb`、`nb24_run1.log` / `nb24_run2.log`
- `/data` のマウント確認: `findmnt /data` → `/dev/nvme1n1 ext4 rw`（OK）

---

## 0. 結論（先に要点）

1. **`notebooks/24_IntegratedAnalysis.ipynb` は先頭から最後まで通し実行でき、最終セルも通った**
   （kernel `rba-additive`、29/29 コードセル、所要 4.5 秒、`execution_count` は 1〜29 の連番、エラー出力 0）。
   保存済み出力の `76 passed` は **`141 passed` に更新**された。
2. 前回（`notebook_rerun.md` §5.2）の失敗は **Notebook のコードの不具合ではなく、当時のリポジトリの状態**（`2 failed, 138 passed`）
   が原因だった。今回はテストが 141 passed の状態で実行したため、同じコードのままでも通る。
3. それとは別に、**最終セルの合否判定そのものに誤りがある**ことを確認したので、1 箇所だけ直した（§3）。
   `assert "passed" in r.stdout and "failed" not in r.stdout` は、
   **xfail が 1 件でもあると（"1 xfailed" に "failed" が含まれるため）全件成功でも落ちる**。
   実際に再現実験で確かめた（§3.2）。終了コードによる判定に置き換えた。**数値・判定は一切変えていない。**
4. **`results/phase5/` の 35 ファイルのうち、TSV 24 本と PNG 5 枚はバイト単位で完全一致**した。
   差が出たのは SVG 5 枚だけで、正規化すると差分 0 行（`<dc:date>` と matplotlib の乱数要素 ID のみ）。
   **最終的に `results/phase5/` はバックアップとバイト単位で完全一致**している（SVG 5 枚は復元した）。
5. **Notebook 18 の `prop` 上書き問題は再発していない**（`prop_methods` へのリネームが残っている。§4）。**静的確認のみ。**
6. **Notebook 20–23 が読む入力・キャッシュのパスはすべて実在する**（欠落 0 件）。
   4 本とも `execution_count` は 1..N の連番で未実行セルは 0 件。**静的検査のみ。**
7. **本作業終了時点で `pytest -q tests/` は `2 failed, 139 passed`**。
   2 件とも**並行作業による `manuscript/manuscript.md` の編集途中**が原因で、本作業とは無関係である（§6）。

---

## 1. 実行した Notebook

| 項目 | 値 |
|---|---|
| Notebook | `notebooks/24_IntegratedAnalysis.ipynb` |
| kernel（`metadata.kernelspec.name`） | `rba-additive` → `/data/conda/envs/rba-additive/bin/python`（`~/.local/share/jupyter/kernels/rba-additive/kernel.json`） |
| 実行方法 | `nbclient`（`/data/tmp/phase7_backup/tools/run_nb.py`、前回フェーズが作成したもの。`allow_errors=False`、per-cell timeout 3600 秒）。実行ドライバは `rba-jupyter` 環境（nbformat 5.11.1 / nbclient 0.11.0、Python 3.12.16）、計算を行うカーネルは `rba-additive` |
| cwd | `notebooks/`（`resources.metadata.path`） |
| コードセル | 29 / 29 完走 |
| 所要時間 | 1 回目 4.5 秒 / 2 回目（§3 の修正後）4.5 秒 |
| `execution_count` | **1〜29 の連番**（最終セル = 29） |
| エラー出力を含むセル | **0** |
| 最終セルの出力 | `141 passed in 0.80s` |

カーネル環境: Python 3.11.18 / pandas 2.2.3 / numpy 1.26.4 / matplotlib 3.11.2 / scipy 1.17.1 / pytest 9.2.0。

実行の前に `results/phase5/` を `/data/tmp/phase7b_backup/phase5_before/` へ rsync でコピーした（**コピーのみ。削除はしていない**）。

### 1.1 どの環境で実行すべきかの特定根拠

- `notebooks/24_IntegratedAnalysis.ipynb` の `metadata.kernelspec` = `{"name": "rba-additive", "language": "python"}`。
- `CLAUDE.md` §4「共通環境: … `rba-additive`（加法モデル・検証）」。
- `docs/phase7/notebook_rerun.md` §1.1 の表でも 24 の kernel は `rba-additive`。
- 最終セルは `sys.executable` で pytest を起動するため、**カーネルが `rba-additive` であればテストも `rba-additive` で走る**
  （タスク D の実行コマンドと同じ Python）。

---

## 2. 前回報告されたエラーの原因

前回（`docs/phase7/notebook_rerun.md` §5.2）の失敗は最終セル（コードセル索引 28、セル索引 47）の次の行である。

```python
assert "passed" in r.stdout and "failed" not in r.stdout
```

当時のテストは `2 failed, 138 passed` だったため、`"failed" not in r.stdout` が偽になって `AssertionError` となった。
**Notebook が参照するリポジトリの状態（原稿の推敲が並行して進んでいたこと）に起因する失敗**であり、
Notebook 側のロジックの誤りではない。本作業の時点ではテストが 141 passed に戻っていたため、
**コードを変更する前の 1 回目の通し実行でも最終セルは通った**（`nb24_run1.log`、`exit=0`、エラー出力 0）。

したがって「保存済み出力が 76 passed のままだった」のは、**最終セルが前回失敗したために Notebook を上書きしなかった**
（前回報告 §5.2 の判断）結果であり、今回の通し実行で `141 passed` に更新された。

### 2.1 タスク A で想定された他の原因について（いずれも該当しなかった）

| 想定された原因 | 確認結果 |
|---|---|
| `sys` が未 import | **該当しない**。コードセル索引 0 で `import os, sys, json` 済み |
| テスト数のハードコード | **該当しない**。最終セルは `r.stdout` の最終行を印字するだけで、件数を固定していない。リポジトリ内に `76 passed` 等を固定したテストも無い（`grep -rn "76 passed\|140 passed\|141 passed" --include=*.py`→ `tests/` に該当なし） |
| pytest を Notebook 内から呼ぶ再帰的依存 | **実害は無い**。`tests/test_phase6.py::test49` は全 Notebook の `execution_count` を**ディスク上のファイル**について調べる。nbclient は実行後にまとめて書き出すので、最終セルの pytest が見るのは**直前にコミットされていた版**である。無限再帰にはならないが、**同じ実行の結果を自分で検証してはいない**（§7.2 に未確認事項として記載） |
| `"failed"` の文字列判定の脆さ | **該当した。唯一の実質的な問題**（§3） |

---

## 3. 加えた修正（1 箇所のみ）

### 3.1 修正の内容

場所: `notebooks/24_IntegratedAnalysis.ipynb` の最終コードセル（コードセル索引 28 = セル索引 47）。

修正前:

```python
print(r.stdout.strip().splitlines()[-1])
assert "passed" in r.stdout and "failed" not in r.stdout
```

修正後:

```python
print(r.stdout.strip().splitlines()[-1])
# 判定は pytest の終了コードで行う（0 = 収集したテストがすべて成功）。文字列 "failed" の
# 有無による判定は、xfail があると "1 xfailed" に引っかかって誤って落ち、逆に全件 skip
# されても通ってしまう。終了コードは 1=失敗 / 5=収集 0 件 なので、そのほうが厳密である。
# "passed" の確認は「1 件以上が実際に成功した」ことを残すために併記する。
assert r.returncode == 0 and "passed" in r.stdout, (
    f"pytest が通らない (returncode={r.returncode})\n" + r.stdout[-3000:] + r.stderr[-2000:]
)
```

`git diff --stat notebooks/24_IntegratedAnalysis.ipynb` はコードとしては **7 行追加・1 行削除**（ほかは出力・実行時刻の更新）。

### 3.2 なぜこの修正が正しいか（再現実験で確認した）

スクラッチ領域に意図的な xfail と失敗を含むダミーのテストを作り、新旧の判定式を比較した
（`/data/conda/envs/rba-additive/bin/python`、pytest 9.2.0。**リポジトリの `tests/` には一切触れていない**）。

| ダミーテストの構成 | pytest の最終行 | `returncode` | 旧判定 | 新判定 |
|---|---|---|---|---|
| 成功 1 件・xfail 1 件（**失敗なし**） | `1 passed, 1 deselected, 1 xfailed in 0.02s` | 0 | **False（誤って落ちる）** | **True（正しい）** |
| 成功 1 件・失敗 1 件・xfail 1 件 | `1 failed, 1 passed, 1 xfailed in 0.03s` | 1 | False | **False（正しい）** |

- 旧判定は、**全件成功していても xfail が 1 件あるだけで落ちる**（`"1 xfailed"` が部分文字列 `"failed"` を含むため）。
  現在の `tests/` に xfail はまだ無いが（`grep -rn "xfail" tests/` → 0 件）、追加された時点で Notebook が壊れる。
- 旧判定は逆に、**全件が skip された場合も素通り**しうる（`tests/test_phase5.py:211,219,237,245` に
  `@pytest.mark.skipif(not os.path.exists(LEDGER))` がある）。終了コードは skip のみでも 0 なので、
  そこは `"passed" in r.stdout` を併記して従来どおりの厳しさを保った。
- **緩める方向の修正ではない**: 失敗がある場合は新旧どちらも落ちる。新判定は旧判定が通すケースを増やしていない
  （増えるのは「xfail があるが失敗は無い」場合のみで、これは本来通るべき状態である）。
- **数値・判定基準・出力表は一切変えていない**（このセルは集計表の一覧を印字するだけで、何も計算・保存しない）。

### 3.3 修正後の再実行

修正した Notebook をもう一度先頭から通し実行し（`nb24_run2.log`）、その結果を
`notebooks/24_IntegratedAnalysis.ipynb` に反映した。29/29 完走、`execution_count` 1〜29、エラー出力 0、最終セルは `141 passed`。

---

## 4. `results/phase5/` の差分検証

| 比較 | 結果 |
|---|---|
| TSV 24 本（`t01`–`t15`、`paper_ledger.tsv` を含む） | **35 件中すべて md5 一致** |
| PNG 5 枚（`fig1`–`fig5`） | **md5 一致（画素まで同一）** |
| SVG 5 枚（`fig1`–`fig5`） | md5 が変化。サイズはすべて同一バイト数 |

SVG 5 枚の差は、前回報告 §5.3 と同じく **`<dc:date>` の生成時刻と matplotlib が毎回振り直す要素 ID のみ**であった。
`sed` で `<dc:date>` と 8–12 桁の 16 進 ID を正規化すると**差分 0 行**になる。

| ファイル | 生の差分行数 | 正規化後 | バイト数（前/後） |
|---|---|---|---|
| `fig1_verdicts.svg` | 140 | **0** | 62666 / 62666 |
| `fig2_applicability.svg` | 172 | **0** | 85835 / 85835 |
| `fig3_three_events.svg` | 92 | **0** | 58245 / 58245 |
| `fig4_reproduction_axes.svg` | 188 | **0** | 73280 / 73280 |
| `fig5_dataset_concentration.svg` | 92 | **0** | 46735 / 46735 |

対応する PNG が画素まで一致していることと合わせ、**図の中身は完全に再現している**。
指示どおり、この 5 枚は**バックアップ版に戻した**。復元後に 35 ファイルの md5 を取り直し、
`diff phase5_before.md5 phase5_final.md5` が**空**であることを確認した。

**意図しない数値差は 1 件も無かった。** とくに、`results/phase5/` の TSV は
`manuscript/tables/table_S1,S1b,S2a,S2b,S2c,S3,S4a,…` の出典として
`tests/test_phase6.py::test44` がバイト一致を課しているが、TSV がバイト単位で一致したため影響は無い。

---

## 5. Notebook 18 の退行確認（**静的確認のみ。再実行していない**）

**再実行していない理由**: CPU で約 6 分かかり、`results/phase4/metric_audit/` を全面的に書き換える。
他のエージェントが `results/phase4` を読んでいるため（指示および前回報告 §6.3 の事故）。
以下は `notebooks/18_MetricAudit.ipynb` の JSON を読んだだけの**静的検査**であり、
「上から順に実行できる」ことを保証するものではない（前回報告 §7 と同じ限定）。

| 確認項目 | 結果 |
|---|---|
| コードセル数 | 50 |
| 未実行セル | **0 件** |
| `execution_count` | **1〜50 の連番** |
| エラー出力を含むセル | **0** |
| 作業ツリーと HEAD の差 | **無し**（`git status` に `notebooks/18_MetricAudit.ipynb` は現れない。= コミット `9175964` の版そのもの） |

`prop` の上書き問題の退行確認（`grep` 相当の静的走査）:

| コードセル索引（セル索引） | `prop` 系の出現 |
|---|---|
| 20（35） | `prop = nochange_df[nochange_df["is_proposed_method"]]` — **DataFrame を束縛**（上流） |
| 21（36） | `if len(prop):` / `prop.groupby(...)` — DataFrame として使用 |
| **43（74）** | **`prop_methods = sorted(m for m in g["method"] if is_proposed(pk, m))`** — リネームが残っている。`if not prop_methods:` / `for pm, am in [(a, b) for a in prop_methods for b in ADDI]` も `prop_methods` を使用。前回入れた理由のコメント 3 行も残存 |
| 46（78） | `if len(prop):` / `prop["metric"].unique()` — 図 2。ここで `prop` が DataFrame でないと `TypeError` になる |

**ローカル変数 `prop` への再束縛はコードセル 43 には存在しない。退行していない。**

---

## 6. Notebook 20–23 のキャッシュパス整合（**静的検査のみ。再実行していない**）

**再実行していない理由**: GPU は不要だが、`results/phase4/{nonadditive,noise_ceiling,learning_curve}` を書き換えるため
（指示。他のエージェントが `results/phase4` を読んでいる）。
以下はコードセルを `ast` で解析してパス式を抽出し、ファイルシステム上の存在だけを確認した結果である。
**値の再現を確認したものではない。**

### 6.1 実行記録の状態

| Notebook | kernel | コードセル | `execution_count` | 未実行セル | エラー出力 |
|---|---|---|---|---|---|
| `20_NonAdditiveEffect.ipynb` | rba-additive | 47 | **1〜47 の連番** | 0 | 0 |
| `21_NoiseCeiling.ipynb` | rba-additive | 32 | **1〜32 の連番** | 0 | 0 |
| `22_LearningCurve.ipynb` | rba-additive | 54 | **1〜54 の連番** | 0 | 0 |
| `23_Simulation.ipynb` | rba-additive | 11 | **1〜11 の連番** | 0 | 0 |

### 6.2 入力・キャッシュパスの存在確認（結論: **欠落 0 件**）

#### 20_NonAdditiveEffect（`CACHE = /data/rba/processed/phase4c`、`OUT = results/phase4/nonadditive`）

| パス | 存在 | 役割 |
|---|---|---|
| `/data/rba/processed/phase4c/{prefix}_pseudobulk.npz` | あり（ディレクトリ） | 疑似バルクのキャッシュ |
| `/data/rba/processed/phase4c/eps_splithalf_lognorm.npz` | **あり**（157.9 MB, 12-22 01:50） | ノイズ補正用 ε |
| `/data/rba/processed/phase4c/model_eps_percondition.tsv.gz` | **あり** | 手法別 ε |
| `/data/rba/processed/phase4c/additive_scaled_alpha.tsv` | **あり** | スケーリング係数 |
| `/data/rba/processed/phase4c/samsvae_eps.tsv.gz` | **あり** | 17 SAMS-VAE の ε |
| `/data/rba/processed/phase4c/eps_zero_null.tsv` | **あり** | ε=0 帰無分布（前回報告 §5.1 の対象） |
| `/data/rba/processed/phase4c/strat_independent.tsv.gz` | **あり** | 層別 |
| 原データ h5ad 6 本（`raw/gears/norman`, `raw/biolord`, `raw/sclambda/drive`, `processed/01_CPA`, `processed/05_scFoundation`, `processed/14_GenePert`） | **すべてあり** | 前処理版の比較 |
| 分割ファイル（02, 03, 04, 13, 15, 16 の `norman*_simulation_*_0.75*`） | **すべてあり**（10/10/2/10/2/2 件） | 原著分割 |
| `/data/rba/processed/08_Scouter/scouter_split_table_*.tsv` | **あり**（5 件） | 08 の分割 |
| 予測値（`runs/02_GEARS/{gears,no_perturb}_seed*/test_means.npz` 各 5、`runs/03_AttentionPert/preds/split*_rep*.npz` 25、`runs/04_scGPT/*_seed*/test_condition_means.npz` 6、`runs/08_Scouter/scouter_*/pred_means_*.pkl` 15、`runs/13_biolord/biolord/cpu_lr0.1_seed{0,1,2}/pred_split*_*.pkl` 各 20、`runs/15_scGenePT/published_seed42/*/rba_published_condmeans.npz` 6、`runs/16_SC-MAMBA2/full_ps_seed*/test_res.npz` 3、`runs/17_SAMS-VAE/ate/*.model_ate.h5ad` 100） | **すべてあり** | 各論文の予測 |

注: 重い計算は `force=False`（1 箇所）でキャッシュ優先。環境変数による再計算スイッチは無い。

#### 21_NoiseCeiling（`CACHE = /data/rba/processed/phase4d`、`OUT = results/phase4/noise_ceiling`）

`/data/rba/processed/phase4d/` に 32 ファイルがあり、Notebook が参照する
`X_f32.npy`(1.84 GB)・`prep_meta.npz`・`prep_aux.pkl`・`sf_X_f32.npy`・`sf_meta.npz`・`sf_aux.pkl`・`orientation_reps.tsv.gz`、
および `{tag}` 付きの一式（`""` / `canon_` / `pooled_` / `guide_` / `sf_` / `sf_canon_` の
`splithalf_reps.tsv.gz`, `splithalf_sq.npz`, `ctrl_sharing_matched.tsv.gz`, `batch_reps.tsv.gz`,
`downsample_reps.tsv.gz`, `downsample_excluded.tsv`, `ceiling.tsv` 等）は**すべて存在する**。
リポジトリ内から読む `results/05_scFoundation/degenerate_de_check.tsv`、`results/07_AIDO.Cell/degenerate_de_check.tsv`、
`results/phase4/noise_ceiling/{ceiling_per_combo_scfoundation,ceiling_vs_methods}.tsv` も**存在する**。
重い計算は `force=False`（6 箇所）でキャッシュ優先。

#### 22_LearningCurve（`CACHE = /data/rba/cache/phase4e`、`OUT = results/phase4/learning_curve`）

| 群 | 結果 |
|---|---|
| `/data/rba/cache/phase4e/` の 14 ファイル（`norman_gears_*` 6、`wessels_*` 4、`replogle_*` 4） | **すべてあり**。ただし `wessels_*` 4 件の mtime は **12-27 01:35**（= 前回フェーズの通し実行で作られたもの）、`norman_gears_*` は 12-22 01:08–01:15、`replogle_*` は 12-22 03:08 |
| `/data/rba/processed/phase4d/{X_f32.npy, prep_meta.npz}`（4D との突合用） | **あり** |
| `/data/rba/processed/phase4c/eps_splithalf_lognorm.npz`（ε の構造解析） | **あり** |
| 原データ: `raw/gears/norman`, `raw/cpa/...Norman2019_prep_new.h5ad`, `raw/gears_dataverse6894431/norman2019`, `raw/pertadapt_onedrive/norman`, `raw/scfoundation/figshare/...`, `raw/sclambda/drive`, `raw/scpert_figshare/Norman_2019.h5ad`, `raw/biolord`, `raw/scperturb_zenodo13350497/WesselsSatija2023.h5ad`, `processed/06_GeneCompass/...`, `processed/14_GenePert/{emb/GPT-4_subset.pkl, wessels_genepert.h5ad}`, `raw/replogle2020_geo/GSM4367984_exp6.{cell_identities.csv.gz,features.tsv.gz,barcodes.tsv.gz}` | **すべてあり** |
| `results/phase4/learning_curve/` の自己参照 TSV（`learning_curve_runs.tsv` ほか 40 本） | **すべてあり**（同ディレクトリに 70 ファイル） |

重い計算は `RECOMPUTE = os.environ.get("RBA_4E_RECOMPUTE", "0") == "1"` で制御され、既定ではキャッシュと既存 TSV を読む。

#### 23_Simulation（`OUT = results/phase4/learning_curve`）

外部データは読まない。`results/phase4/learning_curve/simulation_runs.tsv` の有無で再計算を決め、
`simulation_winner_by_structure.tsv`・`simulation_winner_ofat.tsv` を書く。
3 ファイルとも**存在する**。`RBA_4E_RECOMPUTE` による再計算スイッチあり。

### 6.3 「失われているもの」の有無

**無い。** 4 本が読むパスはすべて実在した。したがって「生成すれば再現できるもの」「失われているもの」の区別が必要な
ケースは発生していない。参考として、仮にキャッシュを消した場合の生成元は次のとおり（**今回は実行していない**）:

| キャッシュ | 生成するセル |
|---|---|
| `/data/rba/cache/phase4e/norman_gears_*` | `22_LearningCurve` コードセル 4（`if RECOMPUTE or not (CACHE / "norman_gears_pseudobulk.pkl").exists():`） |
| 同 `wessels_*` | `22_LearningCurve` コードセル 27 |
| 同 `replogle_*` | `22_LearningCurve` コードセル 46 |
| `/data/rba/processed/phase4d/{X_f32.npy, prep_meta.npz, prep_aux.pkl}` | `21_NoiseCeiling` コードセル 0 の `load_data()`（`raw/gears/norman/perturb_processed.h5ad` から再生成） |
| 同 `sf_*` | `21_NoiseCeiling` コードセル 23（`processed/07_AIDO.Cell/.../perturb_processed.h5ad` から） |
| 同 `{tag}splithalf_reps` 等 | `21_NoiseCeiling` コードセル 9・11・14・16（`force=True` が必要） |
| `/data/rba/processed/phase4c/*` | `20_NonAdditiveEffect` の各セル（`force=True` が必要） |

---

## 7. テスト結果（タスク D）

```
$ cd /home/ubuntu/rba-experiments && /data/conda/envs/rba-additive/bin/python -m pytest -q tests/
```

| 時点 | 結果 |
|---|---|
| 作業開始時（04:09） | **141 passed**（failed 0 / skipped 0） |
| Notebook 24 の通し実行中（04:14、最終セル内から） | **141 passed** |
| **作業終了時（04:28）** | **2 failed, 139 passed**（skipped 0） |

- conda 環境: `/data/conda/envs/rba-additive`（Python 3.11.18、pytest 9.2.0）
- コミットハッシュ: `9175964198f209d5595f8271dbedeec66c257653`

### 7.1 終了時に落ちている 2 件は並行作業によるもの

| テスト | 失敗の内容 |
|---|---|
| `tests/test_phase6.py::test35_manuscript_states_the_single_dataset_limitation` | `assert "17 benchmark designs applied to one experiment" in text`（`manuscript/manuscript.md`） |
| `tests/test_phase6.py::test46_reporting_table_separates_verified_from_unverified` | `assert "**Table 2 | Recommended reporting" in text`（同上） |

**本作業とは無関係であることの根拠**:

1. どちらも `manuscript/manuscript.md` の本文のみを読む。**本作業は `manuscript/` 以下を一切編集していない**。
2. HEAD 版（`git show HEAD:manuscript/manuscript.md`）で同じ判定を手で実行すると
   **test46 は成立する**（Table 2 の見出しあり、項目 15 件・未検証 1 件）。作業ツリーの版では見出しが消えている。
3. 作業中の `git status` は `manuscript/manuscript.md`・`manuscript/figure_legends.md`・`manuscript/supplementary_methods.md` が
   継続的に変化している（manuscript.md の mtime 04:14:46 は本作業の 2 回目の実行の直後）。
   前回報告 §6.2 と同様、**原稿の推敲が並行して進んでいる**。
4. 作業開始時（04:09）には 141 passed であり、**本作業が触った 2 ファイル
   （`notebooks/24_IntegratedAnalysis.ipynb` と復元した SVG 5 枚）を読むテストは落ちていない。**

### 7.2 これが意味すること（重要）

`24_IntegratedAnalysis` の最終セルは**リポジトリ全体のテストに合否を委ねている**ため、
**原稿の編集が途中の状態でこの Notebook を通し実行すると、Notebook のコードが正しくても最終セルで落ちる。**
前回の失敗もこれであった。**この Notebook の通し実行は、作業ツリーが整合した状態で行う必要がある。**

---

## 8. 未確認事項

1. **最終セルの pytest は、同じ実行で書き出される自分自身の `execution_count` を検証していない。**
   nbclient / `nbconvert --inplace` はセルの実行がすべて終わってからファイルを書くため、
   `tests/test_phase6.py::test49`（全 Notebook の実行順）が読むのは**直前にディスクにあった版**である。
   今回は実行後に別途 `execution_count` が 1〜29 の連番であることを確認した（§1）が、
   Notebook の中でそれが自動検証されているわけではない。**この構造上の限界は修正していない**（修正は「最小限」を超えるため）。
2. **Notebook 20–23 は静的検査のみで、再実行していない。** パスが実在することは確認したが、
   **それらを読んで得られる値が現在の `results/` と一致するかは本作業では未確認**
   （前回報告 §1.1 が集計・判定・作図の経路については一致を確認している）。
3. **重い計算そのもの（`RBA_4E_RECOMPUTE=1` / `force=True`）は実行していない**（前回報告 §8.1 と同じ。未確認のまま）。
4. `22_LearningCurve` のラベル変更（前回報告 §11.4、`pre-registered threshold +0.05` → `threshold +0.05, set in advance`）に対応する
   図 `results/phase4/learning_curve/coverage_shape.{png,svg}` は、**今回も再生成していない**（`results/phase4` を書き換えないため）。
   現物には古い文字列が描かれたままである。
5. SVG 5 枚の差を `<dc:date>` と乱数要素 ID に帰属させた根拠は、正規化後に差分が 0 行になることと
   PNG が画素一致することである。**SVG を画像としてレンダリングして比較してはいない。**
6. `00_additive_validation.ipynb` は**今回も実行していない**（指示の範囲外。最初のセルが `pytest` を走らせるので、
   §7.1 の 2 件が落ちている現状で実行すると失敗ログが固定される）。

---

## 9. 統括エージェントへの申し送り

1. **`notebooks/24_IntegratedAnalysis.ipynb` の差分は 2 種類**である。
   (a) §3 のコード修正（7 行追加・1 行削除）、(b) 全セルの出力・実行時刻の更新（`76 passed` → `141 passed`）。
   `results/phase5/` は**バイト単位でコミット時点と完全一致**しているので、commit 対象はこの Notebook 1 本だけでよい。
2. **`pytest -q tests/` が現在 2 件落ちているのは原稿の編集途中が原因**（§7.1）。
   原稿が固まった後に `test35` / `test46` が通ることを確認してから commit するのが安全である。
   なお `test35` が要求する `"17 benchmark designs applied to one experiment"` と
   `test46` が要求する `"**Table 2 | Recommended reporting"` は、**現在の作業ツリーの原稿から消えている**。
   原稿を直すのか、テストの文言を直すのかは、原稿を編集しているエージェント／統括の判断が必要である。
3. **Notebook 24 の通し実行はリポジトリ全体のテストに依存する**（§7.2）。
   原稿ビルドや他の Notebook の再実行と同時に走らせない。前回報告 §6.3 と同じ趣旨である。
4. **`00_additive_validation.ipynb` は依然として未実行**（§8.6）。テストが全件通る状態に戻してから実行するのが適切。
5. **`22_LearningCurve` の `coverage_shape` 図は古い文言のまま**（§8.4）。再生成には `fig_coverage_shape()` の
   直接呼び出し（または `if RECOMPUTE:` ガードの一時的な解除）が必要で、`results/phase4/learning_curve` を書き換える。
6. 本作業では **commit・push を行っていない**（サブエージェントの規定）。
   バックアップ `/data/tmp/phase7b_backup/` は削除していない。必要がなくなった時点で統括の判断で整理のこと。
