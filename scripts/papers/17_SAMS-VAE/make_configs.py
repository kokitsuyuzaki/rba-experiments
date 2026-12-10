"""Generate single-run train configs for Fig. 4 left (norman-ood) from the official sweep yamls
(paper/experiments/norman_ood/configs/sweep_*_hvg.yaml), fixing the grid to the Fig. 4 selection:
n_layers=1, mean_field_encoder=False (SAMS-VAE corr / CPA-VAE), encode_combos_as_unique=False (True for SVAE+).
Only the 'program/method/metric/project' sweep keys are dropped and use_wandb=False / name are added.
Usage: python make_configs.py <sweep_config_dir> <out_dir>"""
import sys, yaml
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
MODELS = {"sams_vae_correlated": "sweep_sams_vae_correlated_hvg.yaml", "cpa_vae": "sweep_cpa_vae_hvg.yaml",
          "conditional_vae": "sweep_conditional_vae_hvg.yaml", "svae+": "sweep_svae_plus_hvg.yaml"}
FIX = {"n_layers": 1, "mean_field_encoder": False}
names = []
for model, fn in MODELS.items():
    sw = yaml.safe_load(open(src / fn))
    base = {}
    for k, v in sw["parameters"].items():
        if "value" in v:
            base[k] = v["value"]
        elif "layers" in k:
            assert 1 in v["values"]; base[k] = FIX["n_layers"]
        elif k.endswith("mean_field_encoder"):
            base[k] = FIX["mean_field_encoder"]
        elif k.endswith("encode_combos_as_unique"):
            base[k] = (model == "svae+")
        elif k.endswith("frac_combinations_train") or k.endswith("split_seed"):
            pass
        else:
            raise KeyError(k)
    if model == "svae+":
        assert base["data_module_kwargs.encode_combos_as_unique"] is True
    for f in sw["parameters"]["data_module_kwargs.frac_combinations_train"]["values"]:
        for s in sw["parameters"]["data_module_kwargs.split_seed"]["values"]:
            name = f"{model.replace('+', 'plus')}_f{f}_s{s}"
            cfg = dict(name=name, use_wandb=False, **base)
            cfg["data_module_kwargs.frac_combinations_train"] = f
            cfg["data_module_kwargs.split_seed"] = s
            yaml.safe_dump(cfg, open(out / f"{name}.yaml", "w"), sort_keys=False)
            names.append(name)
(out / "all_runs.txt").write_text("\n".join(names) + "\n")
print(len(names), "configs")
