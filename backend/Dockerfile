# Official Python 3.14 maintenance image; manifest verified 2027-01-02.
FROM python:3.14.11-slim-trixie@sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0 AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
FROM base AS tesseract-build
RUN apt-get update && apt-get upgrade -y --no-install-recommends \
    && apt-get install -y --no-install-recommends \
    cmake g++ make pkg-config libleptonica-dev libarchive-dev libcurl4-openssl-dev
# Upstream security fixes are newer than trixie's 5.5.0 package. Never fetch at runtime.
RUN python -c "import urllib.request,hashlib; data=urllib.request.urlopen('https://github.com/tesseract-ocr/tesseract/archive/refs/tags/5.5.7.tar.gz', timeout=90).read(); assert hashlib.sha256(data).hexdigest() == '0894a9a2082a6053a765843bf99802536e3640c8cc859711ae5d4c51bc0b821e'; open('/tmp/tesseract.tar.gz','wb').write(data)" \
    && mkdir /tmp/tesseract-src \
    && tar -xzf /tmp/tesseract.tar.gz -C /tmp/tesseract-src --strip-components=1 \
    && cmake -S /tmp/tesseract-src -B /tmp/tesseract-build \
       -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/opt/tesseract \
       -DBUILD_SHARED_LIBS=ON -DBUILD_TRAINING_TOOLS=OFF -DBUILD_TESTS=OFF \
       -DENABLE_NATIVE=OFF -DOPENMP_BUILD=ON \
    && cmake --build /tmp/tesseract-build --parallel 2 \
    && cmake --install /tmp/tesseract-build --strip \
    && rm -rf /opt/tesseract/include /opt/tesseract/lib/pkgconfig /opt/tesseract/lib/cmake

FROM base AS runtime
RUN apt-get update && apt-get upgrade -y --no-install-recommends \
    && apt-get install -y --no-install-recommends \
    tesseract-ocr-eng libleptonica6 libarchive13t64 libcurl4t64 libgomp1 ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY --from=tesseract-build /opt/tesseract /opt/tesseract
COPY security/tesseract-component.json /opt/tesseract/source-component.json
RUN echo /opt/tesseract/lib > /etc/ld.so.conf.d/refundradar-tesseract.conf \
    && ldconfig \
    && ln -s /opt/tesseract/bin/tesseract /usr/local/bin/tesseract \
    && cp -a /opt/tesseract/share/tessdata/. /usr/share/tesseract-ocr/5/tessdata/
ENV TESSDATA_PREFIX=/usr/share/tesseract-ocr/5/tessdata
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
