// Static checks only. These do not build or execute containers or GitHub jobs.
import assert from 'node:assert/strict';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import YAML from 'yaml';
import Ajv from 'ajv/dist/2020.js';
const text = await readFile('compose.yaml','utf8');
const compose = YAML.parse(text);
const overlay = YAML.parse(await readFile('compose.secrets.example.yaml','utf8'));
const ignored = (await readFile('.dockerignore','utf8')).split(/\r?\n/);
assert(['**/.env','**/.env.*','docker/private.env','.tools','.emulator-data','.emulator-backups'].every(rule=>ignored.includes(rule)));
const workflow = YAML.parse(await readFile('.github/workflows/ci.yml','utf8'));
const schemaURL='https://raw.githubusercontent.com/compose-spec/compose-spec/master/schema/compose-spec.json';
const response=await fetch(schemaURL);
assert(response.ok,'Official Compose schema download failed');
const schemaText=await response.text();
const validate=new Ajv({strict:false,validateFormats:false}).compile(JSON.parse(schemaText));
assert(validate(compose),JSON.stringify(validate.errors));
assert(validate(overlay),JSON.stringify(validate.errors));
assert.equal(compose.services.backend.network_mode,'service:firestore');
assert.equal(compose.services.backend.environment.REFUNDRADAR_FIRESTORE_PROJECT,'demo-refundradar');
assert(Object.values(compose.services).flatMap(s=>s.ports||[]).every(p=>p.startsWith('127.0.0.1:')));
assert.equal(compose.services.backend.environment.REFUNDRADAR_GEMINI_ENABLED,'false');
assert.equal(compose.services.backend.environment.REFUNDRADAR_RAZORPAY_ENABLED,'false');
assert.equal(overlay.services.backend.volumes[0].read_only,true);
assert(!/env_file:|build:\s*\n\s*args:/.test(text));
for(const file of ['backend/Dockerfile','frontend/Dockerfile','docker/firestore.Dockerfile']) {
  const content=await readFile(file,'utf8');
  for(const line of content.split('\n').filter(l=>l.startsWith('FROM '))) assert(/@sha256:[a-f0-9]{64}/.test(line));
  assert(!/COPY\s+\.\s|COPY.*\.env|ARG.*(?:SECRET|KEY)/i.test(content));
  assert(content.includes('USER '));
}
assert.equal(workflow.permissions.contents,'read');
assert(!/\$\{\{\s*secrets\./.test(JSON.stringify(workflow)));
for(const step of workflow.jobs.verify.steps) if(step.uses) assert(/@[a-f0-9]{40}$/.test(step.uses));
assert.equal(workflow.jobs.verify.steps[0].with['persist-credentials'],false);
const report={static_schema_passed:true,schema_url:schemaURL,schema_sha256:createHash('sha256').update(schemaText).digest('hex'),
  loopback_bindings:true,digest_pinned_images:true,non_root_services:true,pinned_actions:true,
  docker_build_executed:false,containers_executed:false,remote_ci_executed:false};
await mkdir('.tools/phase10',{recursive:true});
await writeFile('.tools/phase10/packaging.json',JSON.stringify(report,null,2));
console.log(JSON.stringify(report));
