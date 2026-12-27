# 注意 — `t13b_02gears_normalised_mse_variants.tsv` は最終報告値として引用しないこと

追記: 2026-12-27（Phase 6 §3.1）

この TSV の 12 行は、Phase 5 の再計算コードの誤りの影響下で計算されている。具体的には
`pivot_table(index=["additive_model","seed"])` が既定の `aggfunc='mean'` により
`scope ∈ {train, trainval}` の 2 つの学習情報範囲を黙って平均していた（本来 20 行のところ 10 行）。
さらに分母の候補に原著 Fig. 2f の公式規約（全 combo_seen2 条件の No-Perturb 平均という定数 0.6478）が
含まれていなかった。

**ファイルは Phase 5 時点の記録として残すが、数値を引用してはならない。**

- 最終報告値: `results/phase6/02_GEARS/final_values.json`
  （GEARS 0.220115 / Additive-Single 0.078104 / Additive-Regression 0.059194、No-Perturb 1.0504）
- 全組合せの検証: `results/phase6/02_GEARS/norm_mse_all_combinations.tsv`
- 経緯と原因: `docs/phase6/gears_normalized_mse.md` §4、`docs/revision_notes.md` §E
- 判定（逆転）は初版・訂正後とも変わらない: `results/phase6/02_GEARS/claim_recheck.tsv`
