# The cloud server: the same code as the PC server, run in cloud mode on Postgres.
# Render builds this from render.yaml at the top of the repository.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    LIANGJIE_MODE=cloud \
    LIANGJIE_HOST=0.0.0.0

WORKDIR /srv
COPY pyproject.toml ./
COPY liangjie_server ./liangjie_server
RUN pip install ".[cloud]" && useradd --create-home liangjie
USER liangjie

# Render passes the port to listen on in $PORT.
EXPOSE 10000
CMD ["sh", "-c", "LIANGJIE_PORT=${PORT:-10000} exec python -m liangjie_server"]
