import { cp, mkdir, rm } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { copyKit } from '../../cloudflare/build.js';

const here = fileURLToPath(new URL('.', import.meta.url));
const dist = `${here}dist`;

await rm(dist, { recursive: true, force: true });
await mkdir(`${dist}/_pages/voices`, { recursive: true });
await cp(`${here}pages/index.html`, `${dist}/voices/index.html`);
await cp(`${here}pages/voices.css`, `${dist}/voices/voices.css`);
for (const page of ['host', 'play']) await cp(`${here}pages/${page}.html`, `${dist}/_pages/voices/${page}.html`);
await copyKit(`${dist}/voices`); // 3Dは使わない
