#!/usr/bin/env bash
# Milaan on one machine, from nothing to every day. `./milaan.sh` alone lists what it can do.
# Every choice is kept in the file .env beside this one. It holds two passwords, so only you can read it.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
HERE=$PWD

# ---------- small things
if [ -t 1 ]; then B=$'\033[1m' G=$'\033[32m' Y=$'\033[33m' R=$'\033[31m' N=$'\033[0m'; else B= G= Y= R= N=; fi
step() { printf '\n%s%s%s\n' "$B" "$*" "$N"; }
good() { printf '  %sok%s     %s\n' "$G" "$N" "$*"; }
look() { printf '  %slook%s   %s\n' "$Y" "$N" "$*"; }
wrong() { printf '  %swrong%s  %s\n' "$R" "$N" "$*"; BAD=1; }
die() { printf '%s%s%s\n' "$R" "$*" "$N" >&2; exit 1; }
have() { command -v "$1" >/dev/null 2>&1; }
val() { [ -f .env ] && sed -n "s/^$1=//p" .env | tail -1 || true; }                         # one choice out of .env
put() {                                                                                       # and into it. The file is written anew and swapped, so it is never half there
  local t; t=$(umask 077; mktemp .env.XXXXXX); { [ -f .env ] && grep -v "^$1=" .env || true; printf '%s=%s\n' "$1" "$2"; } > "$t"; mv "$t" .env; }
ask() {                                                                                       # question, answer when nothing is typed
  local a; if [ -n "${YES:-}" ] || [ ! -t 0 ]; then printf '%s\n' "$2"; return; fi
  read -r -p "  $1 [$2] " a; printf '%s\n' "${a:-$2}"; }
sure() { local a; [ -n "${YES:-}" ] && return 0; [ -t 0 ] || die "This needs a yes. Add --yes when nobody can be asked."; read -r -p "  $1 [y/N] " a; case $a in y|Y|yes|Yes) return 0;; *) return 1;; esac; }
dc() { docker compose "$@"; }
ready() { [ -f .env ] || die "Milaan is not set up here yet. Run: ./milaan.sh setup"; }
url() { local u; u=$(val MILAAN_PUBLIC_URL); printf '%s' "${u:-http://localhost:$(val WEB_PORT)}"; }
running() { ready; [ -n "$(dc ps -q --status running api 2>/dev/null)" ] || die "Milaan is stopped. Start it first: ./milaan.sh start"; }
TB= TR=; trap 'rm -rf ${TB:+"$TB"} ${TR:+"$TR"}' EXIT                                          # half-made copies never stay behind
slow() {                                                                                      # a long step says that it is still at work, and shows what it wrote only when it fails
  local what=$1 log p from=$SECONDS said=0; shift; log=$(mktemp); printf '  ...    %s\n' "$what"; "$@" >"$log" 2>&1 & p=$!; trap 'kill '"$p"' 2>/dev/null; rm -f '"$log"'; exit 130' INT TERM
  while kill -0 "$p" 2>/dev/null; do sleep 1; if [ $(((SECONDS - from) / 60)) -gt $said ]; then said=$(((SECONDS - from) / 60)); printf '         still at work, %s min\n' "$said"; fi; done
  trap - INT TERM; if wait "$p"; then rm -f "$log"; else tail -40 "$log" >&2; rm -f "$log"; return 1; fi; }
health() { dc exec -T api python -c "import urllib.request as u; print(u.urlopen('http://127.0.0.1:8000/api/health', timeout=5).read().decode())" 2>/dev/null; }

# ---------- does this machine have what it needs?
CARD=0
machine() {
  BAD=
  have docker || { wrong "Docker is missing. How to get it: https://docs.docker.com/engine/install"; return 1; }
  docker info >/dev/null 2>&1 || { wrong "Docker does not answer. Start it, or let your user talk to it: sudo usermod -aG docker $(id -un), then sign out and in"; return 1; }
  docker compose version >/dev/null 2>&1 && good "Docker with compose $(docker compose version --short)" || wrong "The compose part of Docker is missing: https://docs.docker.com/compose/install"
  if ! have nvidia-smi || ! nvidia-smi -L >/dev/null 2>&1; then wrong "No NVIDIA card answers. To look at Milaan without one: ./milaan.sh try"; return 1; fi
  CARD=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | head -1); local name driver; name=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1); driver=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader | head -1)
  if [ "$CARD" -lt 22000 ]; then wrong "$name has $((CARD / 1000)) GB. Milaan needs a card with 24 GB or more"; else good "$name, $((CARD / 1000)) GB"; fi
  if [ "${driver%%.*}" -lt 580 ]; then wrong "The driver of the card is $driver. The reader needs 580 or newer"; else good "Driver $driver"; fi
  docker info --format '{{range $k, $v := .Runtimes}}{{$k}} {{end}}{{range .CDISpecDirs}}{{.}} {{end}}' 2>/dev/null | grep -q nvidia || ls /etc/cdi/*nvidia* /var/run/cdi/*nvidia* >/dev/null 2>&1 && good "Docker can use the card" || wrong "Docker can't use the card yet. Install the NVIDIA Container Toolkit: https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html"
  if [ -r /proc/meminfo ]; then local ram; ram=$(($(sed -n 's/^MemTotal: *\([0-9]*\).*/\1/p' /proc/meminfo) / 1000000)); [ "$ram" -ge 28 ] && good "$ram GB of memory" || { [ "$ram" -ge 14 ] && look "$ram GB of memory. 32 is better: large files may take long" || wrong "$ram GB of memory. Milaan needs 16, and 32 is better"; }; fi
  local w free; w=${WEIGHTS:-$HERE/weights}; mkdir -p "$w"; free=$(($(df -Pk "$w" | awk 'NR==2 {print $4}') / 1000000)); local need=45; [ -f "$w/weights.json" ] && need=5
  [ "$free" -ge "$need" ] && good "$free GB free on the disk" || wrong "$free GB free on the disk. This step needs $need"
  if [ -z "$(docker ps -q --filter name=^milaan-web)" ] && (exec 3<>"/dev/tcp/127.0.0.1/$PORT") 2>/dev/null; then wrong "Something else already uses port $PORT. Choose another one: ./milaan.sh setup --port 8090"; else good "Port $PORT"; fi
  if [ ! -f "$w/weights.json" ]; then curl -sfI --max-time 15 https://huggingface.co >/dev/null && good "huggingface.co answers" || wrong "huggingface.co does not answer. The models come from there, once"; fi
  have openssl || wrong "openssl is missing. It makes the passwords of the database"
  [ -z "$BAD" ]
}

setup() {
  SIZE= PORT=$(val WEB_PORT) WEIGHTS=$(val WEIGHTS) IN=$(val INBOX) URL=$(val MILAAN_PUBLIC_URL); PORT=${PORT:-8080}
  while [ $# -gt 0 ]; do case $1 in
    --yes|-y) YES=1;; --size) SIZE=${2:?}; shift;; --port) PORT=${2:?}; shift;; --weights) WEIGHTS=${2:?}; shift;; --inbox) IN=${2:?}; shift;; --url) URL=${2:?}; shift;; *) die "setup does not know $1. It knows: --yes --size full|fp8|4bit|published|both|build --port 8080 --weights FOLDER --inbox FOLDER --url ADDRESS";; esac; shift; done
  step "1 of 5  This machine"; machine || die "Nothing was changed. Put the lines marked 'wrong' right, then run this again."
  local fits=4bit; [ "$CARD" -ge 30000 ] && fits=fp8; [ "$CARD" -ge 40000 ] && fits=full
  step "2 of 5  Your choices"
  local was; was=$(val MILAAN_READER)
  if [ -z "$SIZE" ]; then echo "  The reader comes in three sizes: full (16 bits, for cards of 40 GB and more), fp8 (8 bits, for 32 GB and more), 4bit (for 24 GB). Also: published (BharatGen's own Patram 1.5 without our tuning, 16 bits; needs HF_TOKEN) and both (the two side by side, for cards of 90 GB and more; needs HF_TOKEN)."; SIZE=$(ask "Which one?" "${was:-$fits}"); fi
  case $SIZE in full|published|build) [ $fits = full ] || die "The size '$SIZE' needs a card with 40 GB or more. Take $fits.";; fp8) [ $fits != 4bit ] || die "The size 'fp8' needs a card with 32 GB or more: beside the small models it does not start on 24 GB. Take 4bit.";; both) [ "$CARD" -ge 90000 ] || die "The size 'both' needs a card with 90 GB or more, because Patram runs on it twice. Take $fits.";; 4bit) ;; *) die "'$SIZE' is not a size. It is full, fp8, 4bit, published, both or build.";; esac
  WEIGHTS=$(ask "Folder for the models" "${WEIGHTS:-$HERE/weights}"); [ -n "${YES:-}" ] || PORT=$(ask "Port in the browser" "$PORT")
  if [ -z "$IN" ] && [ -z "${YES:-}" ] && [ -t 0 ]; then echo "  Milaan can watch a folder, so a scanner or a shared drive can send papers in."; IN=$(ask "Which folder? (none: leave it out)" none); [ "$IN" = none ] && IN=; fi
  mkdir -p "$WEIGHTS"; WEIGHTS=$(cd "$WEIGHTS" && pwd); if [ -n "$IN" ]; then mkdir -p "$IN"; IN=$(cd "$IN" && pwd); fi
  [ -n "$(val POSTGRES_PASSWORD)" ] || put POSTGRES_PASSWORD "$(openssl rand -hex 16)"; [ -n "$(val APP_PASSWORD)" ] || put APP_PASSWORD "$(openssl rand -hex 16)"
  put COMPOSE_FILE deploy/compose.yaml; if [ "$SIZE" = both ]; then put COMPOSE_PROFILES gpu,both; put MILAAN_PATRAM_2 http://patram2:8000; else put COMPOSE_PROFILES gpu; put MILAAN_PATRAM_2 ""; fi; put MILAAN_READER "$SIZE"; put WEIGHTS "$WEIGHTS"; put WEB_PORT "$PORT"; put INBOX "$IN"; put MILAAN_PUBLIC_URL "${URL:-http://localhost:$PORT}"
  # What the reader may take of the card: the small models beside it need up to 8 GB, 11 with the second search model. A page needs up to 9,000 tokens, and 1,000 tokens take half a GB. One picture has up to 3,680 tokens, so a step has to hold more than that.
  local share=58; [ $fits = 4bit ] || share=$(((CARD - 12000) * 100 / CARD)); [ $share -le 75 ] || share=75; [ "$SIZE" != both ] || share=40; put PATRAM_SHARE "0.$share"
  if [ $fits = full ]; then put PATRAM_LENGTH 16384; put PATRAM_BATCH 8192; else put PATRAM_LENGTH 10240; put PATRAM_BATCH 4096; fi
  good "Saved in $HERE/.env"
  if [ -n "$was" ] && [ "$was" != "$SIZE" ] && [ -n "$(dc ps -q --status running patram 2>/dev/null)" ]; then look "The reader changes from $was to $SIZE. The old one works until the new one is here, then no page is read for two to five minutes. Papers that come in wait in the queue, and nothing is lost."; fi
  step "3 of 5  The models (9 to 20 GB the first time, each file is checked)"; models
  step "4 of 5  The programs"; slow "building the screens, the server and the reader (about 3 minutes the first time, seconds after that)" dc --progress quiet build -q || die "The programs could not be built. The reason stands above."; good "built"
  step "5 of 5  Start (the reader needs two to five minutes)"
  if [ -z "$(val MILAAN_USER)" ] && [ "$(id -u)" != 0 ]; then                                  # Milaan works as the person who installs it, so that the watched folder and the backups are theirs. An older installation is handed over
    if docker volume inspect milaan_data >/dev/null 2>&1; then dc stop api worker >/dev/null 2>&1 || true; in_data 'chown -R "$1" /data' "$(id -u):$(id -g)" </dev/null; fi; put MILAAN_USER "$(id -u):$(id -g)"
  fi; start_all
  step "Milaan runs on $(url)"
  if health | grep -q '"database": true'; then dc exec -T api python -m milaan.api check | sed 's/^/  /' || true; fi
  in_use || true
  if start_says '"setup":true'; then printf '\nOpen that address and make the first account. It is yours, and it can add the others.\n'; else printf '\nEverybody signs in as before.\n'; fi
  have curl && open_it quiet || true
}

models_tool() { docker run --rm --user "$(id -u):$(id -g)" -v "$(val WEIGHTS):/w" -v "$HERE/deploy:/deploy:ro" -v "$HERE/helpers:/helpers:ro" -e HF_TOKEN -e MILAAN_READER="$(val MILAAN_READER)" -e HF_HUB_OFFLINE=0 -e HF_HUB_DISABLE_TELEMETRY=1 -e HF_HOME=/tmp/hf --entrypoint python milaan-helpers "$@"; }
models() {                                                                                    # in a container, so this machine needs no Python packages
  slow "building the program that fetches and checks them (about 5 minutes the first time, seconds after that)" docker build -q -t milaan-helpers helpers || die "It could not be built. The reason stands above."
  local w s; w=$(val WEIGHTS); s=$(val MILAAN_READER)
  models_tool /deploy/fetch.py /w
  if [ "$s" = build ] && [ ! -f "$w/patram/tuned" ]; then models_tool /deploy/merge_adapter.py /w/base /w/adapter /w/patram; rm -f "$w/weights.json"; fi
  if [ ! -f "$w/weights.json" ] || [ "$w/reader" -nt "$w/weights.json" ]; then models_tool /helpers/name_weights.py /w "$s" >/dev/null; fi
  put WEIGHTS_ID "$(sums "$w/weights.json" | cut -c1-16)"                                        # deploy/compose.yaml hands it to the reader, so other weights always mean a fresh start of it
  if [ -f "$w/search/Param2-Embedding-1.4B/config.json" ]; then good "all models are in $w"; else good "the models that Milaan needs are in $w"; look "One is left out: BharatGen's Param2-Embedding-1.4B, the second search model. Without it the search is weak in Gujarati, Kannada, Malayalam, Punjabi and Odia. It needs HF_TOKEN, see docs/SETUP.md"; fi
}

start_says() { dc exec -T api python -c "import urllib.request as u; print(u.urlopen('http://127.0.0.1:8000/api/start', timeout=5).read().decode().replace(' ', ''))" 2>/dev/null | grep -q "$1"; }
in_use() {                                                                                    # which reader answers this minute, asked of the reader itself and not of the choice in .env
  local id want got since; id=$(dc ps -q --status running patram 2>/dev/null | head -1); want=$(val WEIGHTS_ID); [ -n "$id" ] || return 0
  got=$(docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' "$id" | sed -n 's/^WEIGHTS_ID=//p'); since=$(docker inspect -f '{{.State.StartedAt}}' "$id" | cut -c1-16 | tr T ' ')
  if [ -n "$want" ] && [ "$got" != "$want" ]; then wrong "the reader still runs with other weights than the ones chosen ($(val MILAAN_READER)). Load them: ./milaan.sh start"; return 1; fi
  if dc exec -T patram curl -sf http://127.0.0.1:8000/v1/models >/dev/null 2>&1; then good "reader     $(val MILAAN_READER), loaded at $since UTC and answering"; else look "reader     $(val MILAAN_READER), started at $since UTC and still loading. Pages wait until it answers"; fi; }
start_all() { slow "starting. The reader loads its model into the card, which takes two to five minutes" dc --progress quiet up -d --wait --wait-timeout 1200 || { dc ps; die "Something did not start. See why: ./milaan.sh logs patram     (or: helpers, api, worker, web, postgres)"; }; good "everything runs"; }

status() {
  ready; step "$(url)"
  dc ps -a --format '{{.Service}}|{{.State}}|{{.Health}}|{{.Status}}' | sort | uniq -c | while read -r n l; do IFS='|' read -r s st h r <<< "$l"; [ "$n" = 1 ] || s="$n $s"
    case "$st $h" in "running healthy"|"running ") good "$(printf '%-10s %s' "$s" "$(sed 's/^Up/since/; s/ (.*//' <<< "$r")")";; "exited "*) [ "${s##* }" = migrate ] || printf '  %swrong%s  %-10s stopped\n' "$R" "$N" "$s";; *) printf '  %slook%s   %-10s %s %s\n' "$Y" "$N" "$s" "$st" "$h";; esac; done
  dc exec -T api python - 2>/dev/null <<'PY' || printf '\n  Milaan does not answer.\n'
import json, urllib.error, urllib.request as u
try: h = json.load(u.urlopen("http://127.0.0.1:8000/api/health", timeout=5))
except urllib.error.HTTPError as e: h = json.load(e)
w, q = h.get("waiting_seconds"), sum(h["queue"].values())
print(f"\n  {h['readers']} readers, {q} jobs in the queue" + (f", the oldest page waits {round(w / 60)} minutes" if w else "") + ("" if h["can_read"] else ". Nothing can be read now. See why: ./milaan.sh logs worker"))
PY
  in_use || true
  local b; b=$(dc exec -T api cat /data/last_backup 2>/dev/null || true); [ -n "$b" ] || b=$(d=$(val BACKUPS); ls -1t "${d:-$HERE/backups}"/milaan-*.tar 2>/dev/null | head -1 || true); echo "  Last backup: ${b:-none yet. Make one with ./milaan.sh backup}"
}

open_it() { local u; u=$(url); for c in xdg-open open wslview; do if have $c && { [ "$c" != xdg-open ] || [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; }; then $c "$u" >/dev/null 2>&1 && return; fi; done; [ "${1:-}" = quiet ] || echo "Open $u"; }

# ---------- copies
backup() {                                                                                    # one file with the database, every paper and the seals of the history
  running; local dir name; dir=${1:-$(val BACKUPS)}; dir=${dir:-$HERE/backups}; mkdir -p "$dir"; dir=$(cd "$dir" && pwd); name=milaan-$(date +%Y-%m-%d-%H%M%S); TB=$(umask 077; mktemp -d "$dir/.making.XXXXXX")
  step "Backup"
  dc exec -T api sh -c 'cd /data && tar -cf - $(ls seals*.jsonl 2>/dev/null)' > "$TB/seals.tar"     # the seals first: then the history in the copy can only be longer than they say, never shorter
  dc exec -T postgres pg_dump -U postgres -d milaan -Fc -Z6 > "$TB/database.dump"
  dc exec -T api tar -C /data -cf - --exclude=./last_backup --exclude='./seals*.jsonl' --exclude=./cache . > "$TB/papers.tar"      # the papers last: a paper is never changed, and one that comes in between does no harm
  dc exec -T postgres pg_restore --list < "$TB/database.dump" > "$TB/list" && grep -q 'TABLE DATA milaan page ' "$TB/list" || die "The copy of the database can't be read back. Nothing was kept."
  tar -tf "$TB/papers.tar" >/dev/null || die "The copy of the papers can't be read back. Nothing was kept."; rm "$TB/list"
  { echo "made=$(date -u +%Y-%m-%dT%H:%M:%SZ)"; echo "database_version=$(dc exec -T postgres psql -U postgres -d milaan -Atc "select obj_description('milaan'::regnamespace)")"; echo "program=$(cat VERSION)"; } > "$TB/about.txt"
  (cd "$TB" && sums database.dump papers.tar seals.tar about.txt > SHA256SUMS && (umask 077; tar -cf "../$name.tar.part" about.txt SHA256SUMS seals.tar database.dump papers.tar)); mv "$dir/$name.tar.part" "$dir/$name.tar"
  date -u +%Y-%m-%dT%H:%M:%SZ | dc exec -T api sh -c 'cat > /data/last_backup'
  good "$dir/$name.tar, $(du -h "$dir/$name.tar" | cut -f1)"
  local keep; keep=$(val BACKUPS_KEEP); keep=${keep:-14}; ls -1t "$dir"/milaan-????-??-??-??????.tar 2>/dev/null | tail -n +$((keep + 1)) | while read -r old; do rm -f "$old"; echo "  removed $(basename "$old"), $keep are kept"; done
  rm -rf "$TB"; TB=; SAVED="$dir/$name.tar"
}
sums() { if have sha256sum; then sha256sum "$@"; else shasum -a 256 "$@"; fi; }

in_data() { docker run --rm -i --user 0 -v milaan_data:/data --entrypoint sh milaan-helpers -c "$1" - "${2:-}"; }     # works on the papers themselves, whoever they belong to
restore() {                                                                                   # everything is laid out beside what is there and swapped at the end, so a restore that breaks off changes nothing
  ready; local f=${1:-}; [ -f "$f" ] || die "Which backup? ./milaan.sh restore backups/milaan-....tar"; f=$(cd "$(dirname "$f")" && pwd)/$(basename "$f")
  TR=$(umask 077; mktemp -d "$HERE/.restore.XXXXXX"); local none="Nothing was changed. Start Milaan with ./milaan.sh start"
  step "Looking at the backup"; tar -C "$TR" -xf "$f" 2>/dev/null && (cd "$TR" && if have sha256sum; then sha256sum -c --quiet SHA256SUMS; else shasum -a 256 -c -q SHA256SUMS; fi) 2>/dev/null || die "The file is damaged. Nothing was changed."; sed 's/^/  /' "$TR/about.txt"
  sure "Everything that is in Milaan now is replaced by this backup. Go on?" || die "Nothing was changed."
  if [ -z "${NO_COPY:-}" ] && [ -n "$(dc ps -q --status running api)" ]; then backup; echo "  That is what was here before, in case you want it back."; fi
  step "Restoring"; dc stop web api worker >/dev/null 2>&1 || true; dc --progress quiet up -d --wait postgres
  dc --progress quiet run --rm -T migrate >/dev/null || die "The database does not answer. $none"      # makes the role of the app when the database is new
  dc exec -T postgres psql -U postgres -v ON_ERROR_STOP=1 -q -c 'set client_min_messages = warning' -c 'drop database if exists milaan_new with (force)' -c 'create database milaan_new'
  dc exec -T postgres pg_restore -U postgres -d milaan_new --exit-on-error < "$TR/database.dump" || die "The database in the backup could not be read. $none"
  in_data 'rm -rf /data/.new && mkdir /data/.new && tar --no-same-owner -C /data/.new -xf -' < "$TR/papers.tar" && in_data 'tar --no-same-owner -C /data/.new -xf -' < "$TR/seals.tar" || die "There is no room for the papers. $none"
  dc exec -T postgres psql -U postgres -v ON_ERROR_STOP=1 -q -c 'drop database milaan with (force)' -c 'alter database milaan_new rename to milaan'
  in_data 'cd /data && find . -mindepth 1 -maxdepth 1 ! -name .new -exec rm -rf {} + && find .new -mindepth 1 -maxdepth 1 -exec mv {} . \; && rm -rf .new && chown -R "$1" /data' "$(u=$(val MILAAN_USER); echo "${u:-10001:10001}")" </dev/null
  good "database and papers are back"; start_all
  step "Is everything there?"; dc exec -T api python -m milaan.api verify | sed 's/^/  /'; rm -rf "$TR"; TR=
}

update() {
  step "First a backup"; backup; local copy=$SAVED was; was=$(cat VERSION)
  if [ -d .git ] && have git; then step "The new program"; git pull --ff-only || die "git could not go on by itself. Nothing was changed."; else step "This folder is not a git copy"; echo "  Put the files of the new release over these. Your .env, weights and backups stay. Then run this again."; [ "${1:-}" = --here ] || sure "Did you do that already?" || exit 0; fi
  exec bash "$HERE/milaan.sh" _finish_update "$copy" "$was"                                   # the new version of this very file does the rest
}
finish_update() {
  step "The models"; models; step "The programs"; slow "building" dc --progress quiet build -q || die "The new version could not be built. The old one still runs."; good "built $(cat VERSION)"; step "Start"
  slow "starting, two to five minutes" dc --progress quiet up -d --wait --wait-timeout 1200 || die "The new version did not start. Try once more with ./milaan.sh setup --yes, which also builds a repaired version after another git pull. To go back: put the files of version $2 here again, then ./milaan.sh restore $1"
  dc exec -T api python -m milaan.api verify | sed 's/^/  /'; docker image prune -f >/dev/null; step "Updated from $2 to $(cat VERSION). The backup from before is $1"
}

nightly() {
  ready; have crontab || die "There is no crontab on this machine. Let your own scheduler run: $HERE/milaan.sh backup"
  local line="15 2 * * * cd $(printf %q "$HERE") && ./milaan.sh backup >> backups/nightly.log 2>&1"; mkdir -p backups
  { crontab -l 2>/dev/null | grep -vF "./milaan.sh backup" || true; [ "${1:-on}" = off ] || echo "$line"; } | crontab -; [ "${1:-on}" = off ] && good "no nightly backup any more" || good "a backup every night at 2:15 into $HERE/backups, the last $(k=$(val BACKUPS_KEEP); echo ${k:-14}) are kept"
}

# ---------- the evaluation, with this installation's own Patram
measure() {                                                                                   # reads the public test sets anew and counts everything; `measure city` the city bills too. The two doors to the models are open only while it runs, and only on this machine
  running; have uv || die "This one command also needs uv, which brings the right Python: https://docs.astral.sh/uv/getting-started/installation. The product itself runs without it."
  local p h two=; p=$(val MEASURE_PATRAM_PORT); h=$(val MEASURE_HELPERS_PORT); p=${p:-8000} h=${h:-8100}; [ "$(val MILAAN_READER)" != both ] || two=http://127.0.0.1:$p/second      # the second copy of Patram: pages that the product reads with both are read with both here
  trap 'dc --profile measure rm -sf measure >/dev/null 2>&1 || true' EXIT; dc --progress quiet --profile measure up -d --no-deps measure
  for _ in $(seq 30); do curl -sf -o /dev/null "http://127.0.0.1:$p/v1/models" && { [ -z "$two" ] || curl -sf -o /dev/null "$two/v1/models"; } && break; sleep 1; done
  PATRAM=http://127.0.0.1:$p PATRAM_2=$two HELPERS=http://127.0.0.1:$h READER=$(val MILAAN_READER) MILAAN_WEIGHTS="$(val WEIGHTS)/weights.json" results/reproduce.sh gpu "$@"
}

# ---------- without a graphics card
try_it() {                                                                                    # the screens, the sums, the rules, the questions and the search run live. Patram's readings of the sample papers were saved before
  local port=${1:-8080}; have uv || die "uv is missing. It brings the right Python: https://docs.astral.sh/uv/getting-started/installation"
  have node && [ "$(node -p 'process.versions.node.split(".")[0]')" -ge 22 ] || die "Node 22 or newer is missing: https://nodejs.org"
  ! (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null || die "Something already answers on port $port. Take another one: ./milaan.sh try 8090"
  step "1 of 3  Packages"; uv sync -q --extra engine
  step "2 of 3  Screens"; if [ ! -f web/dist/index.html ] || [ -n "$(find web/src web/public web/index.html web/package.json -newer web/dist/index.html -print -quit)" ]; then (cd web && npm ci --no-audit --no-fund --silent && npm run build --silent -- --logLevel error >/dev/null); fi
  step "3 of 3  Sample papers"
  if [ ! -d samples/papers/school ]; then echo "  The best sample is a real school bill. Its papers are public and stay with the city of Bengaluru, so they are fetched from there (12 MB). That server mostly answers only inside India."; case $(ask "Fetch them now?" yes) in y*|Y*) uv run -q python samples/fetch.py school || look "Not today. The other samples work without it.";; esac; fi
  echo; echo "  This edition shows the sample papers with readings that Patram made before. It reads no new papers, also on a machine with a graphics card: for that there is ./milaan.sh setup"
  (for _ in $(seq 240); do if (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; then printf '\n%sOpen http://localhost:%s%s   (Ctrl-C stops it)\n' "$B" "$port" "$N"; exit; fi; sleep 0.5; done) &
  exec uv run -q milaan demo --port "$port"
}

office() {
  [ $# -eq 3 ] || die 'Say it like this: ./milaan.sh office "Ward 14" "Asha Rao" asha     (the office, its administrator, the name to sign in with)'
  local id w; id=$(printf %s "$1" | tr 'A-Z' 'a-z' | sed 's/[^a-z0-9][^a-z0-9]*/-/g; s/^-//; s/-$//' | cut -c1-40); [ -n "$id" ] || die "The name of the office needs a few Latin letters or digits."
  dc run --rm -T migrate customer "$id" --name "$1" >/dev/null 2>&1 || die "The office was not made. ./milaan.sh check"
  w=$(dc exec -T api python -m milaan.api person "$3" --customer "$id" --name "$2" --role engineer --admin) || die "The office $1 is there, but nobody was added to it."
  printf '%s (%s) is ready. %s signs in as %s with this first password, shown once and to be changed at the first sign-in:\n%s\n' "$1" "$id" "$2" "$3" "$w"
  [ -z "$(val INBOX)" ] || [ -n "$(val INBOX_OFFICE)" ] || look "The watched folder waits until .env says whose bills these are: INBOX_OFFICE=$id or another one (./milaan.sh check lists them). Then ./milaan.sh start"
}
usage() { cat <<T
${B}Milaan $(cat VERSION 2>/dev/null)${N}

  ./milaan.sh setup            everything, from nothing. Safe to run again. Asks a few things; --yes takes the usual answers
  ./milaan.sh try              look at it on a laptop, without a graphics card

  ./milaan.sh start            start it      ./milaan.sh stop       stop it, nothing is lost
  ./milaan.sh status           how it is     ./milaan.sh open       in the browser
  ./milaan.sh check            looks at everything it needs and says what to do
  ./milaan.sh logs [part]      what the parts say: api worker patram helpers web postgres

  ./milaan.sh backup [folder]  one file with everything. ./milaan.sh nightly makes one every night
  ./milaan.sh restore FILE     back to a backup, here or on a new machine
  ./milaan.sh verify           is every paper still there, is the history untouched, are the models the right ones?
  ./milaan.sh update           a backup, then the new version

  ./milaan.sh measure          the evaluation of docs/RESULTS.md again, with the Patram of this machine. Needs uv, about 10 GB of public test sets and several hours

  ./milaan.sh password NAME    a new first password for somebody who can't sign in any more
  ./milaan.sh office "Ward 14" "Asha Rao" asha      a further office on this machine and its administrator
  ./milaan.sh remove           take Milaan off this machine

Choices are in .env and explained in docs/CONFIGURATION.md.
T
}

c=${1:-help}; [ $# -eq 0 ] || shift
A=(); for x in "$@"; do if [ "$x" = --yes ] || [ "$x" = -y ]; then YES=1; else A+=("$x"); fi; done; set -- ${A[@]+"${A[@]}"}
case $c in
  setup) setup "$@";; try) try_it "$@";;
  start) ready; step "Start"; start_all; echo "  $(url)";;
  stop) ready; dc stop; good "stopped. Everything is kept";;
  restart) ready; dc restart "$@"; start_all;;
  status) status;; open) ready; open_it;;
  logs) ready; dc logs --tail 200 -f "$@";;
  check) running; dc exec -T api python -m milaan.api check;;
  verify) running; step "Papers and history"; dc exec -T api python -m milaan.api verify | sed 's/^/  /'; step "Models"; models_tool /deploy/fetch.py /w --check | sed 's/^/  /';;
  measure) measure "$@";;
  password) running; [ -n "${1:-}" ] || die "Whose? ./milaan.sh password NAME"; w=$(dc exec -T api python -m milaan.api new-password "$1") || die "No new password was made."; printf 'First password for %s, shown once and to be changed at the first sign-in:\n%s\n' "$1" "$w";;
  office) running; office "$@";;
  backup) backup "$@";; restore) restore "$@";; nightly) nightly "$@";; update) update "$@";; _finish_update) finish_update "$@";;
  remove) ready; sure "Stop Milaan and take its programs off this machine? Bills, papers and backups stay." || exit 0; dc down --rmi local; good "gone. ./milaan.sh setup brings it back with everything in it"
    echo "  To delete the bills and papers too, for good: docker volume rm milaan_db milaan_data milaan_inbox milaan_caddy     and delete the folders weights and backups";;
  help|-h|--help) usage;; *) usage; die "There is no '$c'.";;
esac
