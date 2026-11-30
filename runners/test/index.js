// Lets `node --test runners/test` run this folder: node resolves the folder to this file, and this file
// loads every *.test.mjs beside it in sorted order. A glob such as runners/test/*.test.mjs skips this file.
const fs = require('node:fs');
const path = require('node:path');

for (const name of fs.readdirSync(__dirname).filter(n => n.endsWith('.test.mjs')).sort()) {
  require(path.join(__dirname, name));
}
