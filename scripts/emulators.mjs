import { spawn } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const [mode = "start", source] = process.argv.slice(2);
const args = ["--project", "demo-refundradar"];
if (mode === "backup") {
  const stamp = new Date().toISOString().replaceAll(":", "-").replaceAll(".", "-");
  const target = resolve(root, ".emulator-backups", stamp);
  // Supported Promise API lets Windows handles drain naturally; the CLI binary's
  // forced exit can otherwise assert in libuv after a successful export.
  const { default: firebase } = await import("firebase-tools");
  await firebase.emulators.export(target, { project: "demo-refundradar", only: "firestore", cwd: root, nonInteractive: true });
  const manifest = JSON.parse(readFileSync(resolve(target, "firebase-export-metadata.json"), "utf8"));
  if (!manifest.firestore || !existsSync(resolve(target, manifest.firestore.metadata_file))) throw new Error("Firestore export metadata missing. Do not rely on this backup.");
  console.log(`Verified backup metadata: ${target}`);
  process.exitCode = 0;
} else if (mode === "start" || mode === "restore") {
  const input = resolve(root, mode === "restore" ? source || "missing-backup" : ".emulator-data");
  const manifest = existsSync(resolve(input, "firebase-export-metadata.json"));
  if (mode === "restore" && !manifest) throw new Error("Provide an existing Firebase export directory. Nothing was changed.");
  if (mode === "start" && existsSync(input) && !manifest) throw new Error("The saved emulator directory has no export manifest. Inspect or restore a valid backup; refusing to start empty.");
  args.push("emulators:start", "--only", "firestore", "--export-on-exit", resolve(root, ".emulator-data"));
  if (manifest) args.push("--import", input);
} else throw new Error("Use start, backup or restore <export-directory>.");
if (mode !== "backup") {
const child = spawn(process.execPath, [resolve(root, "node_modules/firebase-tools/lib/bin/firebase.js"), ...args], { cwd: root, stdio: "inherit" });
child.on("exit", (code) => { process.exitCode = code ?? 1; });
// Firebase receives the terminal signal too and performs export-on-exit.
process.on("SIGINT", () => {});
}
