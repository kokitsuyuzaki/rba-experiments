"""Pre-check of the GEARS simulation split with cell-gears 0.0.2 DataSplitter (unmodified source from the PyPI sdist),
run in the CPU env rba-gears-split. No files are written into the GEARS data dir. Usage: python split_precheck.py <gears_0.0.2_dir> <h5ad>"""
import sys, importlib.util, json, types
import scanpy as sc
gdir, h5 = sys.argv[1], sys.argv[2]
sys.path.insert(0, gdir)
import gears, gears.data_utils as du
assert gears.__file__.startswith(gdir), gears.__file__
ad = sc.read_h5ad(h5, backed="r")
obs = ad.obs.copy()
fake = types.SimpleNamespace(obs=obs)
DS = du.DataSplitter(fake, split_type="simulation")
a, sub = DS.split_data(train_gene_set_size=0.75, combo_seen2_train_frac=0.75, seed=1)
s2c = {k: sorted(v.unique().tolist()) for k, v in a.obs.groupby("split")["condition"]}
print({k: len(v) for k, v in s2c.items()})
print({k: len(v) for k, v in sub["test_subgroup"].items()})
print({k: len(v) for k, v in sub["val_subgroup"].items()})
if len(sys.argv) > 3:  # save for later identity check against the split file written by the official run
    import pickle, os
    os.makedirs(sys.argv[3], exist_ok=True)
    pickle.dump(s2c, open(os.path.join(sys.argv[3], "set2conditions.pkl"), "wb"))
    pickle.dump(sub, open(os.path.join(sys.argv[3], "subgroup.pkl"), "wb"))
