# Setting up Milaan

Try saved samples first, or install Milaan.

| | You need | You get |
|---|---|---|
| **`./milaan.sh try`** | any laptop with Linux or macOS, [uv](https://docs.astral.sh/uv/getting-started/installation), [Node 22 or newer](https://nodejs.org) | everything with papers that were read before. New papers can't be read |
| **`./milaan.sh setup`** | Linux with one NVIDIA card of 24 GB or more, Docker | everything, with your own papers |

## Look at it on a laptop

```bash
./milaan.sh try
```

This opens <http://localhost:8080>, where you can select a sample bill. Patram's readings for the samples are pre-saved, while proofs, rules, review questions, search, and Excel export run live on your laptop. On first launch, it asks whether to fetch the school bill documents from Bengaluru's server, which mostly responds only inside India. The other samples work without it.

## Install it

### What the machine needs

| | At least | Better |
|---|---|---|
| Graphics card | NVIDIA with 24 GB (L4, RTX 4090, A10) | 40 GB or more |
| Driver | 580 | the newest |
| Memory | 16 GB | 32 GB |
| Disk | 45 GB free | 100 GB |
| System | Linux with [Docker](https://docs.docker.com/engine/install) and the [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html) | |

You do not need to check these manually, because the first setup step checks them and explains how to fix any unmet requirement. It makes no changes until every check passes.

### One command

```bash
./milaan.sh setup
```

It asks four questions with defaults: the reader size, the model folder, the port, and whether to watch a folder for scans. Then it

1. downloads the models, 12 to 22 GB, and checks every file against [`deploy/weights.lock`](../deploy/weights.lock),
2. builds the programs,
3. starts them and waits until each one answers,
4. opens the browser.

The first page asks for your office name and creates your administrator account. You can add other users under **Settings, People**.

You can re-run setup at any time; completed steps are skipped and interrupted steps resume. `./milaan.sh setup --yes` accepts all defaults without prompting.

### Which size of the reader?

| `--size` | Card | What it is |
|---|---|---|
| `full` | 40 GB and more | our reader in 16 bits. The usual choice on a big card |
| `fp8` | 32 GB and more, RTX 40 or newer | the same in 8 bits: reads as well, and is faster. The usual choice between 32 and 40 GB. On 24 GB it does not start beside the small models; we tried |
| `4bit` | 24 GB | the smallest, and the usual choice on a 24 GB card. On a hard page it slips more often |
| `published` | 40 GB and more | BharatGen's Patram 1.5 as they published it, without our tuning |
| `both` | 90 GB and more | our reader and the published one side by side. Every page is read by both, and a figure on which they differ goes to a person. It read city papers best in every comparison, takes about 22 seconds a page instead of 10, and costs about twice as much |
| `build` | 40 GB and more | takes the published one and our change to it, and joins the two on your machine |

`published`, `both`, and `build` require `HF_TOKEN` from a Hugging Face account that has accepted the [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B) terms. [Param2 Embedding](https://huggingface.co/bharatgenai/Param2-Embedding-1.4B), the second search model, also requires it. Without it, search is weak in Gujarati, Kannada, Malayalam, Punjabi, and Odia, while everything else works.

```bash
HF_TOKEN=hf_... ./milaan.sh setup --size published
```

Run setup again with a different size to switch. Milaan stops reading for a few minutes while the new model loads; papers that are being read wait and go on by themselves. Setup says it is ready only when the reader that answers is the size you asked for. The previous model stays in the model folder, so switching back needs no download.

Accuracy and speed for each size are in [RESULTS.md](RESULTS.md).

## Put it on the desktop

Milaan opens in your browser. In Chrome or Edge, choose **Install Milaan** in the browser menu; in Safari on macOS, choose **File, Add to Dock**. This gives it its own icon and window.

## Let others in

After setup, only the host machine can access Milaan. [ADMINISTRATION.md](ADMINISTRATION.md#let-others-in) explains how to open it to your office with a certificate.

## Remove it

```bash
./milaan.sh remove
```

This removes the programs while keeping bills, documents, and backups. Its last line prints how to delete them.
