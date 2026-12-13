// node comfy-node/tools/write-service-json.mjs [--staging]
// Writes comfy-node/weekend_studio/service.json — where the node finds Weekend Studio — from the
// app's own env (apps/weekend/.env), so the values have one home. The publishable key is the same
// public key every app bundle ships; nothing secret goes in this file.
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../../', import.meta.url));
const env = Object.fromEntries(readFileSync(`${root}apps/weekend/.env`, 'utf8').split('\n')
  .map((l) => l.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$/)).filter(Boolean).map((m) => [m[1], m[2].replace(/^["']|["']$/g, '')]));
const url = env.VITE_SUPABASE_URL, key = env.VITE_SUPABASE_ANON_KEY;
if (!url || !key) throw new Error('VITE_SUPABASE_URL / VITE_SUPABASE_ANON_KEY missing from apps/weekend/.env');
if (!/^sb_publishable_/.test(key)) throw new Error('expected a publishable key (sb_publishable_…), never a secret one');
const staging = process.argv.includes('--staging');
// `publicAnonKey` (0.3.0; was `apiKey`): the name says what it is, for the Registry's reviewers and
// secret scanners — Supabase's public project key, not a credential.
const out = {
  functionsUrl: `${url.replace(/\/$/, '')}/functions/v1`,
  publicAnonKey: key,
  _publicAnonKey: "Supabase's public project key, the same one the Weekend Studio website ships. Not a secret: every call is authorized by a one-time pairing secret or this machine's own token.",
  appUrl: staging ? 'https://studio.weekendindustries.dev' : 'https://weekendstudio.app',
  // The relay (one for staging and production): "Use without an account" from an iPad or Safari (0.5.0).
  hubUrl: 'wss://comfy.weekendindustries.app',
};
writeFileSync(fileURLToPath(new URL('../weekend_studio/service.json', import.meta.url)), JSON.stringify(out, null, 2) + '\n');
console.log('wrote weekend_studio/service.json →', out.functionsUrl);
