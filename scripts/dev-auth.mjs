// Opt-in authenticated development; leaves the normal 5173/8000 demo untouched.
import { spawn } from "node:child_process";
import { resolve } from "node:path";
const root = resolve(import.meta.dirname, "..");
const python = process.env.REFUNDRADAR_PYTHON || resolve(root, "backend/.venv", process.platform === "win32" ? "Scripts/python.exe" : "bin/python");
const api = spawn(python, [resolve(root, "backend/scripts/serve_auth.py")], { cwd: resolve(root, "backend"), stdio: "inherit" });
const frontend = spawn(process.execPath, [resolve(root, "frontend/node_modules/vite/bin/vite.js"), "--host", "127.0.0.1", "--port", "5174", "--strictPort", "--bypass-lock"], {
  cwd: resolve(root, "frontend"), stdio: "inherit", env: { ...process.env,
    VITE_AUTH_MODE: "emulator", VITE_API_BASE_URL: "http://127.0.0.1:8012/api/v1",
    VITE_FIREBASE_PROJECT_ID: "demo-refundradar", VITE_FIREBASE_AUTH_EMULATOR_URL: "http://127.0.0.1:9099",
  },
});
let stopping = false;
function stop(code = 0) { if (stopping) return; stopping = true; api.kill(); frontend.kill(); process.exitCode = code; }
api.on("error", () => stop(1)); frontend.on("error", () => stop(1));
api.on("exit", code => stop(code || 0)); frontend.on("exit", code => stop(code || 0));
process.on("SIGINT", () => stop()); process.on("SIGTERM", () => stop());
