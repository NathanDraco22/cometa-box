# Build directly from the backend directory:
#
#   docker build .
#
FROM python:3.13-slim-bookworm

RUN mkdir -p /home/server

WORKDIR /home/server

RUN pip install --no-cache-dir uv

COPY pyproject.toml ./pyproject.toml
COPY uv.lock ./uv.lock
COPY README.md ./README.md
COPY packages ./packages

RUN uv sync --frozen --no-dev

# Application code only; do not copy backend/.venv or caches from the host.
COPY app ./app

EXPOSE 8080

WORKDIR /home/server/app

CMD . ../.venv/bin/activate && fastapi run --host 0.0.0.0 --port 8080
