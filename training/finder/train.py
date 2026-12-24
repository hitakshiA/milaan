"""Teach RF-DETR Small (Apache-2.0) to find rows, figure boxes, totals, ticks, strike-outs, stamps and signatures. Trained on made-up pages only.
No mirroring: the columns have an order. usage: train.py data_dir out_dir epochs batch [size]"""
import sys, os; D, out, ep, bs = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); size = int(sys.argv[5]) if len(sys.argv) > 5 else 1024; os.makedirs(out, exist_ok=True); os.chdir(out)
from rfdetr import RFDETRSmall
m = RFDETRSmall(resolution=size, num_queries=500, num_select=500)
m.train(dataset_dir=D, output_dir=out, epochs=ep, batch_size=bs, grad_accum_steps=max(1, 16 // bs), lr=1e-4, aug_config={}, num_workers=5, warmup_epochs=.3, checkpoint_interval=2, tensorboard=False, run_test=False, eval_max_dets=500, multi_scale=False)
