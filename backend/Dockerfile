# Official Python 3.14 maintenance image; manifest verified 2027-01-02.
FROM python:3.14.11-slim-trixie@sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
RUN apt-get update && apt-get upgrade -y --no-install-recommends \
    && apt-get install -y --no-install-recommends \
    tesseract-ocr tesseract-ocr-eng libgomp1 ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY backend/requirements-runtime.txt /tmp/requirements.txt
RUN python -m pip install --no-cache-dir -r /tmp/requirements.txt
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
# Installation tools are build-only: no request installs packages or models.
USER root
RUN python -m pip uninstall --yes pip \
    && rm -rf /usr/local/lib/python3.14/ensurepip /root/.cache
USER app
ENV HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
EXPOSE 8000
CMD ["python", "scripts/serve.py"]
