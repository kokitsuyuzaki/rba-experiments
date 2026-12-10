"""06 GeneCompass: GEARS comparator arm (official cell-gears 0.0.3 = the GEARS version that geares/ is based on),
trained on the reconstructed GeneCompass GEARS dataset (3,040 genes) with the split and training settings of the
GeneCompass GEARS code:
  simulation split seed 1 (gears_work.py), batch 16 / test batch 64 (gears_work.py), epochs 10 (paper + code),
  hidden_size 64 (released config_0617id_only_.pkl), other GEARS 0.0.3 defaults (the same values are in that config:
  decoder_hidden_size 16, GO/co-expression k=20, coexpress_threshold 0.4, direction_lambda 0.1).
The GEARS settings used for the paper's GEARS bars are NOT documented (unconfirmed); this is our assumption.
Outputs in /data/rba/runs/06_GeneCompass/gears003_seed1/:
  test metrics (GEARS built-in), mean predictions from the test loader (cell-paired as in GEARS evaluate),
  and GEARS.predict() mean predictions for every perturbation label (as in geares plot_perturbation, which the authors
  used for Fig. 5g / S9h-j and, by hypothesis, Fig. 5c-f).
"""
import os, sys, json, pickle, time, resource
import numpy as np, torch
from gears import PertData, GEARS
from gears.inference import evaluate, compute_metrics

SRC = '/data/rba/processed/06_GeneCompass/data/norman_by_new_propress'
DATA = '/data/rba/processed/06_GeneCompass/gears003_data'
OUT = '/data/rba/runs/06_GeneCompass/gears003_seed1'
EPOCHS = int(os.environ.get('EPOCHS', 10))
os.makedirs(os.path.join(DATA, 'norman_by_new_propress'), exist_ok=True)
os.makedirs(OUT, exist_ok=True)
lnk = os.path.join(DATA, 'norman_by_new_propress', 'perturb_processed.h5ad')
if not os.path.exists(lnk):
    os.symlink(os.path.join(SRC, 'perturb_processed.h5ad'), lnk)

t0 = time.time()
pert_data = PertData(DATA)
pert_data.load(data_path=os.path.join(DATA, 'norman_by_new_propress'))
pert_data.prepare_split(split='simulation', seed=1)
pert_data.get_dataloader(batch_size=16, test_batch_size=64)
t_load = time.time() - t0

model = GEARS(pert_data, device='cuda')
model.model_initialize(hidden_size=64)
t1 = time.time()
model.train(epochs=EPOCHS)
t_train = time.time() - t1
torch.save(model.best_model.state_dict(), os.path.join(OUT, f'best_model_ep{EPOCHS}.pt'))

# test loader predictions (GEARS evaluate: cell-paired with random control cells)
test_res = evaluate(pert_data.dataloader['test_loader'], model.best_model, False, 'cuda')
test_metrics, test_pert_res = compute_metrics(test_res)
pm = {}
for p in np.unique(test_res['pert_cat']):
    pm[p] = test_res['pred'][test_res['pert_cat'] == p].mean(0)
pickle.dump(pm, open(os.path.join(OUT, 'pred_test_loader.pkl'), 'wb'))

# predict() for every label (single and combo) as in geares plot_perturbation
labels = sorted(set(pert_data.adata.obs.condition.astype(str)) - {'ctrl'})
np.random.seed(0)
allp = {}
for l in labels:
    q = [g for g in l.split('+') if g != 'ctrl']
    allp[l] = model.predict([q])['_'.join(q)]
pickle.dump(allp, open(os.path.join(OUT, 'pred_all_perts.pkl'), 'wb'))

info = {'epochs': EPOCHS, 'load_s': t_load, 'train_s': t_train, 'train_s_per_epoch': t_train / EPOCHS,
        'peak_vram_gb': torch.cuda.max_memory_allocated() / 1e9,
        'peak_rss_gb': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6,
        'test_metrics': {k: float(v) for k, v in test_metrics.items()},
        'subgroup': {g: len(v) for g, v in pert_data.subgroup['test_subgroup'].items()},
        'torch': torch.__version__}
json.dump(info, open(os.path.join(OUT, f'run_info_ep{EPOCHS}.json'), 'w'), indent=1)
print(json.dumps(info, indent=1))
