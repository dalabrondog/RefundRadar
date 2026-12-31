// Starts a separate emulator, proves export/import, then runs all checks. No demo reset.
import { spawn } from 'node:child_process';
import { mkdir, writeFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { tmpdir } from 'node:os';
const out = resolve('.tools/phase10/ci');
await mkdir(out, {recursive: true});
const config = resolve(out, 'firebase.json');
await writeFile(config, JSON.stringify({firestore: {rules: resolve('firestore.rules'), indexes: resolve('firestore.indexes.json')}, emulators: {
  firestore: {host: '127.0.0.1', port: 8180}, auth: {host: '127.0.0.1', port: 9199}, hub: {host: '127.0.0.1', port: 8440}, logging: {host: '127.0.0.1', port: 8450}, ui: {enabled: false}, singleProjectMode: true}}));
const python = process.env.REFUNDRADAR_PYTHON || (process.platform === 'win32' ? resolve('backend/.venv/Scripts/python.exe') : 'python');
// Hub locators are keyed by project in the OS temp directory. Isolate that
// directory too, otherwise Firebase can export a different running emulator.
const temp = resolve(tmpdir(), 'refundradar-phase10-' + Date.now());
await mkdir(temp, {recursive: true});
const snapshot = resolve(temp, 'export');
const env = {...process.env, TMP: temp, TEMP: temp, TMPDIR: temp, REFUNDRADAR_TEST_EMULATOR: '127.0.0.1:8180', REFUNDRADAR_TEST_AUTH_EMULATOR: '127.0.0.1:9199', CI: 'true'};
async function execute(stage) {
  const command = `"${python}" "${resolve('scripts/ci-phase10.py')}" ${stage}`;
  const args = [resolve('node_modules/firebase-tools/lib/bin/firebase.js'), '--project', 'demo-refundradar', '--config', config,
    'emulators:exec', '--only', 'firestore,auth', '--export-on-exit', snapshot];
  if (stage === 'verify') args.push('--import', snapshot);
  args.push(command);
  await new Promise((done, fail) => {
    // Keep Firebase's temporary export/rename outside OneDrive-synced folders.
    const child = spawn(process.execPath, args, {cwd: temp, env, stdio: 'inherit'});
    child.on('error', fail); child.on('exit', code => code === 0 ? done() : fail(new Error(`${stage} exited ${code}`)));
  });
}
await execute('seed');
if (!existsSync(resolve(snapshot, 'firebase-export-metadata.json'))) throw new Error('Export manifest missing');
await execute('verify');
