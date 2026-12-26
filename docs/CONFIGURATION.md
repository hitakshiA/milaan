# Choices

`./milaan.sh setup` writes them into the file `.env` beside it. Change a line there, then run `./milaan.sh start`. Only the user who installed Milaan can read that file, because two passwords are in it.

## The usual ones

| In `.env` | Usually | What it does |
|---|---|---|
| `MILAAN_READER` | `full`, `fp8` or `4bit`, by the card | size of the reader, or `published` or `both`, see [SETUP.md](SETUP.md#which-size-of-the-reader). Change it with `./milaan.sh setup --size`, not here: the models have to be fetched |
| `WEIGHTS` | `weights/` | folder of the models |
| `WEB_PORT` | `8080` | port in the browser |
| `WEB_BIND` | `127.0.0.1` | who may reach that port. `0.0.0.0`: every machine that can reach this one |
| `WEB_SITE`, `WEB_TLS`, `WEB_INSIDE` | | a name of your own with a certificate, see [ADMINISTRATION.md](ADMINISTRATION.md#let-others-in) |
| `MILAAN_PUBLIC_URL` | `http://localhost:8080` | the address that links in the Excel file point to. With an address that only this machine knows, such as `localhost`, the file has the names of the pages and no links |
| `INBOX` | empty | a folder that is watched for scans, see [USAGE.md](USAGE.md#from-a-scanner) |
| `INBOX_OFFICE` | empty | whose bills these are. Only needed when several offices share the machine |
| `INBOX_KIND` | `construction` | or `freight` |
| `BIN_DAYS` | `30` | how long a bill stays in the bin before it is gone for good |
| `MAX_FILE_MB`, `MAX_PAGES` | `200`, `1000` | the largest file that is taken |
| `BACKUPS`, `BACKUPS_KEEP` | `backups/`, `14` | where backups go, and how many are kept |
| `WORKERS` | `4` | processes that cut pages into boxes. More help only when the card is waiting for work |
| `READ_AT_ONCE` | `36` | pages in work at the same time |
| `PATRAM_SHARE` | by the card | share of the card's memory that the reader may take. The small models beside it need up to 8 GB, 11 with the second search model |
| `PATRAM_LENGTH` | by the card | longest question and answer together, in tokens. A full page needs up to 9,000 |
| `PATRAM_BATCH` | by the card | tokens worked on in one step. One picture has up to 3,680, so never less than 4,096 |

What Milaan may approve without a person is not in this file. It is under **Settings, Office and payments**, because every change to it is kept in the history with a name and a reason. It starts at nothing.

## The others

Every setting of the server has a name that starts with `MILAAN_` and a line that explains it in [`milaan/settings.py`](../milaan/settings.py). [`deploy/compose.yaml`](../deploy/compose.yaml) shows which of them the installation passes on. An unknown name stops the start with a message, so a typing mistake can't go unnoticed.

| For | Setting |
|---|---|
| Pictures in S3 instead of a folder | `MILAAN_BLOBS=s3://bucket/prefix`, `MILAAN_KMS_KEY` |
| Several graphics cards | `MILAAN_PATRAM` takes several addresses with commas between them. Pages are spread over them |
| A second, different copy of Patram that reads every page as well | `MILAAN_PATRAM_2`, an address like `MILAAN_PATRAM`. `./milaan.sh setup --size both` sets it |
| Traces and numbers for your own monitoring | `OTEL_EXPORTER_OTLP_ENDPOINT` |
| Start only a numbered release | `MILAAN_REQUIRE_RELEASE=true` |
