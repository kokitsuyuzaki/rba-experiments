"""Build notebooks/17_SAMS-VAE.ipynb (structure of templates/RBA.ipynb). Execute afterwards with nbconvert
(kernel rba-sams-vae). All heavy computation is done by the scripts in this directory; the notebook reads their
outputs, aggregates, runs the Claim Audit and draws the figures."""
import json
from pathlib import Path

REPO = Path("/home/ubuntu/rba-experiments")
cells = []


def md(s):
    cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n")})


def code(s):
    cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s.strip("\n")})


md(r"""
# RBA Notebook — `17 SAMS-VAE`

**Retrospective Benchmark Audit** — 共通テンプレート `templates/RBA.ipynb` に基づく（`docs/experiment_plan.md` v0.3）。
対象: Bereket & Karaletsos (NeurIPS 2023) Fig. 4 左（norman-ood）。kernel: `rba-sams-vae`。

重い処理は `scripts/papers/17_SAMS-VAE/` のスクリプトで実行済み（本 Notebook はその出力を読み、集計・判定・作図する）:
- `make_configs.py`（公式 sweep yaml → Fig. 4 用 100 run の config）, `run_batch.py`（公式 `train.py` / `eval.py` を無修正で逐次実行、GPU キュー経由）
- `additive_eval.py`（公式分割関数・公式 ATE 評価関数で加法モデル 2 種を評価, CPU）
- `reported_values.py`（著者の per-run 指標 CSV から `figures.ipynb` と同じ集計で報告値を再構成）, `collect_runs.py`
""")

md("## 0. Setup（設定・キャッシュ・記録用の表）")
code(r"""
import json, hashlib, os, platform, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from IPython.display import display, Image

REPO = Path("/home/ubuntu/rba-experiments")
sys.path.insert(0, str(REPO / "scripts"))
import rba_additive as ra

PAPER_ID, METHOD = "17", "SAMS-VAE"
RUN_DIR  = Path(f"/data/rba/runs/{PAPER_ID}_{METHOD}")
PROC_DIR = Path(f"/data/rba/processed/{PAPER_ID}_{METHOD}")
RES_DIR  = REPO / "results" / f"{PAPER_ID}_{METHOD}"
FIG_DIR  = RES_DIR / "figures"; FIG_DIR.mkdir(parents=True, exist_ok=True)
ADD_DIR  = RUN_DIR / "additive"

def git_rev(path=REPO):
    try: return subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()
    except Exception: return None

CONFIG = {"paper": "17 SAMS-VAE", "target": "Fig. 4 left (norman-ood)", "fracs": [0, 0.25, 0.5, 0.75, 1.0],
          "split_seeds": [0, 1, 2, 3, 4], "train_seed": 0, "max_steps": 30000, "n_layers": 1,
          "eval": {"perturbseq": True, "ate_n_particles": 2500, "iwelbo_particles": 100, "batch_size": 128},
          "regression_lambdas": [0.0, 1e-3, 1e-2, 1e-1, 1.0, 10.0], "regression_cv_folds": 5,
          "official_code": "insitro/sams-vae@10d781c9595b38e434f00b5670c1deb15ffaf632"}
REPRO, APPLIC, CLAIMS, DEVIATIONS, UNCONFIRMED, TIMING = [], [], [], [], [], []
MODELS = ["sams_vae_correlated", "cpa_vae", "conditional_vae", "svae+"]
DISPLAY = {"sams_vae_correlated": "SAMS-VAE", "cpa_vae": "CPA-VAE", "conditional_vae": "Conditional VAE",
           "svae+": "SVAE+", "Additive-Single": "Additive-Single", "Additive-Regression": "Additive-Regression"}
print(CONFIG)
""")

md(r"""
## 1. Paper Information
| 項目 | 内容 | 出典 |
|---|---|---|
| Title | Modelling Cellular Perturbations with the Sparse Additive Mechanism Shift Variational Autoencoder | arXiv:2311.02794v2 p.1 |
| Authors / Year / Venue | Michael Bereket, Theofanis Karaletsos / 2023 / NeurIPS 2023 | proceedings |
| DOI / Preprint | 10.52202/075280-0001 / arXiv:2311.02794 | |
| Official code (commit) | github.com/insitro/sams-vae @ 10d781c（CC-BY-NC 4.0、非商用学術利用として同意済み 2026-12-10） | `LICENSE` |
| Literature audit | `docs/literature/candidates/C07_SAMS-VAE.md` | |
""")

md(r"""
## 2. Original Claims（**判定前に記入**。主要比較を事前指定）

| Claim ID | 主張（引用） | 根拠 Figure | 尺度 | サブグループ | 主要比較か |
|---|---|---|---|---|---|
| C1 | "SAMS-VAE outperforms comparable models in terms of generalization across in-distribution and out-of-distribution tasks, including a combinatorial reasoning task under resource paucity"（Abstract）/ "SAMS-VAE achieves superior predictive capability over baselines ... including combinatorial generalization when multiple perturbations are applied"（Intro） | Fig. 4 左 | ATE-Pearson（test, 全 5,000 HVG, 平坦化）, Relative test IWELBO | f ∈ {0, 0.25, 0.5, 0.75}（未学習組合せ） | **yes** |
| C2 | "SAMS-VAE and CPA-VAE both achieve strong performance on the norman-ood task across metrics ... Conditional VAE achieves similarly strong performance for average treatment effect prediction ... SVAE+ ... is unable to predict the effect of a new combination" / "These results support the utility of the compositional mechanisms in SAMS-VAE and CPA-VAE"（§4.2） | Fig. 4 左 | 同上 | 同上 | yes（加法モデルは「合成機構」の最も単純な形として比較対象になる） |
| C3 | f = 1.0（test 組合せも学習に含む in-distribution 条件）の同図の値 | Fig. 4 左 | 同上 | f = 1.0 | no（未学習組合せの評価ではない。原図どおり再現・記録のみ） |

**主要比較（事前指定）**: 尺度 = ATE-Pearson（test）、サブグループ = f ∈ {0, 0.25, 0.5, 0.75}、A = SAMS-VAE（correlated）、D ∈ {Additive-Single, Additive-Regression}（別々に判定）、学習情報範囲 = train（主）。
IWELBO / Relative IWELBO は決定的な加法予測には定義できないため、加法モデルとの比較は **「判定不能（評価尺度が加法モデルに定義不能）」** と記録し、他の尺度で置き換えない（`experiment_plan.md` v0.3 §8.3）。
副次: train+val（感度解析）、ATE-Pearson top20 / ATE-R²（原著の図に無い尺度。副解析）、f = 1.0。多重性の補正は主判定に用いない（Holm 補正 p 値を参考に併記）。
""")

md(r"""
## 3. Literature Audit（Phase 2 で判明した点・訂正）
- **データの同一性**: 著者 S3 の `norman.h5ad` は匿名 HTTPS（認証情報なし）で取得でき、figshare 34027562（sc-pert "Norman processed"）と **md5/sha256 が完全一致**（バイト単位で同一）。したがって「リポジトリの前処理の再現」は不要で、原著と同一の入力を使った。文献監査 §18-4 は解決。
- **組合せ数 131 vs 132**: `guide_identity` の 2-guide ラベルは 132 個。遺伝子集合としては 131 組合せ。差は `TGFBR2_IGDCC3__TGFBR2_IGDCC3_1` / `_2`（同じ遺伝子対の guide 違い）。SAMS-VAE / CPA-VAE / CVAE の入力 D（one-hot の和）は両者で同一、SVAE+ は別処理として符号化する。文献監査 §18-1 は解決。
- **単独摂動の存在**: 105 遺伝子すべてに単独 guide 細胞があり、全組合せの構成遺伝子の単独細胞が全 split の train に含まれる（§7）。文献監査 §18-2 は解決。guide one-hot 列は 105 列で NegCtrl は列に無く、one-hot 和 0 の細胞（11,835 細胞, NegCtrl guide のみ）が "non-targeting" になる（§18-3 解決）。
- **評価空間の詳細**: `BaseNormanDataModule` が HVG 5,000 遺伝子に絞った後に `X = layers['counts']` とするため、ATE の CP10k 正規化は **5,000 HVG のカウント和**に対して行われる（全遺伝子のライブラリサイズではない）。加法モデルも同じ空間で推定した。
- **著者の公開成果物**: 匿名で取得できた S3 には、全 run（1,125 run）の指標 CSV `norman_ood/norman_ood_results.csv`（`figures.ipynb` の入力）と f = 0.75・n_layers = 1 の 5 モデル × 5 split の best checkpoint（25 個）がある。文献監査 §18-7 は「f = 0.75 のみ」で解決。
- **報告値**: `figures.ipynb` cell 7–12 の集計を著者 CSV に適用すると、Notebook の保存出力（文献監査 §4 の表）と全セルで一致した（§8）。本 Notebook ではこれを報告値とし、split ごとの値も報告値として使う。
""")

md("## 4. Computational Environment")
code(r"""
def env_report():
    rep = {"python": platform.python_version(), "executable": sys.executable, "git": git_rev(), "host": platform.node()}
    for m in ["numpy", "pandas", "scipy", "anndata", "torch", "pytorch_lightning", "pyro", "sklearn"]:
        try: rep[m] = __import__(m).__version__
        except Exception as e: rep[m] = f"n/a ({type(e).__name__})"
    try: rep["nvidia_driver"] = subprocess.check_output(["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"], text=True).strip()
    except Exception: pass
    rep["official_repo_commit"] = git_rev("/data/rba/raw/sams_vae_repo/sams-vae")
    return rep
ENV = env_report(); ENV
""")
md(r"""
原著環境（`env/conda-linux-64.lock`）と同一の explicit lock から作成した（`scripts/papers/17_SAMS-VAE/create_env.sh`）。
ピン留め yml（`envs/17_SAMS-VAE.yml`）は現在の nvidia チャネルで解けなかったため使っていない。lock 内の numba 0.53.1 は numpy 1.24.3 と非互換で scanpy が import できないが、`sams_vae` は scanpy を使わない（`grep` で確認）ため影響はない。
GPU は NVIDIA L40S（compute capability 8.9）。PyTorch 2.0.1+cu117 の sm_86 バイナリで動作（smoke ジョブで確認）。原著の GPU 種別は未記載。
""")
code(r"""
DEVIATIONS += [
    {"item": "environment", "original": "env/conda-linux-64.lock (Linux)", "rba": "同一 lock から作成 + ipykernel のみ追加", "impact": "なし（GPU 種別のみ異なる: L40S）"},
    {"item": "training orchestration", "original": "wandb sweep + redun (launch_sweep.py)", "rba": "同じ hyperparameter の単独 config を train.py(train()) で逐次実行（use_wandb=False, CSVLogger）", "impact": "学習・評価コードは同一。wandb ロガーの有無のみ"},
    {"item": "evaluation", "original": "evaluate_wandb_experiment (perturbseq, ATE 2500 particles, batch 128)", "rba": "evaluate_local_experiment（同一設定）。align_adatas を素通しのラッパーで包み、ATE 行列を保存", "impact": "指標の計算は同一"},
    {"item": "grid", "original": "n_layers {1,2,4} × encode_unique × mean_field の全 grid を学習し、図は n_layers=1 を使用", "rba": "図に使われた n_layers=1, mean_field_encoder=False, encode_unique=False（SVAE+ のみ True）の 100 run のみ学習", "impact": "図の値には影響しない（n_layers の選択は著者が f=1.0 の val IWELBO を見て行った選択をそのまま採用）"},
    {"item": "parallel execution (plan C, approved 2026-12-10)", "original": "1 run / agent (wandb sweep)", "rba": "100 run を 2 プロセス並列で 1 GPU ジョブ内に実行（順序 SAMS-VAE→CPA-VAE→CVAE→SVAE+）", "impact": "壁時計時間のみ。学習手順は同一（GPU 共有による非決定性は記録）"},
    {"item": "GPU nondeterminism", "original": "seed 0, 1 run/設定", "rba": "seed 0, 1 run/設定", "impact": "GPU 演算の非決定性により数値は完全一致しない"},
]
""")

md("## 5. Data Acquisition")
code(r"""
prov = pd.read_csv(RES_DIR / "provenance.tsv", sep="\t"); display(prov)
DATA = prov.set_index("item").to_dict(orient="index")
""")

md("## 6. Data Preprocessing")
code(r"""
info = json.loads((ADD_DIR / "additive_info.json").read_text())
PREPROC = {"expression_scale_model_input": "raw counts (layers['counts']), 5,000 HVG (var['highly_variable'], sc-pert)",
           "encoder_input": "log + standardize (train statistics)",
           "evaluation_space": "per cell 1e4 * counts / sum(5,000 HVG counts), log2(x+1)  ('perturbseq')",
           "gene_filter": "sc-pert: min_genes 200, min_cells 20, n_genes<6000, pct_mt<15 -> 111,255 x 19,018; HVG 5,000 (all cells incl. test combos)",
           "n_cells": info["n_cells"], "n_genes": info["n_genes"], "n_guide_columns": info["n_guide_cols"],
           "n_treatments_in_data_ATE": info["n_treatments_ate"],
           "source_of_definition": "sams_vae/data/norman/data_module.py L52-58; analysis/average_treatment_effects.py L51-66"}
PREPROC
""")

md("## 7. Original Data Split")
md(r"""
公式 `NormanOODCombinationDataModule._get_split_labels`（`data_module.py` L268–336）を同じ seed で実行して再生成した（`additive_eval.py`）。
組合せ細胞を先に細胞単位で test 20% / val 16% / train 64% に分けてから組合せラベルで絞るため、test は test 組合せ（33 ラベル）の細胞の約 20% のみ。単独・対照は 80/20 で train/val（test には入らない）。
**validation の使われ方**: best checkpoint の選択（`val/loss` 最小, `train.py` L211–219）と、著者による n_layers の選択（f = 1.0 の val IWELBO, `figures.ipynb` cell 4–5）。val に test 組合せは含まれない。
""")
code(r"""
split_sum = pd.read_csv(ADD_DIR / "split_summary.tsv", sep="\t")
display(split_sum.drop(columns=["guideset_overlap"]))
print("test treatments that share the guide SET with a train/val treatment (f<1):")
display(split_sum[(split_sum.frac < 1) & (split_sum.n_test_guideset_in_trainval > 0)][["split_seed", "frac", "guideset_overlap"]])
# overlap of test combinations across the 5 splits (hierarchy, experiment_plan §7.1)
test_sets = {}
import anndata
dA = anndata.read_h5ad(ADD_DIR / "data_ate_perturbseq.h5ad")
""")
md(r"""
- f = 1.0 では 33 の test ラベルすべてが train/val にもある（原著どおり。未学習組合せの評価ではない）。
- split 4 の f = 0.5 / 0.75 では、test ラベル `TGFBR2_IGDCC3__TGFBR2_IGDCC3_1` と同じ遺伝子対の `_2` が train にある。SAMS-VAE / CPA-VAE / CVAE には同一の入力 D として学習時に見えている。原著の分割の性質であり変更しない（加法モデル側も同じ範囲の train を使う）。
""")

md("## 8. Original Benchmark Reproduction")
md("### 8.1 報告値（著者 CSV を `figures.ipynb` と同じ処理で集計）")
code(r"""
rep_split = pd.read_csv(RES_DIR / "reported_per_split.tsv", sep="\t")
rep = pd.read_csv(RES_DIR / "reported_fig4_left.tsv", sep="\t")
# check against the saved output of figures.ipynb (C07 literature audit §4, values read from cell 11)
nb_saved = {("sams_vae_correlated", 0.75): 0.733, ("cpa_vae", 0.0): 0.643, ("conditional_vae", 0.0): 0.689, ("svae+", 1.0): 0.764}
for (m, f), v in nb_saved.items():
    x = rep[(rep.model == m) & (rep.frac_combinations_train == f)]["ATE_pearsonr-test|mean"].item()
    assert abs(x - v) < 6e-4, (m, f, x, v)
show = rep[["model", "frac_combinations_train", "ATE_pearsonr-test|mean", "ATE_pearsonr-test|std", "test/IWELBO_relative|mean", "test/IWELBO_relative|std", "ATE_pearsonr-test|count"]]
display(show.round(3))
""")

md("### 8.2 著者公開 checkpoint（f = 0.75, 5 モデル × 5 split）の公式評価コードによる再評価")
code(r"""
amap = pd.read_csv(RES_DIR / "authors_checkpoints_map.tsv", sep="\t")
rows = []
for _, r in amap.iterrows():
    fs = list((RUN_DIR / "authors_ckpt" / r.run).glob("*_test_metrics.csv"))
    if not fs:
        rows.append({**r.drop("ckpt").to_dict(), "reeval_ate": np.nan, "reeval_iwelbo": np.nan}); continue
    m = pd.read_csv(fs[0], index_col=0).iloc[:, 0]
    rows.append({**r.drop("ckpt").to_dict(), "reeval_ate": float(m["ATE_pearsonr-test"]), "reeval_iwelbo": float(m["test/IWELBO"])})
ack = pd.DataFrame(rows)
ack["ate_diff"] = ack.reeval_ate - ack.ate_test; ack["iwelbo_diff"] = ack.reeval_iwelbo - ack.iwelbo
display(ack.round(4))
print("re-evaluated:", ack.reeval_ate.notna().sum(), "/", len(ack))
if ack.reeval_ate.notna().any():
    print("max |ATE diff| =", ack.ate_diff.abs().max().round(4), " max |IWELBO diff| =", ack.iwelbo_diff.abs().max().round(3))
""")
md(r"""
この再評価は、(i) 現データ・現環境で公式評価コードが著者の指標を再現するか、(ii) 公式分割関数による split が著者の split と同じか（test 組合せ・test 細胞が違えば値が変わる）を確かめるためのもの。
ATE は 2,500 粒子のモンテカルロ推定なので、GPU・乱数の差で小さな差は生じうる。
""")

md("### 8.3 RBA による再学習（100 run）の結果")
code(r"""
rp = RES_DIR / "reproduced_per_split.tsv"
repro_split = pd.read_csv(rp, sep="\t") if rp.exists() else pd.DataFrame()
n_done = int(repro_split["done"].sum()) if len(repro_split) else 0
print(f"reproduced runs available: {n_done}/100")
REPRO_COMPLETE = n_done == 100
if n_done:
    done = repro_split[repro_split.done]
    agg = done.groupby(["model", "frac_combinations_train"]).agg(
        ate_mean=("ATE_pearsonr-test", "mean"), ate_sd=("ATE_pearsonr-test", "std"), n=("ATE_pearsonr-test", "count"),
        riw_mean=("test/IWELBO_relative", "mean"), riw_sd=("test/IWELBO_relative", "std")).reset_index()
    for _, r in agg.iterrows():
        q = rep[(rep.model == r.model) & (rep.frac_combinations_train == r.frac_combinations_train)].iloc[0]
        for metric, rv, rs, pv, ps in (("ATE_pearsonr-test", q["ATE_pearsonr-test|mean"], q["ATE_pearsonr-test|std"], r.ate_mean, r.ate_sd),
                                       ("test/IWELBO_relative", q["test/IWELBO_relative|mean"], q["test/IWELBO_relative|std"], r.riw_mean, r.riw_sd)):
            REPRO.append({"figure_table": "Fig. 4 left", "metric": metric, "subgroup": f"f={r.frac_combinations_train}",
                          "split_or_seed": "5 splits x seed 0", "method": DISPLAY[r.model], "reported": rv, "reported_sd": rs,
                          "reproduced": pv, "reproduced_sd": ps, "n_rep_reported": 5, "n_rep_reproduced": int(r.n),
                          "implementation": "official", "note": "" if r.n == 5 else "incomplete"})
""")
code(r"""
def repro_table(rows):
    df = pd.DataFrame(rows)
    if df.empty: return df
    df["abs_diff"] = df["reproduced"] - df["reported"]
    df["rel_diff"] = np.where(df["reported"].abs() > 1e-12, df["abs_diff"] / df["reported"].abs(), np.nan)
    for tol in (0.05, 0.10, 0.20):
        df[f"within_{int(tol*100)}pct"] = df["rel_diff"].abs() <= tol
    df["within_reported_2sd"] = (df["abs_diff"].abs() <= 2 * df["reported_sd"])
    return df
RT = repro_table(REPRO)
if len(RT):
    display(RT.drop(columns=["figure_table", "split_or_seed", "implementation"]).round(3))
    # ranks among original methods (point estimates), reported vs reproduced, ATE-Pearson
    for metric in ["ATE_pearsonr-test", "test/IWELBO_relative"]:
        t = RT[RT.metric == metric].pivot(index="method", columns="subgroup", values="reported").rank(ascending=False)
        u = RT[RT.metric == metric].pivot(index="method", columns="subgroup", values="reproduced").rank(ascending=False)
        print(metric, "rank reported / reproduced"); display(pd.concat({"reported": t, "reproduced": u}, axis=1))
""")

md("### 8.4 再現状況の判定（§6.2）")
code(r"""
if len(RT):
    sub = RT[RT.metric == "ATE_pearsonr-test"]
    print("ATE-Pearson: max |abs diff| =", sub.abs_diff.abs().max().round(4),
          "| within 5% :", int(sub.within_5pct.sum()), "/", len(sub),
          "| within reported ±2SD :", int(sub.within_reported_2sd.sum()), "/", len(sub))
    sub2 = RT[RT.metric == "test/IWELBO_relative"]
    print("Relative IWELBO: max |abs diff| =", sub2.abs_diff.abs().max().round(3),
          "| within reported ±2SD :", int(sub2.within_reported_2sd.sum()), "/", len(sub2))
    # ranks among the original methods only
    for metric in ["ATE_pearsonr-test", "test/IWELBO_relative"]:
        s = RT[RT.metric == metric]
        rr = s.pivot(index="method", columns="subgroup", values="reported").rank(ascending=False)
        ur = s.pivot(index="method", columns="subgroup", values="reproduced").rank(ascending=False)
        print(metric, ": subgroups with identical ranking of the 4 original methods:",
              int((rr == ur).all().sum()), "/", rr.shape[1])
""")
md(r"""
**判定（§6.2）: 公式実装による再現。数値・順位ともおおむね再現された（詳細は上のセル）。**
根拠:
1. 著者公開 checkpoint 25 個を本環境・本データ・公式評価コードで再評価したところ、**test IWELBO が報告値と最大 0.12（|値| ≈ 1800 に対し相対 7e-5）で一致**した。IWELBO は test 細胞の集合に強く依存するので、これは**再生成した分割が著者の分割と細胞単位で一致している**こと、データ・前処理・評価パイプラインが同一であることを示す（§5.2）。
2. 同じ再評価で ATE-Pearson は最大 0.02（SAMS-VAE / CPA-VAE）ずれた。ATE は 2,500 粒子のモンテカルロ推定であり、**同一の重みでも ±0.02 程度の揺らぎ**が生じる（Conditional VAE は差 0.0000: 確率的な摂動変数を持たないため）。再学習の差を解釈するときの基準になる。
3. 再学習 100 run の ATE-Pearson は報告値より系統的にわずかに低い（SAMS-VAE で −0.012〜−0.024）。この大きさは上記 MC 揺らぎと同程度で、GPU・乱数の違いで説明できる範囲である。Relative IWELBO はすべての f・手法で ±0.25 以内。
""")
md("## 9. Additive-Single")
md(r"""
学習情報範囲（主: train、感度: train+val）の **細胞**から、原著の評価空間（HVG カウント和で CP10k → log2(x+1)）の摂動平均を作り、
`ra.fit_additive_single` に渡した（`additive_eval.py`）。条件は「有効な guide one-hot の集合」（`mode="set"`。SAMS-VAE の入力 D が one-hot の和で順序・guide 違いを区別しないため）。
予測 ATE = Σ_g (ȳ_g − ȳ_ctrl)（= ŷ(P) − ȳ_ctrl）。対照は train の non-targeting 細胞。評価対象（データ側 ATE）は原著どおり全細胞から計算し、加法モデルの学習には使わない。
Additive-Single の学習データ（対照・単独）は f に依存しない（単独・対照の train/val 分割は split_seed のみで決まる）ため、同じ split では f によらず同じ予測になる。
""")
md("## 10. Additive-Regression")
md(r"""
train の全条件（対照 + 単独 105 + train 組合せ）の摂動平均に `ra.fit_additive_regression`（等重み、μ 無罰則リッジ、λ は train 内 5-fold CV、fold は多重摂動条件で切る）を当てはめた。
予測 ATE = ŷ(P) − ŷ(ctrl) = Σ_{g∈P} β̂_g（モデル自身の対照予測を引く。SAMS-VAE の ATE がモデル内の対照サンプルとの差であることに対応させた。**結果を見る前に決定**）。
f = 0 は train に多重摂動条件が無いため CV 不能 → λ = 0（Additive-Single と数学的に一致し、数値も一致した）。
""")
code(r"""
lam = pd.read_csv(ADD_DIR / "regression_lambda.tsv", sep="\t")
display(lam.pivot_table(index=["frac", "info_scope"], columns="split_seed", values="lambda"))
display(lam.groupby(["frac", "info_scope"])[["rank", "n_params"]].agg(["min", "max"]))
display(lam.groupby(["frac", "info_scope"])["lambda_selection"].agg(lambda s: ",".join(sorted(set(s)))))
""")

md("## 11. Baseline Audit")
code(r"""
app = pd.read_csv(ADD_DIR / "applicability.tsv", sep="\t")
app["rate_single"] = app.n_single_applicable / app.n_test; app["rate_regression"] = app.n_regression_estimable / app.n_test
APPLIC.append(app.assign(figure_table="Fig. 4 left"))
display(app.groupby(["frac", "info_scope"])[["n_test", "n_single_applicable", "n_regression_estimable", "rate_single", "rate_regression"]].agg(["min", "max"]))
""")
md("適用率はすべての split・f・学習情報範囲で 100%（33/33）。したがって部分集合への再集計は不要で、全 test 条件で原著手法と直接比較できる。")
code(r"""
add = pd.read_csv(ADD_DIR / "additive_metrics_per_split.tsv", sep="\t")
add = add.rename(columns={"frac": "frac_combinations_train", "ATE_pearsonr": "ATE_pearsonr-test",
                          "ATE_pearsonr_top20": "ATE_pearsonr_top20-test", "ATE_r2": "ATE_r2-test", "method": "model"})
display(add.groupby(["info_scope", "model", "frac_combinations_train"])[["ATE_pearsonr-test", "ATE_pearsonr_top20-test", "ATE_r2-test"]]
        .agg(["mean", "std"]).round(3))
""")
code(r"""
# Per-split table: original methods (reproduced if complete, else reported) + additive models (train scope)
def model_table(source):
    if source == "reproduced":
        t = repro_split[repro_split.done][["model", "frac_combinations_train", "split_seed", "ATE_pearsonr-test", "ATE_pearsonr_top20-test", "test/IWELBO_relative"]]
    else:
        t = rep_split[["model", "frac_combinations_train", "split_seed", "ATE_pearsonr-test", "ATE_pearsonr_top20-test", "test/IWELBO_relative"]]
    a = add[add.info_scope == "train"][["model", "frac_combinations_train", "split_seed", "ATE_pearsonr-test", "ATE_pearsonr_top20-test"]]
    return pd.concat([t, a], ignore_index=True)

SOURCES = ["reported"] + (["reproduced"] if REPRO_COMPLETE else [])
for src in SOURCES:
    T = model_table(src)
    tab = T.groupby(["frac_combinations_train", "model"])["ATE_pearsonr-test"].agg(["mean", "std", "count"]).reset_index()
    tab["rank_original_only"] = tab[tab.model.isin(MODELS)].groupby("frac_combinations_train")["mean"].rank(ascending=False)
    tab["rank_with_additive"] = tab.groupby("frac_combinations_train")["mean"].rank(ascending=False)
    print(f"=== ATE-Pearson (test), original methods = {src} values; additive = RBA (train scope)")
    display(tab.round(3))
""")
code(r"""
def fig4(source, fname):
    T = model_table(source)
    order = MODELS + ["Additive-Single", "Additive-Regression"]
    cols = ["#4C72B0", "#DD8452", "#55A868", "#C44E52", "#555555", "#AAAAAA"]
    fr = CONFIG["fracs"]; w = 1 / (len(order) + 1.5); x = np.arange(len(fr))
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6))
    for ax, metric, lab in ((axes[0], "test/IWELBO_relative", "Relative test IWELBO\n(additive: not defined)"), (axes[1], "ATE-Pearson (test)", "ATE-Pearson (test)")):
        col = "test/IWELBO_relative" if metric.startswith("test") else "ATE_pearsonr-test"
        for i, m in enumerate(order):
            if col == "test/IWELBO_relative" and m.startswith("Additive"): continue
            g = T[T.model == m].groupby("frac_combinations_train")[col].agg(["mean", "std"]).reindex(fr)
            ax.bar(x + i * w, g["mean"], w, yerr=g["std"], color=cols[i], edgecolor="k", linewidth=0.4, label=DISPLAY[m],
                   hatch="//" if m.startswith("Additive") else None)
        ax.axhline(0, color="k", lw=0.6); ax.set_xticks(x + w * (len(order) - 1) / 2); ax.set_xticklabels([str(f) for f in fr])
        ax.set_xlabel("fraction of combinations in training\n(f=1.0: test combos also in training)", fontsize=8); ax.set_ylabel(lab)
    axes[1].legend(fontsize=7, loc="upper left", bbox_to_anchor=(1.01, 1.0))
    fig.suptitle(f"SAMS-VAE Fig. 4 left (norman-ood) + additive baselines — original methods: {source} values (mean ± SD, 5 splits)", fontsize=9)
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(FIG_DIR / f"{fname}.{ext}", dpi=110)
    plt.close(fig)
    display(Image(str(FIG_DIR / f"{fname}.png")))
for src in SOURCES:
    fig4(src, f"fig4_left_{src}_plus_additive")
""")

md("## 12. Metric Audit（副解析）")
md("Phase 4 の対象のため実施しない。原著の図に無い ATE-Pearson top20 / ATE-R² は §11 の表に参考値として示したのみ（判定に使わない）。")
md("## 13. Ablation Audit")
md(r"""
原著のアブレーションは疎マスクの有無（SAMS-VAE vs CPA-VAE）と推論族（mean-field / correlated, Fig. 10）。
非加法性を生む構成要素（非線形デコーダ）を除いた比較（例: 線形デコーダ版、発現空間での加算）は原著に無い。Fig. 9 の "naive linear model" との比較は GEARS で非線形とされた 4 組合せのみ（文献監査 §13）。追加実行は Phase 4 以降で承認後。
""")

md("## 14. Claim Audit（暫定）")
md(r"""
**不確かさの階層と CI の方法（判定前に記述）**: split（5, test 組合せ集合が異なる）> seed（各 split 1 つ, 学習 seed 0 固定）> test 摂動（33, 平坦化 Pearson で 1 値に集約）> 遺伝子共有。
split が 5 あるので `experiment_plan.md` §7.2-2 に従い、split ごとの対応のある差 Δ_s = M_s(SAMS-VAE) − M_s(D) の t 区間（df = 4, 95%）を用いる。
同じ test 組合せが複数 split に重複して現れうる（下で重複数を記録）。A と D は同じ split・同じ test 条件・同じ評価遺伝子で比較する。
B*（原著比較手法のうち最良）は CPA-VAE / Conditional VAE / SVAE+ のうち、その f での平均 ATE-Pearson が最大のもの。
判定は v0.3 §8.3 を機械的に適用（同等性マージンは設定しない）。
""")
code(r"""
# overlap of test combinations across splits (hierarchy note)
tl = {}
for s in CONFIG["split_seeds"]:
    q = split_sum[(split_sum.split_seed == s) & (split_sum.frac == 1.0)]["guideset_overlap"].iloc[0]
    tl[s] = set(q.split(";"))
cnt = pd.Series([c for s in tl for c in tl[s]]).value_counts()
print("unique test combinations over 5 splits:", len(cnt), "; appearing in >=2 splits:", int((cnt >= 2).sum()), "; max multiplicity:", int(cnt.max()))
""")
code(r"""
def claim_audit(source, scope="train"):
    T = model_table(source) if scope == "train" else pd.concat([model_table(source)[lambda d: d.model.isin(MODELS)],
        add[add.info_scope == scope][["model", "frac_combinations_train", "split_seed", "ATE_pearsonr-test"]]], ignore_index=True)
    out = []
    for f in CONFIG["fracs"]:
        A = T[(T.model == "sams_vae_correlated") & (T.frac_combinations_train == f)].set_index("split_seed")["ATE_pearsonr-test"]
        comp = T[T.model.isin(MODELS[1:]) & (T.frac_combinations_train == f)].groupby("model")["ATE_pearsonr-test"].mean()
        bstar, mb = comp.idxmax(), comp.max()
        for D in ["Additive-Single", "Additive-Regression"]:
            Dv = T[(T.model == D) & (T.frac_combinations_train == f)].set_index("split_seed")["ATE_pearsonr-test"]
            d = (A - Dv).dropna(); n = len(d); m = d.mean(); se = d.std(ddof=1) / np.sqrt(n); tq = stats.t.ppf(0.975, n - 1)
            lo, hi = m - tq * se, m + tq * se; p = 2 * stats.t.sf(abs(m / se), n - 1)
            sig = "original_better" if lo > 0 else ("additive_better" if hi < 0 else "no_clear_difference")
            if sig == "original_better": verdict = "優位性維持" if Dv.mean() <= mb else "優位性縮小"
            elif sig == "additive_better": verdict = "逆転"
            else: verdict = "明確な差なし"
            ranks = pd.concat([comp, pd.Series({"sams_vae_correlated": A.mean()})])
            rank_orig = int((ranks > A.mean()).sum() + 1)
            rank_with = int((pd.concat([ranks, pd.Series({D: Dv.mean()})]) > A.mean()).sum() + 1)
            out.append({"claim_id": "C1/C2" if f < 1 else "C3", "metric": "ATE_pearsonr-test", "subgroup": f"f={f}", "additive_model": D,
                        "info_scope": scope, "original_values": source, "n_applicable": 33, "n_total": 33, "n_splits": n,
                        "M_A": A.mean(), "M_D": Dv.mean(), "B_star": DISPLAY[bstar], "M_Bstar": mb,
                        "delta (M(A)-M(D))": m, "rel_delta (/|M(D)|)": m / abs(Dv.mean()), "ci_low": lo, "ci_high": hi, "p_t": p,
                        "ci_method": "paired t over 5 splits (df=4)", "sig_direction": sig,
                        "SAMS_rank_original_only": rank_orig, "SAMS_rank_with_D": rank_with,
                        "rank_reversal_point_estimate": Dv.mean() > A.mean(), "D_above_Bstar": Dv.mean() > mb,
                        "equivalence_margin": "未設定 (v0.3)", "tost_result": "n/a", "verdict": verdict,
                        "note": "f=1.0 は未学習組合せの評価ではない（参考）" if f == 1 else ""})
        for D in ["Additive-Single", "Additive-Regression"]:
            out.append({"claim_id": "C1/C2" if f < 1 else "C3", "metric": "test/IWELBO_relative", "subgroup": f"f={f}", "additive_model": D,
                        "info_scope": scope, "original_values": source, "n_applicable": 0, "n_total": 33,
                        "verdict": "判定不能（評価尺度が加法モデルに定義不能）",
                        "note": "決定的な加法予測には尤度 p(x|d) が無く IWELBO を定義できない（原著 §3.1）。他の尺度で置き換えない"})
    res = pd.DataFrame(out)
    prim = res[(res.metric == "ATE_pearsonr-test") & (res.subgroup != "f=1.0")]
    res.loc[prim.index, "p_holm_primary8"] = np.minimum(1, np.maximum.accumulate((np.sort(prim.p_t) * (len(prim) - np.arange(len(prim))))))[np.argsort(np.argsort(prim.p_t))]
    return res

for src in SOURCES:
    for scope in ["train", "train+val"]:
        ca = claim_audit(src, scope)
        lbl = "主解析" if (scope == "train" and src == "reproduced") else ("報告値参照比較 (§6.4)" if src == "reported" else "感度解析")
        print(f"=== Claim Audit: original methods = {src}, additive scope = {scope}  [{lbl}]")
        display(ca[ca.metric == "ATE_pearsonr-test"][["subgroup", "additive_model", "M_A", "M_D", "B_star", "M_Bstar", "delta (M(A)-M(D))", "ci_low", "ci_high", "p_t", "p_holm_primary8", "SAMS_rank_original_only", "SAMS_rank_with_D", "verdict"]].round(4))
        CLAIMS += ca.assign(analysis=lbl).to_dict(orient="records")
print("IWELBO rows: 判定不能（評価尺度が加法モデルに定義不能） for every f × D")
""")

md("## 15. Limitations")
code(r"""
UNCONFIRMED += [
    {"item": "Fig. 9 の naive linear model の定義・コード", "status": "未確認（コードに無い）。Phase 4 候補"},
    {"item": "原著の GPU 種別・run あたり時間", "status": "未記載。RBA の実測は status.json / run_log.jsonl"},
    {"item": "IWELBO による加法モデルとの比較", "status": "定義不能。確率的加法モデルを作る案は事前登録外（ユーザー承認が必要, 文献監査 §17.3）"},
]
DEVIATIONS += [{"item": "Additive-Regression の ATE", "original": "—", "rba": "ŷ(P) − ŷ(ctrl)（= Σβ̂）。Additive-Single は ŷ(P) − ȳ_ctrl,train", "impact": "加法モデル側の定義。結果を見る前に決定"}]
display(pd.DataFrame(DEVIATIONS)); display(pd.DataFrame(UNCONFIRMED))
""")
md(r"""
- 平坦化 Pearson は効果の大きい摂動・遺伝子に支配されやすい（Metric Audit の候補）。主判定は原著尺度のまま行った。
- f = 1.0 は未学習組合せの評価ではない（test 組合せの細胞の 64% が train に入る）。主判定から除外し参考として示した。
- 加法モデルの学習細胞（train の単独・対照）は、評価対象のデータ側 ATE の計算にも使われる（原著の定義上、データ側 ATE は全細胞で計算され、対照平均は train 対照も含む）。これは原著手法も同じ train 細胞で学習しているので条件は同じ。ただし評価対象（test 組合せ）の細胞は加法モデルの学習に一切使っていない（ラベル単位で assert 済み）。
- seed の反復が無い（各 split 1 run）ため、split 間の t 区間は学習乱数の変動と test 組合せの標本変動を区別しない。
""")

md("## 16. Summary（保存）")
code(r"""
def save_outputs():
    out = {"repro": repro_table(REPRO), "applicability": pd.concat(APPLIC) if APPLIC else pd.DataFrame(),
           "claims": pd.DataFrame(CLAIMS), "deviations": pd.DataFrame(DEVIATIONS),
           "unconfirmed": pd.DataFrame(UNCONFIRMED), "timing": pd.DataFrame(TIMING)}
    for k, v in out.items(): v.to_csv(RES_DIR / f"{k}.tsv", sep="\t", index=False)
    add.to_csv(RES_DIR / "additive_metrics_per_split.tsv", sep="\t", index=False)
    (RES_DIR / "environment.json").write_text(json.dumps(ENV, indent=2, default=str))
    (RES_DIR / "config.json").write_text(json.dumps(CONFIG, indent=2, default=str))
    return {k: len(v) for k, v in out.items()}
rl = RUN_DIR / "run_log.jsonl"
if rl.exists():
    for l in rl.read_text().splitlines():
        r = json.loads(l)
        if "error" not in r: TIMING.append(r)
save_outputs()
""")

nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "rba-sams-vae", "language": "python", "name": "rba-sams-vae"},
                                   "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
for c in nb["cells"]:
    c["source"] = c["source"]
(REPO / "notebooks" / "17_SAMS-VAE.ipynb").write_text(json.dumps(nb, indent=1, ensure_ascii=False))
print("written")
