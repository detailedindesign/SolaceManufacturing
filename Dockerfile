FROM python:3.12-slim AS builder

WORKDIR /build

COPY pyproject.toml README.md LICENSE ./
COPY src/ src/
COPY data/ data/

RUN pip install --no-cache-dir build && \
    python -m build --wheel --outdir /build/dist

FROM python:3.12-slim AS runtime

WORKDIR /app

RUN groupadd --gid 1000 solace && \
    useradd --uid 1000 --gid solace --shell /bin/bash --create-home solace

COPY --from=builder /build/dist/*.whl /tmp/
COPY data/ data/

RUN pip install --no-cache-dir /tmp/*.whl[dashboard,monitoring,postgres] && \
    rm -rf /tmp/*.whl

RUN mkdir -p /app/data/db && chown -R solace:solace /app

USER solace

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python -c "import httpx; httpx.get('http://localhost:8000/health')" || exit 1

CMD ["solace", "dashboard", "--host", "0.0.0.0", "--port", "8000"]
