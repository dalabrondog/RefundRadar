// Separate locator directory prevents interference with normal Firestore backups.
import { spawn } from "node:child_process";
import { mkdir } from "node:fs/promises";
import { resolve } from "node:path";
import { tmpdir } from "node:os";
const root = resolve(import.meta.dirname, "..");
const temp = resolve(tmpdir(), "refundradar-auth-emulator");
await mkdir(temp, { recursive: true });
const child = spawn(process.execPath, [resolve(root,"node_modules/firebase-tools/lib/bin/firebase.js"), "emulators:start", "--only", "auth", "--project", "demo-refundradar", "--config", resolve(root,"firebase.auth.json")], {
  cwd: root, stdio: "inherit", env: { ...process.env, TMP: temp, TEMP: temp, TMPDIR: temp },
});
child.on("exit", code => { process.exitCode = code ?? 1; });
process.on("SIGINT", () => {});
