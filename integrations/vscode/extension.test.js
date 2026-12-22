'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const {catalogPath, readFindings} = require('./extension');
test('resolve nested catalog but reject traversal or absolute settings', () => {
  const root = path.resolve('workspace');
  assert.equal(catalogPath(root, 'docs/cli-help.json'), path.join(root,'docs','cli-help.json'));
  for (const name of ['', '../outside.json', root, '.']) assert.throws(() => catalogPath(root, name));
});
test('read diagnostics from CLI exit 1 and handle malformed or failed output', () => {
  const finding = {line: 6, flag: '--no-parents', suggestion: '--parents=false'};
  assert.deepEqual(readFindings({code:1}, JSON.stringify({findings:[finding,{line:0}]}), ''), [finding]);
  assert.deepEqual(readFindings(null, '{"findings":[]}', ''), []);
  assert.throws(() => readFindings({code:2}, '', 'missing catalog'), /missing catalog/);
  assert.throws(() => readFindings(null, '{}', ''), /Invalid DocFlags output/);
});
