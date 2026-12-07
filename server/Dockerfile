# The cloud server: the same code as the PC server, run in cloud mode on Postgres,
# plus the phone app built from app/ and served from the same address.
# Build from the top of the repository: docker build -f server/Dockerfile .
# Render builds this from render.yaml.

FROM node:22-slim AS web
WORKDIR /app
COPY app/package.json app/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY app/ ./
RUN npm run build:web

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    LIANGJIE_MODE=cloud \
    LIANGJIE_HOST=0.0.0.0 \
    LIANGJIE_WEB_DIR=/srv/web

WORKDIR /srv
COPY server/pyproject.toml ./
COPY server/liangjie_server ./liangjie_server
RUN pip install ".[cloud]" && useradd --create-home liangjie
COPY --from=web /app/dist-web ./web
USER liangjie

# Render passes the port to listen on in $PORT.
EXPOSE 10000
CMD ["sh", "-c", "LIANGJIE_PORT=${PORT:-10000} exec python -m liangjie_server"]
