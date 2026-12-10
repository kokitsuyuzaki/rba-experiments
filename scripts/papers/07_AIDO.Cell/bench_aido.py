"""GPU smoke test + timing of frozen AIDO.Cell(100M) forward on Norman control cells (19,264 genes)."""
import os, sys, time, numpy as np, torch, anndata as ad
sys.path.insert(0, '/data/rba/cache/07_AIDO.Cell/work/GEARS')
from modules.aido_cell import AIDOCellEncoder, aido_preprocess
sys.path.insert(0, '/data/rba/cache/07_AIDO.Cell/src/ModelGenerator/huggingface/gb.cell')
from gb_cell.utils import preprocess_counts
a = ad.read_h5ad('/data/rba/processed/07_AIDO.Cell/unzipped/scFoundation/GEARS/data/gse133344_k562gi_oe_pert227_84986_19264_withtotalcount.h5ad', backed='r')
idx = np.where(a.obs.condition.astype(str).values == 'ctrl')[0][:48]
X = a.X[idx].toarray() if hasattr(a.X[idx], 'toarray') else np.asarray(a.X[idx])
tc = a.obs.total_count.values[idx][:, None]
pre_in = torch.tensor(np.hstack([X, tc]), dtype=torch.float32, device='cuda')
enc = AIDOCellEncoder({}, hidden_size=640).cuda().eval()
# preprocessing check vs official preprocess_counts on expm1(X)
off = preprocess_counts(np.expm1(X[:4]).astype(np.float32), device='cuda')
ours = aido_preprocess(pre_in[:4])
print('max |ours - official preprocess| =', (ours.float() - off.float()).abs().max().item())
print('depth tokens (ours):', ours[:4, -2:].float().tolist())
for mb in [6, 12]:
    torch.cuda.synchronize(); torch.cuda.reset_peak_memory_stats()
    with torch.no_grad():
        e = enc.embed(pre_in[:mb]); torch.cuda.synchronize()
        t = time.time()
        for i in range(0, 48, mb): e = enc.embed(pre_in[i:i + mb])
        torch.cuda.synchronize()
    dt = (time.time() - t) / 48
    print(f'micro-batch {mb}: {dt:.4f} s/cell, peak VRAM {torch.cuda.max_memory_allocated()/1e9:.2f} GB, emb {tuple(e.shape)} {e.dtype}')
print('emb finite:', torch.isfinite(e.float()).all().item(), 'mean/std', e.float().mean().item(), e.float().std().item())
e2 = enc.embed(pre_in[:mb])
print('deterministic forward:', torch.equal(e2, enc.embed(pre_in[:mb])))
