# Build from the backend directory after syncing local path dependencies:
#
#   ./scripts/sync_vendor_packages.ps1
#   docker build .
#
FROM python:3.13-slim-bookworm

RUN mkdir -p /home/server /home/packages/python /home/okf-style-imp/packages/python

WORKDIR /home/server

RUN pip install --no-cache-dir uv

# backend/pyproject.toml declares these editable path dependencies:
#   ../packages/python/appointment_business
#   ../okf-style-imp/packages/python/onion-auth
# Resolved from /home/server they point to /home/packages/... and
# /home/okf-style-imp/..., so the monorepo layout is mirrored under /home.
COPY pyproject.toml ./pyproject.toml
COPY uv.lock ./uv.lock
COPY README.md ./README.md
COPY vendor/packages/python/appointment_business /home/packages/python/appointment_business
COPY vendor/okf-style-imp/packages/python/onion-auth /home/okf-style-imp/packages/python/onion-auth

RUN uv sync --frozen --no-dev

# Application code only; do not copy backend/.venv or caches from the host.
COPY app ./app

EXPOSE 8080

WORKDIR /home/server/app

CMD . ../.venv/bin/activate && fastapi run --host 0.0.0.0 --port 8080
