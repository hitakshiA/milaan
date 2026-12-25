# What is in here

To install or run Milaan use `./milaan.sh` in the folder above; [docs/SETUP.md](../docs/SETUP.md) explains it. These are the parts it uses.

| | |
|---|---|
| `compose.yaml` | the services of one machine. Only `web` has a port, and the services with the papers have no way to the internet |
| `Dockerfile`, `Dockerfile.patram` | the images: server and screens, and the reader with vLLM |
| `Caddyfile` | the web server in front |
| `weights.lock` | every model with its version and the hash of every file |
| `fetch.py` | fetches and checks what the lock names |
| `lock_weights.py` | for us: writes the lock again after a new model has been published |
| `merge_adapter.py` | puts our tuning into BharatGen's published Patram on your machine (`--size build`) |
| `releases/` | numbered releases: which code, rules and models belong together |
| `aws/` | Terraform for an account of your own. **Only checked with `terraform validate`; nothing has been built from it.** What we ran on AWS is `./milaan.sh setup` on one machine with a card |

Settings: [docs/CONFIGURATION.md](../docs/CONFIGURATION.md). Every one with its meaning: [`milaan/settings.py`](../milaan/settings.py).
