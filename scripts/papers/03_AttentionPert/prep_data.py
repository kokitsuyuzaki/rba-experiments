"""03 AttentionPert: CPU-side data preparation with OFFICIAL code paths (run with cwd = work dir containing ./data).
1. gene2vec_example.py (official, unmodified, via runpy) -> data/norman/gene2vec.npy and (through PertData.load)
   data/norman/data_pyg/cell_graphs.pkl (random control pairing). np.random.seed(0) is set first (RBA addition;
   the official script is unseeded, so the authors' Gene2Vec imputation draw / control pairing are not recoverable).
2. attnpert.utils.get_go_auto (official) -> data/norman/go.csv (the 'reduced GO graph': Jaccard>0.1 among the dataset's
   genes from data/gene2go_all.pkl); this is what model_initialize would build on first run (README).
Usage: python prep_data.py <AttentionPert repo>
"""
import os, runpy, sys, time
import numpy as np
repo = sys.argv[1]
sys.path.insert(0, repo)
np.random.seed(0)
t = time.time()
sys.argv = [os.path.join(repo, "gene2vec_example.py"), "--dataset_name", "norman"]
g = runpy.run_path(os.path.join(repo, "gene2vec_example.py"), run_name="__main__")
print(f"[RBA] gene2vec + cell_graphs done in {(time.time()-t)/60:.1f} min", flush=True)
from attnpert.utils import get_go_auto
gene_list = list(g["pert_data"].gene_names)
t = time.time()
df = get_go_auto(gene_list, "./data", "norman")
print(f"[RBA] go.csv edges={len(df)} genes_in_list={len(gene_list)} in {(time.time()-t)/60:.1f} min", flush=True)
