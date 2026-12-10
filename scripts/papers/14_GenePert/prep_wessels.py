"""RBA 14 GenePert: reconstruct a Wessels Cas13d dataset in GenePert format (独自再構成; identity with the
authors' processed file is UNCONFIRMED — their file/script is not public).

Source: scPerturb v1.4 WesselsSatija2023.h5ad (Zenodo 13350497; CaRPool-seq, THP-1; Wessels et al. 2023 Nat Methods).
Preprocessing as stated in GenePert §2.2 for its self-processed datasets: per-cell total 1e4 -> log1p ->
top-5,000 highly variable genes (scanpy defaults, flavor='seurat', computed on all cells: unspecified in the paper).
Labels: 'A_B' -> 'A+B', 'control' -> 'ctrl' (GenePert splits multi-gene names on '+' and uses 'ctrl' for control).
Cell order and hence adata.obs['condition'].unique() order follow the scPerturb file (the authors' order is unknown,
so the KFold assignment cannot be matched).
"""
import sys
import scanpy as sc
import numpy as np

src, out = sys.argv[1], sys.argv[2]
a = sc.read_h5ad(src)
a.X = a.X.astype(np.float32)
a.obs['condition'] = [('ctrl' if p == 'control' else p.replace('_', '+')) for p in a.obs['perturbation'].astype(str)]
a.layers['counts'] = a.X.copy()
sc.pp.normalize_total(a, target_sum=1e4)
sc.pp.log1p(a)
sc.pp.highly_variable_genes(a, n_top_genes=5000)
b = a[:, a.var['highly_variable']].copy()
del b.obsm
b.obs = b.obs[['condition', 'perturbation', 'nperts', 'cell_line']]
b.write_h5ad(out)
print(b, b.obs['condition'].nunique())
