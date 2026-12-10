"""Smoke/timing test: same data/split/model init as train.py, then N optimisation steps + K val batches (no full epoch).
Usage: smoke.py <model_type|none> <hidden> <batch> <accum> <lr> <n_steps> [singlecell_model_path]"""
import os, sys, time, resource, numpy as np, torch
os.chdir('/data/rba/cache/07_AIDO.Cell/work/GEARS'); sys.path.insert(0, '.')
from gears import PertData, GEARS
from gears.utils import loss_fct
mt, hid, bs, acc, lr, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]), int(sys.argv[6])
mt = None if mt == 'none' else mt
path = sys.argv[7] if len(sys.argv) > 7 else None
D = '/data/rba/processed/07_AIDO.Cell/data/'; N = 'gse133344_k562gi_oe_pert227_84986_19264_withtotalcount'
t0 = time.time()
pd_ = PertData(D); pd_.load(data_path=D + N)
pd_.prepare_split(split='simulation', seed=1, train_gene_set_size=0.75)
pd_.get_dataloader(batch_size=bs, test_batch_size=bs)
print('data ready', round(time.time() - t0), 's; train batches/epoch', len(pd_.dataloader['train_loader']),
      'val batches', len(pd_.dataloader['val_loader']), 'test batches', len(pd_.dataloader['test_loader']), flush=True)
g = GEARS(pd_, device='cuda')
g.model_initialize(hidden_size=hid, model_type=mt, bin_set='autobin_resolution_append' if mt == 'maeautobin' else None,
                   load_path=path, finetune_method='frozen' if mt else None, accumulation_steps=acc, mode='v1', highres=0)
m = g.model.cuda(); m.train()
if mt: m.singlecell_model.eval()
for name, p in m.named_parameters():
    if 'singlecell_model' in name: p.requires_grad = False
opt = torch.optim.Adam([p for p in m.parameters() if p.requires_grad], lr=lr, weight_decay=5e-4)
torch.cuda.reset_peak_memory_stats(); it = iter(pd_.dataloader['train_loader']); ts = []
for step in range(n):
    b = next(it).to('cuda'); torch.cuda.synchronize(); t = time.time()
    pred = m(b); loss = loss_fct(pred, b.y, b.pert, ctrl=g.ctrl_expression, dict_filter=g.dict_filter, direction_lambda=1e-1)
    loss.backward(); torch.nn.utils.clip_grad_value_(m.parameters(), 1.0)
    if (step + 1) % acc == 0: opt.step(); opt.zero_grad()
    torch.cuda.synchronize(); ts.append(time.time() - t)
    if step % 5 == 0: print('step', step, 'loss', round(loss.item(), 5), 'sec', round(ts[-1], 3), flush=True)
st = np.median(ts[2:]) if len(ts) > 3 else np.mean(ts)
m.eval(); te = []
with torch.no_grad():
    for k, b in enumerate(pd_.dataloader['val_loader']):
        if k >= 5: break
        b = b.to('cuda'); torch.cuda.synchronize(); t = time.time(); m(b); torch.cuda.synchronize(); te.append(time.time() - t)
et = np.median(te)
nb_tr, nb_va = len(pd_.dataloader['train_loader']), len(pd_.dataloader['val_loader'])
nb_te = len(pd_.dataloader['test_loader'])
print(f'RESULT model={mt} hidden={hid} batch={bs} accum={acc}: train step {st:.3f}s, eval batch {et:.3f}s, '
      f'peak VRAM {torch.cuda.max_memory_allocated()/1e9:.1f} GB, peak RSS {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6:.1f} GB')
ep_min = (nb_tr * st + nb_va * et) / 60; ep_min_full = ep_min + nb_tr * et / 60
print(f'ESTIMATE epoch (train + val eval) {ep_min:.1f} min; with per-epoch train-set eval {ep_min_full:.1f} min; test eval {nb_te*et/60:.1f} min')
ck = sum(p.numel() * p.element_size() for p in m.state_dict().values()) / 1e9
print(f'checkpoint size ~{ck:.2f} GB')
