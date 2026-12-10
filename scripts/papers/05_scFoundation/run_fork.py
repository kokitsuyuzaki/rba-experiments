"""Driver for the scFoundation GEARS fork (biomap-research/scFoundation @ 397631c, GEARS/).

Runs the fork's own code unmodified. It reproduces GEARS/train.py `main()` step by step and adds only:
  * --np_seed: seeds numpy before data processing (the original control-cell pairing in
    PertData.create_cell_graph_dataset uses an unseeded np.random.randint; seeding only makes OUR run
    re-creatable, it does not change the procedure).
  * capture of the test-set `evaluate()` result inside GEARS.train() (monkeypatched wrapper around
    gears.gears.evaluate that stores its return value) -> saved to disk (the fork does not save
    test predictions; the authors re-ran evaluate() in Plot.ipynb).
  * GI_predict for every test 2-gene combo after training (as in Plot.ipynb cells 38-44).
  * mode=prep (data processing + split only, CPU) and mode=profile (time N train / eval steps).

Must be run with cwd = GEARS/ of the fork (it does sys.path.append('../model/') and imports `gears`, `modules`).
"""
import argparse, os, sys, time, json, pickle
from os.path import join as pjoin

import numpy as np

p = argparse.ArgumentParser()
p.add_argument('--gears_dir', required=True)
p.add_argument('--mode', choices=['prep', 'train', 'profile', 'posttrain'], default='train')
p.add_argument('--np_seed', type=int, default=0)
p.add_argument('--profile_steps', type=int, default=20)
p.add_argument('--load_model_dir', default=None, help='posttrain: dir with config.pkl/model.pt')
# train.py arguments (same names / defaults as GEARS/train.py)
p.add_argument('--data_dir', type=str, default='./data')
p.add_argument('--data_name', type=str, default='norman')
p.add_argument('--split', type=str, default='simulation')
p.add_argument('--result_dir', type=str, default='./results')
p.add_argument('--seed', type=int, default=1)
p.add_argument('--epochs', type=int, default=20)
p.add_argument('--batch_size', type=int, default=32)
p.add_argument('--test_batch_size', type=int, default=128)
p.add_argument('--train_gene_set_size', type=float, default=0.75)
p.add_argument('--hidden_size', type=int, default=64)
p.add_argument('--device', type=str, default='cuda')
p.add_argument('--model_type', type=str, default=None)
p.add_argument('--bin_set', type=str, default=None)
p.add_argument('--singlecell_model_path', type=str, default=None)
p.add_argument('--finetune_method', type=str, default=None)
p.add_argument('--mode_gears', dest='gmode', type=str, default='v1')
p.add_argument('--accumulation_steps', type=int, default=1)
p.add_argument('--highres', type=int, default=0)
p.add_argument('--lr', type=float, default=1e-3)
args = p.parse_args()

os.chdir(args.gears_dir)
sys.path.insert(0, args.gears_dir)
np.random.seed(args.np_seed)

import torch
import pandas as pd
import scanpy as sc
torch.set_num_threads(int(os.environ.get('OMP_NUM_THREADS', '4')))
import gears.gears as gg
from gears import PertData, GEARS
from gears.inference import compute_metrics

t0 = time.time()
def log(*a):
    print(f'[run_fork {time.time()-t0:8.1f}s]', *a, flush=True)

# ---- data (identical to train.py main) ----
pert_data = PertData(args.data_dir)
try:
    if args.data_name in ['norman', 'adamson', 'dixit']:
        pert_data.load(data_name=args.data_name)
    else:
        print('load data')
        pert_data.load(data_path=pjoin(args.data_dir, args.data_name))
except Exception as e:
    log('load() failed -> new_data_process (first-run path of train.py):', repr(e)[:200])
    adata = sc.read_h5ad(pjoin(args.data_dir, args.data_name + '.h5ad'))
    adata.uns['log1p'] = {}
    adata.uns['log1p']['base'] = None
    pert_data.new_data_process(dataset_name=args.data_name, adata=adata)
pert_data.prepare_split(split=args.split, seed=args.seed, train_gene_set_size=args.train_gene_set_size)
log('n_cells adata', pert_data.adata.n_obs, 'n_genes', pert_data.adata.n_vars,
    'n_conditions', pert_data.adata.obs.condition.nunique())
if args.mode == 'prep':
    log('prep done'); sys.exit(0)

pert_data.get_dataloader(batch_size=args.batch_size, test_batch_size=args.test_batch_size)
for k, v in pert_data.dataloader.items():
    log(k, 'n_cells', len(v.dataset), 'n_batches', len(v))

gears_model = GEARS(pert_data, device=args.device)
init_kw = dict(hidden_size=args.hidden_size, model_type=args.model_type, bin_set=args.bin_set,
               load_path=args.singlecell_model_path, finetune_method=args.finetune_method,
               accumulation_steps=args.accumulation_steps, mode=args.gmode, highres=args.highres)

os.makedirs(args.result_dir, exist_ok=True)

def save_test(test_res, tag):
    out = pjoin(args.result_dir, f'test_res_{tag}')
    os.makedirs(out, exist_ok=True)
    np.save(pjoin(out, 'pert_cat.npy'), test_res['pert_cat'])
    for k in ['pred', 'truth', 'pred_de', 'truth_de']:
        np.save(pjoin(out, k + '.npy'), test_res[k].astype(np.float32))
    m, mp = compute_metrics(test_res)
    pickle.dump([m, mp], open(pjoin(out, 'metrics.pkl'), 'wb'))
    # per-perturbation mean prediction (all genes) - compact file for downstream audit
    cats = test_res['pert_cat']; uq = np.unique(cats)
    means = np.stack([test_res['pred'][cats == c].mean(0) for c in uq])
    np.save(pjoin(out, 'pred_mean_by_pert.npy'), means); np.save(pjoin(out, 'pred_mean_perts.npy'), uq)
    log('saved test results', out, {k: float(v) for k, v in m.items()})

def run_gi(model, tag):
    test_perts = pert_data.set2conditions['test']
    combos = [c.split('+') for c in test_perts if 'ctrl' not in c.split('+')]
    gi_file = pjoin(args.gears_dir, 'gears', 'genes_with_hi_mean.npy')
    res = {}
    for c in combos:
        r = model.GI_predict(c, GI_genes_file=gi_file)
        res['+'.join(c)] = {k: v for k, v in r.items() if k != 'ts'}
    out = pjoin(args.result_dir, f'gi_{tag}')
    os.makedirs(out, exist_ok=True)
    pickle.dump(res, open(pjoin(out, 'gi_params.pkl'), 'wb'))
    pickle.dump(model.saved_pred, open(pjoin(out, 'saved_pred.pkl'), 'wb'))
    log('GI done', len(res), 'combos ->', out)

if args.mode == 'profile':
    gears_model.model_initialize(**init_kw)
    model = gears_model.model.to(args.device)
    if args.finetune_method == 'frozen':
        for n, q in model.named_parameters():
            if 'singlecell_model' in n:
                q.requires_grad = False
    opt = torch.optim.Adam(model.parameters(), lr=args.lr, weight_decay=5e-4)
    from gears.utils import loss_fct
    import torch.nn as nn
    model.train()
    if args.finetune_method == 'frozen':
        model.singlecell_model.eval()
    torch.cuda.reset_peak_memory_stats()
    times = []
    it = iter(pert_data.dataloader['train_loader'])
    for step in range(args.profile_steps):
        batch = next(it); torch.cuda.synchronize(); ts = time.time()
        batch.to(args.device)
        pred = model(batch)
        loss = loss_fct(pred, batch.y, batch.pert, ctrl=gears_model.ctrl_expression,
                        dict_filter=gears_model.dict_filter, direction_lambda=gears_model.config['direction_lambda'])
        loss.backward(); nn.utils.clip_grad_value_(model.parameters(), clip_value=1.0)
        if (step + 1) % args.accumulation_steps == 0:
            opt.step(); opt.zero_grad()
        torch.cuda.synchronize(); times.append(time.time() - ts)
    train_step = float(np.median(times[2:]))
    model.eval(); etimes = []
    it = iter(pert_data.dataloader['val_loader'])
    with torch.no_grad():
        for step in range(args.profile_steps):
            batch = next(it); torch.cuda.synchronize(); ts = time.time()
            batch.to(args.device); _ = model(batch).cpu()
            torch.cuda.synchronize(); etimes.append(time.time() - ts)
    eval_step = float(np.median(etimes[2:]))
    dl = pert_data.dataloader
    n_tr, n_va, n_te = len(dl['train_loader']), len(dl['val_loader']), len(dl['test_loader'])
    # per epoch: train pass (fwd+bwd) + evaluate(train) + evaluate(val)   (gears.py train())
    epoch_s = n_tr * train_step + (n_tr + n_va) * eval_step
    est = dict(train_step_s=train_step, eval_step_s=eval_step, n_train_batches=n_tr, n_val_batches=n_va,
               n_test_batches=n_te, epoch_min=epoch_s / 60, test_eval_min=n_te * eval_step / 60,
               total_h=(args.epochs * epoch_s + n_te * eval_step) / 3600, epochs=args.epochs,
               peak_vram_gb=torch.cuda.max_memory_allocated() / 1e9,
               peak_vram_reserved_gb=torch.cuda.max_memory_reserved() / 1e9)
    import resource
    est['peak_rss_gb'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6
    log('PROFILE', json.dumps(est))
    json.dump(est, open(pjoin(args.result_dir, 'profile.json'), 'w'), indent=1)
    sys.exit(0)

if args.mode == 'posttrain':
    gears_model.load_pretrained(args.load_model_dir)
    from gears.inference import evaluate
    test_res = evaluate(pert_data.dataloader['test_loader'], gears_model.best_model,
                        gears_model.config['uncertainty'], gears_model.device)
    save_test(test_res, 'best')
    run_gi(gears_model, 'best')
    sys.exit(0)

# ---- train (identical to train.py) + capture of the test evaluate() inside GEARS.train ----
captured = {}
_orig_eval = gg.evaluate
def _eval_wrapper(loader, *a, **k):
    r = _orig_eval(loader, *a, **k)
    if loader is pert_data.dataloader['test_loader']:
        captured['test'] = r
    return r
gg.evaluate = _eval_wrapper

gears_model.model_initialize(**init_kw)
gears_model.train(epochs=args.epochs, result_dir=args.result_dir, lr=args.lr)
gears_model.save_model(args.result_dir)
param_pd = pd.DataFrame({k: v for k, v in vars(args).items()}, index=['params']).T
param_pd.to_csv(f'{args.result_dir}/params.csv')
log('training finished')
gg.evaluate = _orig_eval
try:
    save_test(captured['test'], 'best')
except Exception as e:
    log('save_test failed', repr(e))
try:
    run_gi(gears_model, 'best')
except Exception as e:
    log('GI failed', repr(e))
log('all done')
