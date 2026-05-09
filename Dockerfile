# Builder stage: install uv and project dependencies
FROM python:3.12-slim AS builder

WORKDIR /app

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Copy dependency files first for layer caching
COPY pyproject.toml uv.lock ./

# Install dependencies into /app/.venv (no editable install yet)
RUN uv sync --frozen --no-install-project

# Copy source and install project
COPY src/ ./src/
RUN uv sync --frozen

# Runtime stage: slim image with the installed venv
FROM python:3.12-slim AS runtime

WORKDIR /app

# Copy uv binary for runtime use (running commands via uv run)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Copy venv and source from builder
COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/src /app/src
COPY --from=builder /app/pyproject.toml /app/uv.lock ./

# Ensure the venv is used
ENV PATH="/app/.venv/bin:$PATH"
ENV UV_PROJECT_ENVIRONMENT="/app/.venv"

CMD ["bash"]
