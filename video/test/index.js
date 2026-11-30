// Entry point for `node --test video/test`. Node resolves a folder argument to its index.js,
// so this file loads both video test suites and the folder form runs the same tests as the glob.
import('./script-lint.test.mjs');
import('./record-scene.test.mjs');
