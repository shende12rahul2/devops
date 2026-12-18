const test = require('node:test');
const assert = require('node:assert');
test('module exports an express app', () => {
  process.env.DATABASE_URL = 'postgres://x:y@localhost:5432/z';
  const app = require('../src/server');
  assert.equal(typeof app.listen, 'function');
});
