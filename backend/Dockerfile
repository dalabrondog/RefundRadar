# Linux x86-64 CPU image; registry digests inspected during Phase 10.
FROM python:3.14.3-slim-trixie@sha256:5e59aae31ff0e87511226be8e2b94d78c58f05216efda3b07dbbed938ec8583b
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    OMP_NUM_THREADS=2 TOKENIZERS_PARALLELISM=false
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr tesseract-ocr-eng libgomp1 ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY backend/requirements-runtime.txt /tmp/requirements.txt
# The Windows lock's base torch version accepts this explicit CPU local version.
# Install CPU first so Linux does not resolve the default CUDA distribution.
RUN python -m pip install --no-cache-dir 'torch==2.16.0+cpu' --index-url https://download.pytorch.org/whl/cpu \
    && python -m pip install --no-cache-dir -r /tmp/requirements.txt
RUN useradd --uid 10001 --create-home app
WORKDIR /app/backend
COPY --chown=app:app backend/app ./app
COPY --chown=app:app backend/scripts ./scripts
COPY --chown=app:app data/phonepe /app/data/phonepe
COPY --chown=app:app data/samples /app/data/samples
RUN mkdir -p /app/backend/.rag && chown app:app /app/backend/.rag
USER app
ENV REFUNDRADAR_TESSERACT_CMD=tesseract
# Explicit build-time pinned public download, never a runtime download.
RUN python scripts/build_rag.py --download-model
EXPOSE 8000
CMD ["python", "scripts/serve.py"]
