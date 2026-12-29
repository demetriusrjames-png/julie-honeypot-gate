process.env.JULIE_ALLOWLIST = 'base:0x833589fcd6edb6e08f4c7c32d4f71b54bda02913';
const { checkPreSwap, normalizeAddress } = require('../index');
const assert = require('assert');
(async () => {
  const res1 = await checkPreSwap('base', '0x833589fcd6edb6e08f4c7c32d4f71b54bda02913');
  assert.strictEqual(res1.action, 'PROCEED');
  assert.strictEqual(res1.verdict, 'ALLOWLISTED');
  const res2 = await checkPreSwap('base', 'bad_addr');
  assert.strictEqual(res2.action, 'BLOCK');
  assert.strictEqual(res2.verdict, 'INVALID_ADDRESS');
  assert.strictEqual(normalizeAddress('0x0000000000000000000000000000000000000001'),
                     '0x0000000000000000000000000000000000000001');
  console.log('All Node.js unit tests PASSED (no network).');
})().catch((e) => { console.error(e); process.exit(1); });
