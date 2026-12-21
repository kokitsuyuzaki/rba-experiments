# Phase 2 報告書 — 原著ベンチマークの再現

最終更新: 2026-12-21
対象: 監査コホート 17 論文（初期 11: 01–11、追加 6: 12–17。2026-12-10 ユーザー承認）
判定基準: `docs/experiment_plan.md` v0.3 §6（事前登録）
論文別の詳細と出典: `docs/audits/NN_<Method>.md`、数値表: `results/NN_<Method>/repro.tsv`

本報告書は **RQ1（原著ベンチマークが再現できるか）** に対応する。RQ2/RQ3 の結果は `docs/phase3_report.md` に分ける。

---

## 1. 作業の完了状況

| 項目 | 状態 |
|---|---|
| 実験計画 v0.3（17 論文へのコホート拡大、Phase 1 残課題の反映） | 完了（`docs/experiment_plan.md` §11） |
| Phase 1 残課題の実装（positional モード、対照の扱い、識別可能性） | 完了（`docs/revision_notes.md` B/C、テスト 13/13 合格） |
| 論文別サブエージェントによる再現 | 17/17 完了（うち 4 本は「実行不能」で確定） |
| GPU ジョブ | 全完了（2026-12-21T08:40:07Z に最終ジョブ `15_scGenePT/full_scgenept_ncbi+uniprot_gpt_s12` が rc=0）。実行中ジョブ 0 |
| Phase 4（Metric / Ablation Audit） | **実施しない**（今回の指示範囲外） |

## 2. 計算資源の実績

GPU は L40S 1 枚を `scripts/gpu_run.sh`（`flock /data/rba/locks/gpu.lock`）で逐次占有した。
`/data/rba/logs/gpu_queue.tsv` の START/END 対から算出した占有時間:

| 論文 | ジョブ数 | GPU 占有時間 (h) |
|---|---|---|
| 01 CPA | 3 | 25.6 |
| 02 GEARS | 2 | 2.1 |
| 03 AttentionPert | 6 | 25.3 |
| 04 scGPT | 7 | 7.2 |
| 05 scFoundation | 4 | 96.5 |
| 06 GeneCompass | 2 | 0.4 |
| 07 AIDO.Cell | 6 | 39.8 |
| 08 Scouter | 1 | 1.9 |
| 09 scLong | 1 | 0.3 |
| 10 PertAdapt | 2 | 0.1 |
| 12 scLAMBDA | 2 | 1.8 |
| 13 biolord | 3 | 2.3 |
| 15 scGenePT | 19 | 36.0 |
| 16 SC-MAMBA2 | 4 | 3.9 |
| 17 SAMS-VAE | 3 | 16.7 |
| **合計** | **65** | **259.9** |

- 11 TxPert と 14 GenePert は GPU を使用していない（それぞれ実行不能・CPU のみ）。
- 17 SAMS-VAE は 1 ジョブ内で 2 プロセスを並列実行したため、延べ GPU 時間は 32.1 h（占有時間 16.7 h）である。
- 09 scLong（1 run ≈173 h、5 run ≈860 h）と 10 PertAdapt（seed1 ≈97 h、5 seed ≈485 h）は実測に基づく見積もりで、ユーザー判断により本学習を実施していない（§4）。

## 3. 再現状況の分類（計画 v0.3 §6.2 の 7 区分）

区分は**実装の由来**であり、結果が再現されたかどうかとは別の軸である（計画 §6.2）。

| 区分 | 本数 | 論文 |
|---|---|---|
| 公式実装による再現 | 7 | 02 GEARS, 03 AttentionPert, 05 scFoundation, 08 Scouter, 12 scLAMBDA, 15 scGenePT, 17 SAMS-VAE |
| 公式実装の最小限の修正による再現 | 3 | 01 CPA, 04 scGPT, 13 biolord |
| 非公開部分の独自再実装 | 2 | 07 AIDO.Cell, 14 GenePert (Norman) |
| 実行したが再現できなかった | 1 | 16 SC-MAMBA2 |
| 実行不能 | 4 | 06 GeneCompass（非公開）, 09 scLong（計算資源・ユーザー判断）, 10 PertAdapt（計算資源・ユーザー判断）, 11 TxPert（非公開） |
| 原著の公開済み予測値による再評価 | 0（主区分として）| 08 Scouter の比較手法（GEARS, biolord）に副次的に使用 |
| 原著の報告値を参照した比較 | 0（主区分として）| 09, 10, 11, 12 の一部比較手法に副次的に使用 |

- 14 GenePert は Norman が「非公開部分の独自再実装」、Wessels データセットは「実行したが再現できなかった」（RMSE 5.44 vs 報告 3.53）。論文単位では Norman を主区分とした。
- 「公式実装による再現」でも、原著の数値を生成したコード版を特定できない例がある（02 GEARS の Fig.2f は非公開 wandb 由来で版を確認できず）。該当箇所は論文別報告書に明記した。

## 4. 実行不能・未実行の理由

| 論文 | 理由 | 根拠 | 判断 |
|---|---|---|---|
| 06 GeneCompass | 事前学習済み埋め込みが非公開。独自再生成は「非公開部分の独自再実装」に当たり実施せず | `docs/audits/06_GeneCompass.md` | 2026-12-11 ユーザー判断 |
| 09 scLong | 本学習 1 run ≈173 GPU h（実測）、5 run ≈860 GPU h | `/data/rba/logs/09_scLong/timing_bs16.log` | 2026-12-16 ユーザー判断「実施しない」 |
| 10 PertAdapt | 1 epoch ≈4.7 h（実測、batch 4 fp32）、seed1 ≈97 GPU h、5 seed ≈485 GPU h | `profile_bs4_fp32_r2` (rc=0) | 2026-12-16 ユーザー判断「しない」 |
| 11 TxPert | 学習ループ・Norman 用 config/checkpoint が非公開。最良モデルは非公開 KG（PxMap/TxMap）に依存 | `docs/audits/11_TxPert.md` | 2026-12-11 ユーザー判断（公開 KG での再学習は実施しない） |

いずれも「結論が再現されなかった」のではなく「再現を実行していない」ことを明示し、分母 17 から除外していない（計画 §3）。

## 5. 再現結果の要約（論文別）

数値の出典はすべて `docs/audits/NN_*.md` と `results/NN_*/repro.tsv` に記載した。ここでは要点のみ示す。

| # | 手法 | 原著結論の維持 | 数値の一致 |
|---|---|---|---|
| 01 | CPA | 維持（原著は Norman で CPA を linear と「on par」と記述しており、その記述自体が再現された） | DEG R² median 0.915 vs 報告 0.914。全統計量で相対差 ≤2.3%。13 split すべて 2000 epoch 到達（211–217 分、上限 240 分での打ち切りなし） |
| 02 | GEARS | 維持 | Fig.2f 正規化 MSE 0.248/0.386/0.522（報告の図読み取り 0.23/0.33/0.41、+8/+17/+27%、いずれも 95%CI 内） |
| 03 | AttentionPert | 一部維持 | 45 値中 34 値が相対差 10% 以内、32 値が ±2SD 内。本文 seen0/2 の主値（0.159）は再現されず（0.189±0.023） |
| 04 | scGPT | 維持（scGPT > GEARS） | Pearson_delta 0.575±0.011（報告 0.583、−1.4%）、+de 0.738±0.011（0.742、−0.5%） |
| 05 | scFoundation | 維持（13/13 の比較で報告順位を保存） | MSE top-20 DE 0.1930（報告 0.1827）、GEARS 0.2322（0.2335）。相対差 ≤20% が 23/26、≤10% が 13/26 |
| 06 | GeneCompass | 判定不能（実行不能） | GeneCompass arm は未実行。GEARS comparator は Top20 DE MSE 0.180（報告 0.201）だが、原著の評価集合を特定できず |
| 07 | AIDO.Cell | 維持（AIDO.Cell > GEARS が 4 列すべてで成立） | Table 4 の 4 列すべて相対差 20% 以内（1 Unseen −0.1%、2/2 −1.4%、0/2 −12.2%、1/2 −9.2%）。比較手法 GEARS は単独列のみ一致（+1.8%）、組合せ 3 列は +29〜75%（原因未確認、§6） |
| 08 | Scouter | 維持（全 6 単位で Scouter < biolord < GEARS の順位を再現） | 数値は報告より悪い（NormMSE seen2/1/0 で +20.6/+13.0/+3.0%） |
| 09 | scLong | 判定不能（未実行） | 本体未実行。No-Change 参照モデルは Seen0/2・1/2・2/2 の報告値と一致、Seen0/1 のみ不一致（0.301 vs 0.912） |
| 10 | PertAdapt | 判定不能（未実行） | 本体未実行。No-Change は Overall 0.380/0.722 vs 報告 0.380/0.726（全サブグループ 5% 以内） |
| 11 | TxPert | 判定不能（実行不能） | General baseline / Exp. reproducibility のみ再現（Fig.11 の 8 値と差 ≤0.007、Fig.3B General 0.822 vs 0.836） |
| 12 | scLAMBDA | 維持 | PCC_HVG 0.666（報告 0.664）、W2_HVG 13.18（13.228）、seen 0/2・1/2・2/2 PCC 0.595/0.719/0.850（0.593/0.718/0.850）。GI RMSE のみ報告より 8–28% 大 |
| 13 | biolord | 一部維持 | GPU 実行で報告値を再現（split2, 3 は 6 桁一致）。原著の C1（biolord < GEARS）は seen1/seen2 で順位再現、seen0 は逆転。CPU 実行では seen0 逆転・seen2 優位とも有意、GPU 実行では 3 群とも明確な差なし |
| 14 | GenePert | Norman は維持、Wessels は再現できず | Norman Table 3: GPT-4 RMSE 3.51/r 0.853（報告 3.50/0.85）、GPT-3.5 4.16/0.806（4.22/0.80）。Wessels: RMSE 5.44 vs 3.53 |
| 15 | scGenePT | 維持（scGenePT > scGPT が 4 サブグループすべてで成立。ただし single と seen 0/2 では seed SD が差を上回る） | Table 3/16 は 12 セルすべて相対差 5% 以内、Table 5/17 は 11/12 が 5% 以内・12/12 が 10% 以内 |
| 16 | SC-MAMBA2 | **再現できなかった** | 3 seed 平均 vs 報告: Seen0 0.446/0.267 vs 0.591/0.843、Seen2 0.616/0.739 vs 0.800/0.906。報告値は 10 セル中 8 セルで 3 seed の範囲の外側（seed SD 0.05–0.13） |
| 17 | SAMS-VAE | 維持（主根拠の IWELBO 順位は 5 条件すべて一致） | ATE-Pearson・Relative IWELBO とも 20/20 セルが報告値 ±2SD 内。ATE-Pearson の上位 3 手法の順位は入れ替わる（差 0.001–0.006、原著自身が「1 SD 以内」と記述） |

## 6. 未確認事項（推測で補完していない項目）

1. **07 AIDO.Cell の GEARS 比較手法**: 組合せ 3 列が報告値より +29〜75% 高い。学習乱数のみを変えた再実行では 4 列とも変動 0.30% 以下で、乖離との差は約 2 桁（`results/07_AIDO.Cell/gears_training_rng_check.tsv`）。したがって学習乱数では説明できない。対照細胞割り当ての乱数、著者側の設定・コード版、列とサブグループの対応は未検証（`docs/audits/07_AIDO.Cell.md` §9.3）。
2. **15 scGenePT の公開 scGPT checkpoint**: 公開重みは seen 2/2 で 0.597（報告 0.844）であり 1 epoch 学習相当の値と一致する一方、当方の 20 epoch 再学習は 0.837±0.024 で報告値を再現した。「論文で使われた checkpoint とは別物である」とは断定していない（§8.1）。どちらの場合でも Claim Audit の判定は変わらない。
3. **02 GEARS Fig.2f のコード版**: 原著の数値を生成した実行環境は非公開 wandb 由来で特定できない。
4. **06 GeneCompass の評価集合**: 比較手法 GEARS は実行できたが、原著がどの条件集合で評価したかを特定できず、再現値と報告値を対応付けられない。
5. **16 SC-MAMBA2**: 報告値を再現できなかった原因は未確認。原著は multi-GPU DDP・30 epoch の設定を記載しているが、単一 GPU での 30 epoch 再実行は統括判断で実施していない（GPU 時間優先）。
6. **03 AttentionPert の補助ファイル**: 著者 SharePoint（縮約 GO graph、gene2vec.npy）はログインを要求するため取得せず、公式コードで再生成した（ユーザー決定「ログインが必要な取得元には認証情報を使わない」に従う）。再生成物が著者の配布物と一致するかは未確認。

## 7. 発生した問題と対応

| 問題 | 対応 |
|---|---|
| `flock` が FIFO でないため、短い計測ジョブより重い学習ジョブが先に GPU を取得しうる | `scripts/gpu_run_heavy.sh` を追加し、軽量ジョブが待機していないことを確認してから重いジョブを投入する方式に変更 |
| 05 scFoundation の計測が `rc=0` を誤報告 | `profile_both.sh` が最後のコマンドの終了コードを返していた。`set -e` を追加。真の失敗原因は `local_attention` 未導入で、`envs/05_scFoundation.yml` に `local-attention==1.4.4` を追加 |
| 10 PertAdapt の計測失敗 | `torchvision` 未導入。原著 `environment.yml` と同版の `torchvision==0.24.1+cu130` を追加 |
| 16 SC-MAMBA2 が C コンパイラ不在で失敗 | mamba-ssm が初回実行時に Triton カーネルをビルドするため、`rba-sc-mamba2` 環境にのみ conda-forge の `gcc=12` を追加（システム全体の変更はしていない） |
| 15 scGenePT の評価が OOM | `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` を付与して batch 64（原著設定）で完走 |
| 05 scFoundation 担当サブエージェントが自前の待機ループから抜けられなくなった | 待機ループの `pgrep` パターンが自分自身にマッチしていた。統括から停止を指示し、以後サブエージェントには自前の sleep/watch ループを禁止、GPU 完了は統括が通知する運用に変更 |
| 統括エージェント自身の監視漏れ | `01_CPA main` の完了検知が遅れた。以後、ジョブ完了ごとに待機プロセスを張り直す運用に変更 |

## 8. 次の作業の提案

- Phase 2/3 の成果物について ChatGPT / ユーザーのレビューを受ける。
- Phase 4（Metric Audit / Ablation Audit）および Phase 5（統合解析）は未着手。実施するかはユーザー判断。
- §6 の未確認事項のうち、追加の計算で解消しうるのは 1（07 の対照細胞割り当て乱数、約 2.2 GPU h）と 5（16 の 30 epoch 再実行、約 27 GPU h）である。実施するかはユーザー判断。
