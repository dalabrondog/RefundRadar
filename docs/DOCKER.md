# Optional local containers

## Current preparation status after Phase 12

The backend image now installs the runtime-only CPU lock and builds the pinned local embedding model/index during image construction. Docker remains unavailable: no container execution is claimed. The existing `rag-data` volume can mask newer image contents; refresh it with the explicit model-init operation when appropriate, without deleting Firestore data. Docker copies image contents into a newly created empty volume by default; existing volumes are retained. [Volume behavior](https://docs.docker.com/engine/storage/volumes/).

Local Compose's port 5174 conflicts with the opt-in authenticated Vite server. Stop that owned development instance or explicitly choose another Compose frontend port before running containers. No container was started and no running service was stopped for publication preparation. Cloud Run uses the separate hosted-mode template described in [HOSTING-READINESS.md](HOSTING-READINESS.md); local Compose is not a public deployment configuration. Earlier container instructions below retain their historical setup context.

Native Windows development remains the verified primary workflow. Docker CLI and Docker Desktop were absent during Phase 10. No installation was authorized or performed. The image references were checked against registry metadata and the configuration was inspected; **no image build, container startup, container persistence or container Checkout test has been executed locally**. Treat these files as reviewable packaging, not a verified deployment.

## Design

`compose.yaml` defines a private local Firestore emulator, one FastAPI worker and an unprivileged Nginx SPA. Browser/API/UI bindings are loopback-only: http://localhost:5174, http://localhost:8001/docs and http://localhost:4001. These ports avoid the native services. The `docker-demo` workspace and named volumes are separate from native `.emulator-data` and `workspaces/demo`.

The backend shares the emulator's network namespace. This lets the existing Python adapter retain its strict `127.0.0.1:8080` validation instead of introducing a production-host exception. Nginx proxies `/api` through that namespace and sets the upstream Host to localhost. Health dependencies order startup; health checks do not guarantee future availability. Compose requires a current Docker Compose v2 with dependency health conditions and `restart: true` support.

Images are pinned by digest. Python 3.14.3 installs the locked requirements and explicit CPU Torch 2.16.0+cpu; Linux CUDA packages are unnecessary. The emulator uses Node 24.14.1, a Temurin Java 25 runtime and the project's Firebase CLI 16.0.1. Tesseract plus English traineddata and libgomp are included. The frontend builds with Node and serves static files on unprivileged Nginx port 8080. Package repositories still need network access during builds. These are Linux amd64 images; ARM emulation is untested.

## Commands after Docker is installed by the owner

From repository root:

```powershell
docker version
docker compose config --quiet
docker compose build
docker compose up -d
docker compose ps
docker compose logs --tail 50
Invoke-RestMethod http://localhost:8001/api/v1/health
Invoke-RestMethod http://localhost:8001/api/v1/storage
```

Open http://localhost:5174 and confirm actual rendered pages and connectivity. To enable local retrieval, explicitly download the pinned public model once:

```powershell
docker compose --profile models run --rm model-init
```

No API key is needed for local RAG, OCR, simulation, regulations or public analytics. The default container stack disables Gemini and Razorpay and does not mount `.env`.

Optional private configuration is a **runtime-only read-only file mount**, not a Docker build argument or a Compose `env_file` containing secrets:

```powershell
# Only after privately configuring the existing backend/.env and confirming free/test usage:
$env:REFUNDRADAR_ENABLE_GEMINI = 'false'
$env:REFUNDRADAR_ENABLE_RAZORPAY = 'false'
docker compose -f compose.yaml -f compose.secrets.example.yaml config --quiet
docker compose -f compose.yaml -f compose.secrets.example.yaml up -d
```

Set the relevant enable switch to true only when intentionally using the approved unbilled Gemini project or Razorpay Test account. Fixed local database/CORS/OCR container settings override Windows paths from the mounted file. Never print the file or use `docker compose config` on a configuration that interpolates raw secrets. Test key IDs are public Checkout identifiers; private API/webhook secrets must remain backend-only.

## Persistence and shutdown

```powershell
docker compose stop
docker compose start
```

Allow the emulator its 90-second grace period to export to `/data/export`. On restart its manifest is required before importing existing nonempty data. Named volumes preserve completed exports. **The emulator is not crash-durable**: forced kills or power loss before export may lose changes. Do not use `down -v` unless intentionally deleting the isolated container volumes. Back up valuable native data with the root emulator scripts; these container commands neither import nor overwrite it.

The Nginx CSP is intentionally **report-only**, pending actual hosted Checkout verification in containers. It is not an enforced security boundary. This unauthenticated local prototype is not suitable for public hosting.

References: [Compose startup order](https://docs.docker.com/compose/how-tos/startup-order/), [Compose service reference](https://docs.docker.com/reference/compose-file/services/), [Firebase Emulator setup](https://firebase.google.com/docs/emulator-suite/install_and_configure).
