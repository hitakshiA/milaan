# Running Milaan

All commands run in the folder above this one.

| | What it needs | What it can do |
|---|---|---|
| `deploy/local.sh` | a laptop, [uv](https://docs.astral.sh/uv/), Node 22+ | everything with the sample files; no new papers |
| `deploy/gpu.sh` | Linux, Docker, one NVIDIA card with 24 GB or more, 45 GB of disk | everything |
| `deploy/aws/` | Terraform and an AWS account | the same, inside a customer's own account |

## On one GPU machine

```bash
HF_TOKEN=hf_... deploy/gpu.sh [folder for the weights]
```

The owner of the token must have accepted the terms on the page of [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B). The script can be run again at any time; finished steps are skipped. It

1. builds the image of the small models,
2. downloads every weight at a fixed version,
3. merges our tuning into Patram (about a minute and a half, on the processor),
4. builds the other images,
5. starts seven containers and waits until all of them are healthy.

The screens are on `http://localhost:8080`, on this machine only. To let others in, put your own HTTPS proxy in front of port 8080 and set `MILAAN_PUBLIC_URL` to its address.

Make the first customer and people. `person` prints the login token once:

```bash
run() { docker compose --env-file .env -f deploy/compose.yaml run --rm migrate "$@"; }
run customer acme --name "Acme"
run person clerk@acme --customer acme --name "A clerk" --role clerk
run person engineer@acme --customer acme --name "An engineer" --role engineer
```

Stop everything with `docker compose --env-file .env -f deploy/compose.yaml --profile gpu down`. Files and database stay.

## Things to know

- **Nothing is paid by itself at first.** A new customer is in shadow mode with a limit of 0: Milaan only says what it would have paid. To change it: `run customer acme --mode live --cap 50000 --who NAME --why REASON`. A run of wrong spot checks turns automatic acceptance off again.
- **Nothing leaves the machine.** The services sit in networks without a way to the internet. Only `web` has a port.
- **Pictures are shared.** Every `api` and `worker` process needs the same `MILAAN_DATA_DIR`, or `MILAAN_BLOBS=s3://bucket/prefix`.
- **The seals.** Each process writes the last seal of the record to its own file (`MILAAN_SEAL_FILE`). `milaan-record --seals a.jsonl --seals b.jsonl` checks the whole record against them and ends with 1 if something was edited, removed or cut off. In compose these files are on the same machine as the database. They prove something against the person who runs that machine only if you copy them to a place that person can't write to.
- **Releases.** `milaan release --note "..."` numbers the running code, rules and weights into `deploy/releases/`. With `MILAAN_REQUIRE_RELEASE=true` the server refuses to start on anything else.
- **New code during a job.** Start the new version and stop the old one. The new one takes over what is left; finished pages stay.
- **Backups.** The volumes `db` and `data` hold everything.
- **Another reader.** `MILAAN_PATRAM` takes several addresses with commas between them; pages are spread over them.

All settings with their meaning are in [`milaan/settings.py`](../milaan/settings.py).

## Without Docker

```bash
uv sync --extra engine
uv run milaan demo --port 8000          # its own small Postgres, sample files, trusts the X-Person header
```

`demo` believes anybody who says who they are, so it only runs on 127.0.0.1.

## AWS

`deploy/aws/` puts the database, the pictures (encrypted with the customer's key), a small machine for the screens and a GPU machine that stops itself when there is nothing to read into the customer's own network. **So far it has only been checked with `terraform validate`; nothing has been built from it.** What we did run on AWS is `deploy/gpu.sh` on one g7e.2xlarge.
