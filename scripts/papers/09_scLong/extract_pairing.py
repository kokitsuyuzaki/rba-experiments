"""Extract, per condition, the mean of the control cells paired as model input in the fork's cell_graphs.pkl
(the same inputs scLong sees at test time). Output: /data/rba/processed/09_scLong/ctrl_pairing_means.npz"""
import pickle, numpy as np
cg = pickle.load(open("/data/rba/processed/09_scLong/data/norman/data_pyg/cell_graphs.pkl", "rb"))
G = 5045
conds, means = [], []
for c, lst in cg.items():
    if c == "ctrl": continue
    X = np.stack([d.x[:G, 0].numpy() for d in lst])
    conds.append(c); means.append(X.mean(0))
np.savez("/data/rba/processed/09_scLong/ctrl_pairing_means.npz", conds=np.array(conds), means=np.stack(means))
print(len(conds))
