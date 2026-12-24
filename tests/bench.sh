#!/bin/bash
# Every test of the product on a Linux machine. Called by infra/test. Sets up Node and a browser the first time.
cd "$(dirname "$0")/.." || exit 1; export PATH=$HOME/.local/bin:$HOME/work/node/bin:$PATH LD_LIBRARY_PATH= BROWSER_CHANNEL=chromium; N=v24.22.1; bad=0
if [ ! -x ~/work/node/bin/node ]; then mkdir -p ~/work/node && curl -fsSL https://nodejs.org/dist/$N/node-$N-linux-x64.tar.xz | tar -xJ -C ~/work/node --strip-components 1; fi
web() { cd web; cmp -s package-lock.json node_modules/.lock 2>/dev/null || { npm ci --no-audit --no-fund >/dev/null && cp package-lock.json node_modules/.lock; }; [ -d ~/.cache/ms-playwright ] || npx playwright install --with-deps chromium >/dev/null 2>&1; cd ..; }
for t in ${@:-all}; do
  case $t in
    rules|all) echo "== rules"; TAIL=4 sh tests/rules/run.sh || bad=1;;& 
    solve|all) echo "== solver"; ~/work/venv/bin/python tests/solve/run.py 2>&1 | tail -4 || bad=1;;&
    reader|all) echo "== reader"; uv run -q pytest tests/reader tests/search -q -n 4 2>&1 | tail -${TAIL:-15} || bad=1;;&
    server|all) echo "== server and join"; uv run -q pytest tests/server tests/test_join.py -q -n 6 2>&1 | grep -v Warn | tail -${TAIL:-25} || bad=1;;&
    web|all) echo "== screens"; web; (cd web && npm run -s check && npx playwright test 2>&1 | grep -v "^  -" | tail -${TAIL:-25}) || bad=1;;&
    shots) web; (cd web && SHOTS=1 npx playwright test tests/shots.spec.ts 2>&1 | tail -5) || bad=1;;&
    real|all) echo "== screens on the real server (stand-in reader)"; web; F=$(mktemp -d); uv run -q milaan demo-files $F; MILAAN_ENGINE=fake MILAAN_DATA_DIR=$F/data uv run -q milaan demo --port 8123 >$F/log 2>&1 & sleep 9
      (cd web && DEMO_FILES=$F/construction MILAAN_API=http://127.0.0.1:8123 npx playwright test -c playwright.real.config.ts server 2>&1 | grep -v "npm notice\|WebServer" | tail -${TAIL:-25}); pkill -f "milaan demo --port 8123";;
  esac
done; exit $bad
