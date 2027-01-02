// Own only isolated, ephemeral test emulators. No cloud project/credentials.
import { spawn } from "node:child_process";
import { mkdtemp, mkdir, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { resolve, join } from "node:path";

const root = resolve(import.meta.dirname, "..");
const out = resolve(root, ".tools/container-verification");
await mkdir(out, { recursive: true });
const temporary = await mkdtemp(join(tmpdir(), "refundradar-container-"));
const config = resolve(out, "firebase.json");
await writeFile(config, JSON.stringify({ firestore: { rules: resolve(root, "firestore.rules"), indexes: resolve(root, "firestore.indexes.json") },
  emulators: { firestore: { host: "127.0.0.1", port: 8180 }, auth: { host: "127.0.0.1", port: 9199 },
    hub: { host: "127.0.0.1", port: 8440 }, logging: { host: "127.0.0.1", port: 8450 }, ui: { enabled: false } } }));
const env = { ...process.env, TMP: temporary, TEMP: temporary, TMPDIR: temporary,
  REFUNDRADAR_TEST_EMULATOR: "127.0.0.1:8180", REFUNDRADAR_TEST_AUTH_EMULATOR: "127.0.0.1:9199" };
const python = process.env.REFUNDRADAR_PYTHON || "python";
const command = `"${python}" "${resolve(root, "scripts/verify-container.py")}"`;
await new Promise((done, fail) => {
  const child = spawn(process.execPath, [resolve(root, "node_modules/firebase-tools/lib/bin/firebase.js"), "--project", "demo-refundradar",
    "--config", config, "emulators:exec", "--only", "firestore,auth", command], { cwd: temporary, env, stdio: "inherit" });
  child.on("error", fail);
  child.on("exit", code => code === 0 ? done() : fail(new Error(`Container verification exited ${code}`)));
});
