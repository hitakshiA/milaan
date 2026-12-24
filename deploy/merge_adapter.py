"""Puts our tuning into BharatGen's Patram 1.5 and writes a folder the official Patram server can load. Runs on the processor, a file at a time; about 4 GB of memory.
usage: merge_adapter.py base_folder adapter_folder out_folder
The change of every tuned layer is B x A x scale; it is added to that layer and nothing else is touched. The licence and notice of the original go with it."""
import json, shutil, sys, time
from pathlib import Path
import torch
from safetensors import safe_open
from safetensors.torch import load_file, save_file

base, adapter, out = map(Path, sys.argv[1:4]); t = time.time(); c = json.loads((adapter / "adapter_config.json").read_text())
assert not c.get("use_rslora") and not c.get("use_dora"), "only a plain LoRA can be merged here"
T = load_file(adapter / "adapter_model.safetensors"); k = c["lora_alpha"] / c["r"]; end = ".lora_A.weight"
change = {n[len("base_model.model."):-len(end)] + ".weight": (n, n.replace("lora_A", "lora_B")) for n in T if n.endswith(end)}; left = set(change); out.mkdir(parents=True, exist_ok=True)
for f in sorted(base.glob("*.safetensors")):
    with safe_open(f, "pt") as s:
        W = {}
        for n in s.keys():
            w = s.get_tensor(n)
            if n in change:
                a, b = (T[x].float() for x in change[n]); w = (w.float() + b @ a * k).to(w.dtype); left.discard(n)
            W[n] = w.contiguous()
        save_file(W, out / f.name, metadata=s.metadata())
    print(f.name, len(W), "tensors", flush=True)
assert not left, f"{len(left)} tuned layers are not in the base model: {sorted(left)[:3]}"
for p in base.iterdir():
    if p.suffix != ".safetensors" and p.name not in (".cache", ".git"):
        (shutil.copytree if p.is_dir() else shutil.copy)(p, out / p.name, **({"dirs_exist_ok": True} if p.is_dir() else {}))
(out / "tuned").write_text(f"{c.get('base_model_name_or_path', 'Patram 1.5 7B')} with {adapter.name}, {len(change)} layers changed"); print(f"{len(change)} layers changed, {time.time() - t:.0f} s")
