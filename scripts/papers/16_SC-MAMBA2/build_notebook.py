"""Build notebooks/16_SC-MAMBA2.ipynb from templates/RBA.ipynb structure: markdown + code cells that load the saved
intermediate results (heavy steps are the scripts in scripts/papers/16_SC-MAMBA2/, run separately; see §0 table).
Execute with: jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.kernel_name=rba-sc-mamba2"""
import json, nbformat as nbf
REPO = "/home/ubuntu/rba-experiments"
tmpl = nbf.read(f"{REPO}/templates/RBA.ipynb", as_version=4)
setup_src = tmpl.cells[2].source.replace('PAPER_ID, METHOD = "<NN>", "<Method>"', 'PAPER_ID, METHOD = "16", "SC-MAMBA2"')
setup_src = setup_src.replace('"dataset": "<name/version>", "split": "<original split definition>", "seeds": [],',
    '"dataset": "GEARS Norman (Dataverse 6154020), no GO filter", "split": "cell-gears 0.0.2 simulation, seed 1 (train_gene_set_size=0.75)", "seeds": [1],')
env_src = tmpl.cells[7].source
M, C = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
M("# RBA Notebook — `16 SC-MAMBA2`\n\nRetrospective Benchmark Audit, Phase 2/3. 構造は `templates/RBA.ipynb`。報告書: `docs/audits/16_SC-MAMBA2.md`。\n"
  "重い処理は `scripts/papers/16_SC-MAMBA2/` のスクリプトで実行済みで、本 Notebook はその中間結果を読み込んで表示・集計する（kernel `rba-sc-mamba2`）。\n\n"
  "| 処理 | スクリプト | 出力 |\n|---|---|---|\n| Fig. 4a 報告値の読み取り | `read_fig4a.py` | `results/16_SC-MAMBA2/fig4a_reported_values.tsv` |\n"
  "| 分割の再生成 | `make_split.py`, `build_cell_graphs.py` | `results/16_SC-MAMBA2/split/` |\n| 最小限の修正 | `apply_minimal_fixes.py` → `patches/*.diff` | `/data/rba/runs/16_SC-MAMBA2/work/` |\n"
  "| 原著再現（GPU） | `run_fig4.sh`（`gpu_run.sh` 経由） | `/data/rba/runs/16_SC-MAMBA2/<label>/` |\n| 加法モデル | `eval_additive.py` | `results/16_SC-MAMBA2/additive/` |\n"
  "| 報告値参照比較・図 | `compare_reported.py` | `fig4a_reported_vs_additive.tsv`, `figures/` |\n| 対応比較 | `claim_audit.py` | `paired_comparison_<label>.tsv` |"),
M("## 0. Setup"), C(setup_src),
M("## 1. Paper Information\n| 項目 | 内容 | 出典 |\n|---|---|---|\n| Title | SC-MAMBA2: Leveraging State-Space Models for Efficient Single-Cell Ultra-Long Transcriptome Modeling | bioRxiv |\n"
  "| Authors / Year / Venue | Zhao Y, Zhao B, et al. / 2024 / bioRxiv preprint（査読版なし） | 文献監査 §1 |\n| DOI | 10.1101/2024.09.30.615775（v2, 2024-10-26） | |\n"
  "| Official code (commit) | github.com/xtalpi-xic/SC-MAMBA2 @ 7f169a1（CC BY-NC 4.0）; 重み Zenodo 14404063 | |\n| Literature audit | `docs/literature/candidates/C05_SC-MAMBA2.md` | |"),
M("## 2. Original Claims（判定前に記入）\n| Claim ID | 主張（引用） | 根拠 | 尺度 | サブグループ | 主要比較 |\n|---|---|---|---|---|---|\n"
  "| C1 | \"SC-MAMBA2 consistently outperformed other methods, achieving at least a 5% higher Pearson correlation with measured gene expression changes (Fig. 4a)\" | Fig. 4a | pearson_delta, pearson_delta_de | Average, Seen0, Seen1, Seen2, Single Unseen | yes |\n"
  "| C2 | \"SC-MAMBA2 excelled in two-gene perturbations, especially when neither gene had been seen during fine-tuning\" | Fig. 4a（本文は 4b と誤参照） | 同上 | Seen0 | yes |\n\n"
  "主要比較（事前指定）: Fig. 4a の各サブグループ × 2 指標における SC-MAMBA2 vs 比較手法。加法モデルが適用できるのは Seen2 のみ（Phase 0 の見込み、§11 で確認）。それ以外は副次的。"),
M("## 3. Literature Audit（Phase 2 で判明した点）\n- 重みは 24 Mamba 層・72.1M パラメータ（fp32）。`args.json` の nlayers=12、本文の 625M とは不一致。\n"
  "- 公式スクリプトは `nhead`(8) を `mamba_layer` の位置引数に渡すため、重みの読み込み（strict）で `Unexpected key(s)` となる。\n"
  "- `MambaGenerator` は `ClsDecoder` を import しておらず構築時に NameError、`_encode` は未定義の `self.mamba_encoder` を呼ぶ、`pred_perturb` は forward に無い引数を渡す、`preprocess.py` は `scmamba` を import する。\n"
  "- `[PS]` は epochs=1。v1 の n=138 は本分割の train 条件数（ctrl 含む）と一致。"),
M("## 4. Computational Environment"), C(env_src + "\nimport mamba_ssm, causal_conv1d, gears.version\nENV.update(mamba_ssm=mamba_ssm.__version__, causal_conv1d=causal_conv1d.__version__, cell_gears=gears.version.__version__)\nENV"),
C("DEVIATIONS += [\n {'item':'python','original':'記載なし','rba':'3.10','reason':'scgpt<3.11, mamba-ssm cp310 wheel'},\n"
  " {'item':'mamba-ssm/causal-conv1d','original':'2.2.2/1.4.0 (build 方法記載なし)','rba':'公式 prebuilt wheel cu122 torch2.1','reason':'pip install が取得する wheel と同一; sm_89 ソースビルドなし'},\n"
  " {'item':'transformers','original':'4.45.0.dev0','rba':'4.44.2','reason':'dev 版は未公開'},\n {'item':'flash_attn, faiss-gpu','original':'1.0.4, 1.7.2','rba':'省略','reason':'摂動予測の経路で未使用'},\n"
  " {'item':'jax/flax/chex/optax/orbax-checkpoint','original':'固定','rba':'resolver 任せ','reason':'requirements.txt が numpy 1.23.2 と chex 0.1.86 で矛盾'},\n"
  " {'item':'gears','original':'同梱 gears (DistributedSampler) か pip 0.0.2 か不明','rba':'pip cell-gears 0.0.2','reason':'同梱版は単一 GPU で失敗; inference.py は同一'}]\npd.DataFrame(DEVIATIONS)"),
M("## 5. Data Acquisition"), C("pd.read_csv(RES_DIR/'provenance.tsv', sep='\\t')"),
M("## 6. Data Preprocessing"), C("meta = json.loads((RES_DIR/'split'/'split_meta.json').read_text())\nPREPROC = {'expression_scale':'log-normalised (GEARS processed h5ad), max %.2f'%meta['X_max'], 'gene_filter':'none (all 5,045 genes, include_zero_gene=all)', 'n_cells':meta['n_cells'], 'n_genes':meta['n_genes'], 'source_of_definition':'[PS] L71, L169, L286; n_bins=0'}\nPREPROC"),
M("## 7. Original Data Split"), C("print(json.dumps({k: meta[k] for k in ['cell_gears_version','h5ad_md5','split_file_md5','subgroup_counts','sets']}, indent=1))\nsets = pd.read_csv(RES_DIR/'split'/'split_sets.tsv', sep='\\t')\nSPLITS = {1: {k: sets[sets.set==k].condition.tolist() for k in ('train','val','test')}}\nsplit_summary(SPLITS)"),
M("## 8. Original Benchmark Reproduction\n報告値は Fig. 4a のベクター図形から読み取った値（`read_fig4a.py`）。再現値は最小限の修正を加えた公式単一 GPU スクリプト（`[PS]`, epochs=1）の実行結果（存在する場合）。"),
C("rep = pd.read_csv(RES_DIR/'fig4a_reported_values.tsv', sep='\\t')\nprint(rep.pivot_table(index=['panel','metric'], columns='method', values='value').round(3))\n"
  "import glob\nfor f in sorted(glob.glob(str(RES_DIR/'reproduced_subgroup_means_full_ps_seed*.tsv'))):\n    lab = f.split('means_')[1][:-4]; r = pd.read_csv(f, sep='\\t', index_col=0)\n    print('\\nreproduced', lab); print(r.round(4))\n"
  "    for p in r.index:\n        for m in r.columns:\n            v = rep[(rep.panel==p)&(rep.metric==m)&(rep.method=='SC-MAMBA2')].value\n"
  "            REPRO.append({'figure_table':'Fig4a','metric':m,'subgroup':p,'split_or_seed':'split seed1 / train seed0 ('+lab+')','method':'SC-MAMBA2','reported':float(v.iloc[0]),'reported_sd':np.nan,'reproduced':r.loc[p,m],'reproduced_sd':np.nan,'n_rep_reported':'報告なし','n_rep_reproduced':1,'implementation':'official_modified','note':'reported read from vector figure'})\n"
  "repro_table(REPRO)"),
M("### 8.1 3 学習 seed（0, 1, 2）の平均と範囲\n統括了承（2026-12-12）による追加 seed。分割 seed 1 と control ペアリングは共通。"),
C("pd.read_csv(RES_DIR/'repro_vs_reported_3seeds.tsv', sep='\\t').round(4)"),
M("## 9. Additive-Single / 10. Additive-Regression\n`eval_additive.py`（`rba_additive` 無変更、mode=set、主: train、感度: train+val、λ は train 内 CV）。"),
C("print(json.loads((RES_DIR/'additive'/'regression_fit.json').read_text()))\npd.read_csv(RES_DIR/'additive'/'additive_subgroup_means.tsv', sep='\\t')"),
M("## 11. Baseline Audit"),
C("app = pd.read_csv(RES_DIR/'additive'/'applicability_summary.tsv', sep='\\t'); APPLIC.append(app.assign(figure_table='Fig4a', split_or_seed='seed1')); display(app)\n"
  "pc = pd.read_csv(RES_DIR/'additive'/'applicability_per_condition.tsv', sep='\\t'); pc[(pc.subgroup=='Seen2')&(pc.info_scope=='train')]"),
C("cmp = pd.read_csv(RES_DIR/'fig4a_reported_vs_additive.tsv', sep='\\t'); cmp[cmp.panel=='Seen2'].round(4)"),
C("from IPython.display import Image; Image(str(RES_DIR/'figures'/'fig4a_reported_plus_additive.png'))"),
C("for f in sorted(glob.glob(str(RES_DIR/'paired_comparison_*.tsv'))):\n    print(f); display(pd.read_csv(f, sep='\\t').round(4))"),
M("## 12. Metric Audit（副解析）\nPhase 4 で行う（本フェーズでは実施しない）。"),
M("## 13. Ablation Audit\n原著に摂動予測のアブレーションは無い（文献監査 §12）。追加実行はしない。"),
M("## 14. Claim Audit（暫定）\n不確かさの階層: split 1 つ（seed 1）、学習 seed 1 回（`[PS]` set_seed(0)）。→ test 条件単位の対応付き bootstrap（10,000 回）、感度解析として遺伝子クラスター bootstrap（§7.2-3）。"
  "学習乱数の変動は推定できない（反復 1 回）。判定は `docs/audits/16_SC-MAMBA2.md` §7 に記載。"),
C("p = RES_DIR/'claims.tsv'\nif p.exists() and p.stat().st_size > 5: CLAIMS = pd.read_csv(p, sep='\\t').to_dict('records')\npd.DataFrame(CLAIMS)"),
M("## 15. Limitations\n報告書 §8 を参照。報告値は図からの読み取り。原著の比較手法（GEARS, scGPT, scFoundation）は再実行していない。"),
M("## 16. Summary（保存）"),
C("UNCONFIRMED += [{'item':'Fig.4a を生成したスクリプト・重み・epoch'},{'item':'比較手法の実行条件'},{'item':'Supplementary の数値表'}]\nsave_outputs()"),
]
nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "rba-sc-mamba2", "display_name": "rba-sc-mamba2", "language": "python"}})
# helper definitions from the template: split_summary (cell 14), repro_table (cell 16), save_outputs (cell 28)
nb.cells.insert(3, C(tmpl.cells[14].source + "\n\n" + tmpl.cells[16].source + "\n\n" + tmpl.cells[28].source.replace("# save_outputs()", "") + "\nimport glob"))
nbf.write(nb, f"{REPO}/notebooks/16_SC-MAMBA2.ipynb")
print("written", len(nb.cells))
