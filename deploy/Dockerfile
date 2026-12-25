# Two images from one file:  docker build -f deploy/Dockerfile --target api -t milaan-api .   (run in milaan/)
FROM node:24-slim AS screens
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
RUN npm run build

FROM python:3.13-slim AS api
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never PYTHONPATH=/app PYTHONUNBUFFERED=1 PATH=/app/.venv/bin:$PATH
COPY pyproject.toml uv.lock VERSION ./
RUN uv sync --frozen --no-dev --extra s3 --extra engine --no-install-project
COPY milaan/ milaan/
COPY deploy/releases/ deploy/releases/
COPY samples/ samples/
COPY results/quality.json results/quality.json
COPY demo/papers/ demo/papers/
RUN useradd --uid 10001 --no-create-home milaan && mkdir -p /data /inbox && chmod 1777 /data /inbox && chown milaan /data /inbox
USER 10001
VOLUME /data
ENV MILAAN_DATA_DIR=/data MILAAN_SEAL_FILE=/data/seals.jsonl
HEALTHCHECK --interval=15s --timeout=4s --start-period=30s CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/api/health', timeout=3)"]
ENTRYPOINT ["python", "-m", "milaan.api"]
CMD ["serve", "--host", "0.0.0.0"]

FROM caddy:2.10-alpine AS web
COPY deploy/Caddyfile /etc/caddy/Caddyfile
COPY --from=screens /web/dist /srv
