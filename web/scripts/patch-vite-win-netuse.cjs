/* eslint-disable no-console */
const fs = require('fs');
const path = require('path');

// Vite 8 on Windows calls `exec("net use")` to optimize realpath on first run.
// In some environments (corporate/campus machines, OneDrive policy), spawning `net` is blocked (EPERM),
// making `npm run dev` fail immediately. This patch disables that call.

const target = path.join(__dirname, '..', 'node_modules', 'vite', 'dist', 'node', 'chunks', 'node.js');
if (!fs.existsSync(target)) {
  console.log('[patch-vite] skip: vite not installed yet');
  process.exit(0);
}

const src = fs.readFileSync(target, 'utf8');
if (src.includes('Some locked-down Windows environments block running `net use`')) {
  console.log('[patch-vite] already patched');
  process.exit(0);
}

const needle = 'exec("net use", (error, stdout) => {';
const idx = src.indexOf(needle);
if (idx === -1) {
  console.log('[patch-vite] skip: pattern not found (vite version changed)');
  process.exit(0);
}

// Replace the whole exec(...) block by injecting an early fallback assignment.
// Keep it simple: we replace from `exec("net use"...` until the matching `});` at the same indentation.
const end = src.indexOf('\n}\nfunction ensureWatchedFile', idx);
if (end === -1) {
  console.log('[patch-vite] skip: end pattern not found');
  process.exit(0);
}

const before = src.slice(0, idx);
const after = src.slice(end);
const patch = `// Some locked-down Windows environments block running \`net use\` (spawn EPERM),\n\t// which prevents Vite from starting. Fallback to native realpath.\n\tsafeRealpathSync = fs.realpathSync.native;\n`;

const out = before + patch + after;
fs.writeFileSync(target, out, 'utf8');
console.log('[patch-vite] applied');

