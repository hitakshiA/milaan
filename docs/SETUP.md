# Setting up Milaan

There are two ways. Look first, install later.

| | You need | You get |
|---|---|---|
| **`./milaan.sh try`** | any laptop with Linux or macOS, [uv](https://docs.astral.sh/uv/getting-started/installation), [Node 22 or newer](https://nodejs.org) | everything with papers that were read before. New papers can't be read |
| **`./milaan.sh setup`** | Linux with one NVIDIA card of 24 GB or more, Docker | everything, with your own papers |

## Look at it on a laptop

```bash
./milaan.sh try
```

It opens on <http://localhost:8080>. Click a sample. Patram's readings of the samples were saved before; the sums, the rules, the questions, the search and the Excel file are worked out live on your laptop. The first start asks whether it may fetch the papers of the school bill from the server of the city of Bengaluru. That server mostly answers only inside India. The other samples work without it.

## Install it

### What the machine needs

| | At least | Better |
|---|---|---|
| Graphics card | NVIDIA with 24 GB (L4, RTX 4090, A10) | 40 GB or more |
| Driver | 580 | the newest |
| Memory | 16 GB | 32 GB |
| Disk | 45 GB free | 100 GB |
| System | Linux with [Docker](https://docs.docker.com/engine/install) and the [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html) | |

You don't have to check this by hand: the first step of the setup does, and tells you what to do about each line that is wrong. It changes nothing before all of them are right.

### One command

```bash
./milaan.sh setup
```

It asks four things and has an answer ready for each: the size of the reader, the folder for the models, the port, and whether a folder should be watched for scans. Then it

1. downloads the models, 12 to 22 GB, and checks every file against [`deploy/weights.lock`](../deploy/weights.lock),
2. builds the programs,
3. starts them and waits until each one answers,
4. opens the browser.

The first page asks for the name of your office and makes your account. You are the administrator and can add the others under **Settings, People**.

The setup can be run again at any time. What is done is skipped, and what broke off goes on where it stopped. `./milaan.sh setup --yes` asks nothing and takes the usual answers.

### Which size of the reader?

| `--size` | Card | What it is |
|---|---|---|
| `full` | 40 GB and more | our reader in 16 bits. The usual choice on a big card |
| `fp8` | 32 GB and more, RTX 40 or newer | the same in 8 bits: reads as well, and is faster. The usual choice between 32 and 40 GB. On 24 GB it does not start beside the small models; we tried |
| `4bit` | 24 GB | the smallest, and the usual choice on a 24 GB card. On a hard page it slips more often |
| `published` | 40 GB and more | BharatGen's Patram 1.5 as they published it, without our tuning |
| `both` | 90 GB and more | our reader and the published one side by side. Every page is read by both, and a figure on which they differ goes to a person. It reads city papers best and costs about twice as much a page |
| `build` | 40 GB and more | takes the published one and our change to it, and joins the two on your machine |

`published`, `both` and `build` need `HF_TOKEN`, a token of a Hugging Face account that has accepted the terms on the page of [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B). So does the second search model, [Param2 Embedding](https://huggingface.co/bharatgenai/Param2-Embedding-1.4B). Without it, search is weak in Gujarati, Kannada, Malayalam, Punjabi and Odia; everything else works.

```bash
HF_TOKEN=hf_... ./milaan.sh setup --size published
```

Run setup again with another size to change it. The old one is kept beside it in the folder of the models, so changing back takes a minute.

How well each size reads, and how fast, is in [RESULTS.md](RESULTS.md).

## Put it on the desktop

Milaan opens in the browser. In Chrome or Edge choose **Install Milaan** in the menu of the browser, in Safari on a Mac **File, Add to Dock**. Then it has its own icon and its own window.

## Let others in

After the setup only the machine itself can open Milaan. [ADMINISTRATION.md](ADMINISTRATION.md#let-others-in) says how to open it for the office, with a certificate.

## Remove it

```bash
./milaan.sh remove
```

takes the programs away and keeps bills, papers and backups. The last line it prints says how to delete those too.
