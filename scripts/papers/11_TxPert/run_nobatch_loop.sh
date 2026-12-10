#!/usr/bin/env bash
# sensitivity variant (single batch); trainer.test skipped (verification already done in gem variant; 8x slower control averaging)
for s in 1 2 3 4 5; do
  cd /tmp && /data/conda/envs/rba-txpert/bin/python -I /home/ubuntu/rba-experiments/scripts/papers/11_TxPert/run_eval.py --skip_trainer_test \
    --cache /data/rba/processed/11_TxPert/txpert_cache --task norman_nobatch_s$s \
    --out /home/ubuntu/rba-experiments/results/11_TxPert/eval/norman_nobatch_s$s > /data/rba/logs/11_TxPert/eval_nobatch_s$s.log 2>&1
  echo "s$s rc=$?" >> /data/rba/logs/11_TxPert/eval_nobatch_done.txt
done
