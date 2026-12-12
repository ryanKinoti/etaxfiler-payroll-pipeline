# The payroll pipeline API, and (with a different command) the provided mock gateway (D-0007).
# Build: docker build -t payroll-pipeline .     Run everything: docker compose up --build

# ── Stage 1: install the locked dependencies, then the project, into /app/.venv ──
FROM python:3.13-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:0.13.7 /uv /bin/uv

# Use the image's Python; compile to bytecode for a faster start; copy files rather than link them.
ENV UV_PYTHON_DOWNLOADS=0 UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
WORKDIR /app

# Dependencies first, in their own layer: they change far less often than the code.
RUN --mount=type=cache,target=/root/.cache/uv \
	--mount=type=bind,source=uv.lock,target=uv.lock \
	--mount=type=bind,source=pyproject.toml,target=pyproject.toml \
	uv sync --locked --no-dev --no-install-project --no-editable

COPY pyproject.toml uv.lock ./
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
	uv sync --locked --no-dev --no-editable

# ── Stage 2: only the environment and the files the program reads at run time ──
FROM python:3.13-slim

RUN useradd --create-home --uid 10001 payroll && mkdir /data && chown payroll /data
WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
COPY config ./config
COPY data ./data
COPY tools ./tools

ENV PATH="/app/.venv/bin:$PATH" \
	PYTHONUNBUFFERED=1 \
	PAYROLL_DB_PATH=/data/payroll.db \
	API_HOST=0.0.0.0 \
	API_PORT=8000

USER payroll
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
	CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"]
CMD ["payroll", "serve"]
