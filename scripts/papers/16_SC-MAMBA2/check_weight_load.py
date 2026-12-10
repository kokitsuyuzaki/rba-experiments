import sys, json, torch
sys.path.insert(0, "/data/rba/runs/16_SC-MAMBA2/work/pylib")
from scmamba2.model import MambaGenerator
from scmamba2.tokenizer.gene_tokenizer import GeneVocab
M="/data/rba/models/16_SC-MAMBA2"
vocab=GeneVocab.from_file(f"{M}/vocab.json")
for s in ["<pad>","<cls>","<eoc>"]:
    if s not in vocab: vocab.append_token(s)
print("vocab", len(vocab))
sd=torch.load(f"{M}/best_model.pt", map_location="cpu")
pre={k:v for k,v in sd.items() if any(k.startswith(p) for p in ["encoder","value_encoder","transformer_encoder"])}
for nl, lab in ((8,"as published: nhead(8) passed as mamba_layer"),(24,"fixed: 24")):
    m=MambaGenerator(len(vocab),512,nl,512,12,nlayers_cls=3,n_cls=1,vocab=vocab,dropout=0,pad_token="<pad>",pad_value=0,pert_pad_id=0,n_input_bins=0)
    d=m.state_dict(); d.update(pre)
    try:
        m.load_state_dict(d); print(lab, "-> load OK; params", sum(p.numel() for p in m.parameters()))
    except Exception as e:
        print(lab, "->", type(e).__name__, str(e)[:300])
print("pretrained keys loaded:", len(pre), "of", len(sd), "; not loaded:", sorted({k.split('.')[0] for k in sd} - {k.split('.')[0] for k in pre}))
