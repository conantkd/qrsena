# QRseña web app (and MCP server: run the image with `qrsena mcp`).
FROM python:3.12-slim

# Free fonts for the flyers: Liberation Sans (metric-compatible with Arial) and DejaVu Sans.
RUN apt-get update \
 && apt-get install -y --no-install-recommends fonts-liberation fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv

WORKDIR /src
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN uv pip install --system --no-cache . \
 && rm -rf /src

RUN useradd --create-home --uid 10001 qrsena
USER qrsena
WORKDIR /home/qrsena

ENV QRSENA_PUBLIC=1 \
    PYTHONUNBUFFERED=1
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=4)"

# Only the reverse proxy reaches this port, so its forwarded client address is trusted.
CMD ["uvicorn", "qrsena.web.app:app", "--host", "0.0.0.0", "--port", "8000", \
     "--proxy-headers", "--forwarded-allow-ips", "*", "--no-server-header", "--workers", "1"]
