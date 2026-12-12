"""Apply the RBA minimal fixes to a COPY of the official SC-MAMBA2 code (work dir). Each edit is an exact string
replacement that must match once. Classes: [path] = path/config only; [fix] = minimal bug fix (import name, typo,
wrong kwargs, positional-argument order); [rba] = RBA instrumentation (outputs only, no effect on training/eval).
Usage: python apply_minimal_fixes.py <work SC-MAMBA2 dir>"""
import sys, pathlib
W = pathlib.Path(sys.argv[1])
S = W / "reproduce/Fig4_PerturbPred_rba.py"
G = W / "scmamba2/model/generation_model.py"
PP = W / "scmamba2/preprocess.py"
EDITS = [
 (S, "[rba] training seed override for the seed-replicate runs (default 0 = original)", "    seed=0,\n    data_name=\"norman\"", "    seed=int(os.environ.get('RBA_SEED', 0)),\n    data_name=\"norman\""),
 (S, "[path] do not pin GPU 4", "os.environ['CUDA_VISIBLE_DEVICES'] = '4'\n", ""),
 (S, "[fix] package is scmamba2, not scmamba", "from scmamba.model import MambaGenerator\n\nimport scmamba\nfrom scmamba.loss import masked_mse_loss, masked_relative_error\nfrom scmamba.tokenizer.gene_tokenizer import GeneVocab\nfrom scmamba.utils import",
  "from scmamba2.model import MambaGenerator\n\nimport scmamba2 as scmamba\nfrom scmamba2.loss import masked_mse_loss, masked_relative_error\nfrom scmamba2.tokenizer.gene_tokenizer import GeneVocab\nfrom scmamba2.utils import"),
 (S, "[fix] wandb used but never imported/initialised -> disabled run", "from types import SimpleNamespace\n",
  "from types import SimpleNamespace\nimport wandb\nwandb.init(mode=\"disabled\")\n"),
 (S, "[path] public Zenodo weights instead of internal NAS path", "load_model='/mnt/nas/data/personal/fan.zhang/2_Transcript/scMamba_exp/model_save/exp20-SC-MAMBA-24-BI-Smart-Flip-Share-Wholebody-2023-epoch6',",
  "load_model='/data/rba/models/16_SC-MAMBA2',"),
 (S, "[path] save dir", "save_dir = Path(f\"./save/dev_perturb_mamba_2024wholebody_6epoch_1gpu_{data_name}-{time.strftime('%b%d-%H-%M')}/\")",
  "save_dir = Path(os.environ.get('RBA_SAVE_DIR', f\"./save/dev_perturb_mamba_2024wholebody_6epoch_1gpu_{data_name}-{time.strftime('%b%d-%H-%M')}/\"))"),
 (S, "[path] paper-specific GEARS data dir (avoid split-file collision)", "    pert_data = PertData(\"./data\")\n    pert_data.load(data_name=data_name)\n\n# %%",
  "    pert_data = PertData(\"/data/rba/processed/16_SC-MAMBA2/data\")\n    pert_data.load(data_name=data_name)\n\n# %%"),
 (S, "[fix] nhead was passed positionally as mamba_layer (8); checkpoint has 24 Mamba layers ('SC-MAMBA-24-BI' in the original weight path)",
  "    ntokens,\n    embsize,\n    nhead,\n    d_hid,\n    nlayers,\n    nlayers_cls=n_layers_cls,",
  "    ntokens,\n    embsize,\n    int(os.environ.get('RBA_MAMBA_LAYER', 24)),\n    d_hid,\n    nlayers,\n    nlayers_cls=n_layers_cls,"),
 (S, "[fix] undefined type annotation TransformerGenerator (NameError at def)", "loader: DataLoader, model: TransformerGenerator, device", "loader: DataLoader, model: MambaGenerator, device"),
 (S, "[fix] undefined type annotation TransformerGenerator (NameError at def)", "    model: TransformerGenerator, pert_list", "    model: MambaGenerator, pert_list"),
 (S, "[rba] optional cap on train batches for the smoke test only (unset in the full run)", "    for batch, batch_data in enumerate(train_loader):\n        batch_size = len(batch_data.y)\n        batch_data.to(device)\n        x: torch.Tensor = batch_data.x  # (batch_size * n_genes, 2)\n        ori_gene_values = x[:, 0].view(batch_size, n_genes)",
  "    for batch, batch_data in enumerate(train_loader):\n        if os.environ.get('RBA_MAX_BATCHES') and batch >= int(os.environ['RBA_MAX_BATCHES']):\n            break\n        batch_size = len(batch_data.y)\n        batch_data.to(device)\n        x: torch.Tensor = batch_data.x  # (batch_size * n_genes, 2)\n        ori_gene_values = x[:, 0].view(batch_size, n_genes)"),
 (S, "[rba] save test predictions and per-condition metrics; log peak VRAM", "metrics = [\"pearson_delta\", \"pearson_delta_de\"]\nmetrics_non_dropout",
  "import pickle\npickle.dump({k: test_res[k] for k in ('pert_cat',)}, open(save_dir / 'test_pert_cat.pkl', 'wb'))\nnp.savez_compressed(save_dir / 'test_res.npz', **{k: v.astype(np.float32) if k != 'pert_cat' else v for k, v in test_res.items()})\npickle.dump(deeper_res, open(save_dir / 'deeper_res.pkl', 'wb'))\npickle.dump(pert_data.subgroup, open(save_dir / 'subgroup.pkl', 'wb'))\nlogger.info(f'peak_vram_gb {torch.cuda.max_memory_allocated() / 1e9:.2f}')\n\nmetrics = [\"pearson_delta\", \"pearson_delta_de\"]\nmetrics_non_dropout"),
 (PP, "[fix] package-internal import name scmamba -> scmamba2 (import scmamba2 fails otherwise)", "from scmamba import logger\n", "from scmamba2 import logger\n"),
 (G, "[fix] ClsDecoder used in MambaGenerator.__init__ but not imported (NameError at construction)", "    ContinuousValueEncoder,\n    mambaformer,\n)", "    ContinuousValueEncoder,\n    mambaformer,\n    ClsDecoder,\n)"),
 (G, "[fix] _encode calls undefined self.mamba_encoder; the encoder is defined as self.transformer_encoder (name used by the checkpoint and load_param_prefixs)",
  "        output = self.mamba_encoder(\n", "        output = self.transformer_encoder(\n"),
 (G, "[fix] pred_perturb passes CLS/CCE/MVC/ECS kwargs that forward() does not accept",
  "                    src_key_padding_mask=src_key_padding_mask,\n                    CLS=False,\n                    CCE=False,\n                    MVC=False,\n                    ECS=False,\n                    do_sample=True,",
  "                    src_key_padding_mask=src_key_padding_mask,\n                    do_sample=True,"),
]
for f, why, old, new in EDITS:
    t = f.read_text()
    assert t.count(old) == 1, (f, why, t.count(old))
    f.write_text(t.replace(old, new)); print("applied", f.name, why)
