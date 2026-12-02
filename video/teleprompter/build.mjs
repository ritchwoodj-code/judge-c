#!/usr/bin/env node
// Builds the teleprompter strip, the default prompter that record-scene.ps1 opens at index.html#scene-NN.
//
// Usage: node video/teleprompter/build.mjs [--scripts <dir>] [--out-dir <dir>]
//
// The build reads every scene-NN.md in the scripts folder (default video/script), skipping
// *.v18nov.md backups and other files. It keeps only the SAY cell of each `| SAY | SHOW | SOURCE |`
// row, in file order, shows an escaped \| as |, and fills template.html with one <section id="scene-NN"> per scene.
// The page embeds its text and both fonts, so it runs from file:// with no fetch and no network.
//
// The page holds the script text, so it never lands in the repo. The build writes index.html into
// --out-dir, or into a fresh os.tmpdir()/judge-c-prompter-<random> folder, and refuses any folder
// inside the repo. It prints counts and the output path only, never script text. record-scene.ps1
// deletes the folder when the take ends.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { tableRows } from '../script-lint.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, '..', '..');
const FONTS = path.join(HERE, '..', 'fonts');
const SCENE_FILE = /^scene-(\d{2})\.md$/i;
const TITLE = /^#\s+Scene\s+\d+\s*:\s*(.+?)\s*$/im;

// Every scene in the folder as { id, title, lines }, sorted by scene number.
export function extract(scriptDir) {
  return fs.readdirSync(scriptDir)
    .map(name => ({ name, m: name.match(SCENE_FILE) }))
    .filter(f => f.m)
    .sort((a, b) => a.m[1].localeCompare(b.m[1]))
    .map(({ name, m }) => {
      const text = fs.readFileSync(path.join(scriptDir, name), 'utf8');
      const t = text.match(TITLE);
      return {
        id: m[1],
        title: t ? t[1] : `Scene ${m[1]}`,
        lines: tableRows(text).map(r => r.say.replace(/\\\|/g, '|')).filter(Boolean),
      };
    });
}

const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const font = name => fs.readFileSync(path.join(FONTS, name)).toString('base64');

// The full prompter page for the given scenes.
export function render(scenes) {
  const options = scenes.map(s => `<option value="${s.id}">${s.id} ${esc(s.title)}</option>`).join('\n        ');
  const sections = scenes.map(s => [
    `    <section class="scene" id="scene-${s.id}">`,
    ...s.lines.map(l => `      <p class="line">${esc(l)}</p>`),
    '    </section>',
  ].join('\n')).join('\n');
  const fill = {
    OPTIONS: options,
    SECTIONS: sections,
    FONT_BRICOLAGE: font('BricolageGrotesque.ttf'),
    FONT_DMSANS: font('DMSans.ttf'),
  };
  return fs.readFileSync(path.join(HERE, 'template.html'), 'utf8').replace(/%%([A-Z_]+)%%/g, (m, k) => fill[k] ?? m);
}

function arg(name) {
  const i = process.argv.indexOf(name);
  return i > 0 ? process.argv[i + 1] : undefined;
}

function insideRepo(dir) {
  const rel = path.relative(REPO, path.resolve(dir));
  const outside = rel === '..' || rel.startsWith('..' + path.sep) || path.isAbsolute(rel);
  return !outside;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const scripts = arg('--scripts') || path.join(HERE, '..', 'script');
  const given = arg('--out-dir');
  // The default folder goes under the OS temp dir, so check that base too before making anything.
  const base = given || os.tmpdir();
  if (insideRepo(base)) {
    process.stderr.write(`teleprompter build: refusing ${base}, it is inside the repo\n`);
    process.exit(2);
  }
  const scenes = extract(scripts);
  if (!scenes.length) {
    process.stderr.write(`teleprompter build: no scene-NN.md files in ${scripts}\n`);
    process.exit(2);
  }
  const outDir = given || fs.mkdtempSync(path.join(base, 'judge-c-prompter-'));
  fs.mkdirSync(outDir, { recursive: true });
  const out = path.join(outDir, 'index.html');
  fs.writeFileSync(out, render(scenes));
  const count = scenes.reduce((n, s) => n + s.lines.length, 0);
  process.stdout.write(`teleprompter build: ${scenes.length} scenes, ${count} lines -> ${out}\n`);
}
