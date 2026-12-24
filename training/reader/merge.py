"""Fold one or more LoRA saves into the weights and write a folder the official Patram server can load. Several saves: their CHANGES (B x A) are averaged, never A and B apart.
SCALE=0.8 keeps only that share of the change, which pulls the model back towards plain Patram.
usage: merge.py lora_dir[,lora_dir...] out_dir"""
import sys, os, shutil, json, torch; from transformers import AutoModelForImageTextToText; from safetensors.torch import load_file
B = '/opt/dlami/nvme/patram'; L, out, K0 = sys.argv[1].split(','), sys.argv[2], float(os.environ.get('SCALE', 1)); shutil.rmtree(out, ignore_errors=True) if os.path.exists(out + '/tuned') else None; os.makedirs(out, exist_ok=True); m = AutoModelForImageTextToText.from_pretrained(B, trust_remote_code=True, dtype=torch.bfloat16).cuda(); M = dict(m.named_modules()); D = {}
for d in L:
    c = json.load(open(d + '/adapter_config.json')); s = c['lora_alpha'] / c['r']; assert not c.get('use_rslora') and not c.get('use_dora'); T = load_file(d + '/adapter_model.safetensors', device='cuda')
    for k in T:
        if k.endswith('lora_A.weight'): n = k[len('base_model.model.'):-len('.lora_A.weight')]; x = (T[k.replace('lora_A', 'lora_B')].float() @ T[k].float()) * s * K0 / len(L); D[n] = D.get(n, 0) + x
with torch.no_grad():
    for n, x in D.items(): w = M[n].weight; w.copy_((w.float() + x).to(w.dtype))
m.save_pretrained(out, safe_serialization=True, max_shard_size='5GB')
for f in os.listdir(B):
    if os.path.isfile(f'{B}/{f}') and not f.startswith('model'): shutil.copy(f'{B}/{f}', f'{out}/{f}')
K = lambda d: set(json.load(open(d + '/model.safetensors.index.json'))['weight_map']); a, b = K(B), K(out); print('changed', len(D), 'weights from', len(L), 'saves; same tensor names', a == b, len(a), sorted(a ^ b)[:4]); open(out + '/tuned', 'w').write(f'{sys.argv[1]} scale {K0}')
