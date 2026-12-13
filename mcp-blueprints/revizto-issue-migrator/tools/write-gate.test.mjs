#!/usr/bin/env node
// The Issue Migrator's write boundary, run from both SHIPPED files against a stub bridge, check by check.
//   node tools/write-gate.test.mjs
// The probe and its bypasses live in tools/write-boundary.mjs, which tools/verify.mjs also runs as its write-guard
// gates, so the repository gate and this listing can never test two different things.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { checkBuild, bypassesTurnRed } from './write-boundary.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const ASSETS = path.join(ROOT, 'skills/project-intelligence-issue-migrator/assets');
let fails = 0;
for (const f of ['issue-migrator.html', 'issue-migrator-claudeai.html']) {
  const r = await checkBuild(fs.readFileSync(path.join(ASSETS, f), 'utf8'));
  r.checks.forEach(([p, m]) => { console.log((p ? '  PASS  ' : '  FAIL  ') + f + ' · ' + m); if (!p) fails++; });
  if (!r.ok) continue;
  for (const [p, m] of await bypassesTurnRed(r.code)) { console.log((p ? '  PASS  ' : '  FAIL  ') + f + ' · self-test: ' + m); if (!p) fails++; }
}
console.log(fails ? '\nWRITE GATE: FAIL (' + fails + ')' : '\nWRITE GATE: PASS');
process.exit(fails ? 1 : 0);
