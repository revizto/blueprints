// Derive the claude.ai build of a Blueprint from its Cowork build with the repository's own port (port.mjs, Carbon
// profile: same connection standard, same anchors). Only the title and the no-connector sentence are yours.
//   node port_starter.mjs "<page title, HTML-escaped as in <title>>" <cowork.html> <out.html>
import fs from 'node:fs';
const [title, src, out] = process.argv.slice(2);
if (!title || !src || !out) { console.error('usage: port_starter.mjs "<title>" <cowork.html> <out.html>'); process.exit(2); }
globalThis.RVZ_PORT_TITLE = title;
globalThis.RVZ_PORT_NOMCP = 'Nothing is bundled; live figures need a connector.';
const m = await import('./port.mjs');
try { fs.writeFileSync(out, m.port('carbon', fs.readFileSync(src, 'utf8'))); }
catch (e) { if (e instanceof m.PortError) { console.error('PORT REFUSED: ' + e.message); process.exit(1); } throw e; }
