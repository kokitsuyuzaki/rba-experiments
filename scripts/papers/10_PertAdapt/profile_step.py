"""Measure per-step time and peak GPU memory of the official PertAdapt model (scFoundation backbone, frozen)
at a given per-GPU batch size, using the official PertData/dataloader/model/loss. Single process, no DDP.
Usage (cwd = code/scFoundation/PertAdapter): python profile_step.py <batch_size> <n_steps> [bf16:0/1]"""
import sys, os, time, json, resource
sys.path.insert(0, os.getcwd())
import torch, numpy as np
import torch.distributed as dist
from gears import PertData
from gears.gears_ddp import GEARSAdapt_ddp
from gears.utils import loss_adapt
bs = int(sys.argv[1]); n = int(sys.argv[2]); bf16 = len(sys.argv) > 3 and sys.argv[3] == '1'
DATA_DIR = '/data/rba/processed/10_PertAdapt/data'; NAME = 'gse133344_k562gi_oe_pert227_84986_19264_withtotalcount'
os.environ.setdefault('MASTER_ADDR', '127.0.0.1'); os.environ.setdefault('MASTER_PORT', '29531')
dist.init_process_group('nccl', rank=0, world_size=1)
pdata = PertData(DATA_DIR); pdata.load(data_path=os.path.join(DATA_DIR, NAME))
pdata.prepare_split(split='simulation', seed=1, train_gene_set_size=0.75)
pdata.get_dataloader(batch_size=bs, test_batch_size=bs)
g = GEARSAdapt_ddp(pdata, local_rank=0, is_master=True, world_size=1, device='cuda:0', train_bs=bs, test_bs=bs, loss='loss_adapt')
g.model_initialize(hidden_size=512, model_type='maeautobin', bin_set='autobin_resolution_append',
                   load_path='../model/models/models.ckpt', finetune_method='frozen', accumulation_steps=2, mode='v1', highres=0,
                   model_class='GEARS_Model_Pert_Adapter_New', de_loss_weight=0.5)
m = g.model
for pn, p in m.named_parameters():
    if 'singlecell_model' in pn: p.requires_grad = False
print('trainable params (M)', sum(p.numel() for p in m.parameters() if p.requires_grad) / 1e6, flush=True)
opt = torch.optim.Adam([p for p in m.parameters() if p.requires_grad], lr=0.01, weight_decay=5e-4)
m.train(); m.singlecell_model.eval()
torch.cuda.reset_peak_memory_stats(); times = []
it = iter(g.dataloader['train_loader'])
for i in range(n):
    batch = next(it).to('cuda:0'); torch.cuda.synchronize(); t = time.time()
    with torch.autocast('cuda', dtype=torch.bfloat16, enabled=bf16):
        pred = m(batch)
        loss = 5.0 * loss_adapt(pred.float(), batch.y, batch.pert, g.adata, g.geneid2idx, g.pert2pert_full_id, g.dict_filter, de_loss_weight=0.5) / 2
    loss.backward(); opt.step(); opt.zero_grad(); torch.cuda.synchronize(); times.append(time.time() - t)
    print(i, round(times[-1], 3), round(torch.cuda.max_memory_allocated() / 2**30, 2), float(loss), flush=True)
# eval step
m.eval(); te = []
with torch.no_grad():
    for i, b in enumerate(g.dataloader['val_loader']):
        if i >= 5: break
        b = b.to('cuda:0'); torch.cuda.synchronize(); t = time.time(); m(b); torch.cuda.synchronize(); te.append(time.time() - t)
out = {'batch_size': bs, 'bf16': bf16, 'train_step_s_median': float(np.median(times[2:])) if n > 3 else float(np.median(times)),
       'eval_step_s_median': float(np.median(te)), 'peak_vram_gb': torch.cuda.max_memory_allocated() / 2**30,
       'peak_reserved_gb': torch.cuda.max_memory_reserved() / 2**30, 'peak_rss_gb': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20,
       'n_train_cells': len(g.dataloader['train_loader'].dataset), 'n_val_cells': len(g.dataloader['val_loader'].dataset),
       'n_test_cells': len(g.dataloader['test_loader'].dataset)}
print('RESULT', json.dumps(out), flush=True)
