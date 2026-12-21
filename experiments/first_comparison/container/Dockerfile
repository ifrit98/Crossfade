# Linux amd64 child manifests for CPython 3.14.3 and uv 0.13.5.
FROM docker.io/library/python:3.14.3-slim-bookworm@sha256:c6f0b5b3a167963de3cc7cd97fe1a5d07105c8d27f47507ab31d648b533b05c7 AS python
FROM ghcr.io/astral-sh/uv:0.13.5@sha256:a12ede1e6dc90d3b3e600d0901731e71f0ab0f4d72683ea097b76c19c43cc8df AS uv

FROM python AS dependencies
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 UV_LINK_MODE=copy
COPY --from=uv /uv /bin/uv
COPY .python-version pyproject.toml uv.lock ./
# The dev extra supplies pip for W0's pip freeze. Run the project directly from source.
RUN uv sync --locked --no-install-project --no-build --no-python-downloads --extra dev \
    && .venv/bin/python -m pip check \
    && test -z "$(find .venv -name '*.pyc' -print -quit)"

FROM python
WORKDIR /app
COPY --from=dependencies /app/.venv /app/.venv
COPY . .
ARG EVALUATION_SHA256
RUN printf '%s\n' "$EVALUATION_SHA256" > /app/experiments/first_comparison/container/evaluation-sha256.json
ARG REVISION
LABEL org.opencontainers.image.revision=${REVISION}
ENV PATH="/app/.venv/bin:${PATH}" PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 \
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HOME=/tmp
USER 65532:65532
ENTRYPOINT ["/app/.venv/bin/python", "-m"]
