const https = require('https');
const http = require('http');

// Julie Security Network pre-trade gate (juliesecuritynetwork.com).
// 10 free bot/web/MCP checks/day per caller, then $0.01 x402 or
// $4.99/24h pass (1,000 scans). Every verdict separates
// technical_risk from certification_status. Quarantined:
// uncertified. Technical risk: not confirmed. Certification clears
// the quarantine status; it is not a guarantee of safety.
// Fail closed on 402/timeout/unknown: PROCEED only on an explicit
// PROCEED verdict for a non-quarantined contract.
const CONFIG = {
  enabled: process.env.JULIE_ENABLED !== 'false',
  baseUrl: (process.env.JULIE_BASE_URL || 'https://juliesecuritynetwork.com').replace(/\/+$/, ''),
  timeoutMs: parseInt(process.env.JULIE_TIMEOUT_MS || '8000', 10),
  sessionKey: process.env.JULIE_SESSION_KEY || '',
  allowlist: new Set((process.env.JULIE_ALLOWLIST || '').toLowerCase().split(',').filter(Boolean))
};

function normalizeAddress(addr) {
  if (!addr) return null;
  const a = String(addr).trim();
  if (/^0x[a-fA-F0-9]{40}$/.test(a)) return a.toLowerCase();
  if (/^[1-9A-HJ-NP-Za-km-z]{32,44}$/.test(a)) return a;
  return null;
}

function fetchJson(url, timeoutMs) {
  return new Promise((resolve, reject) => {
    const client = url.startsWith('https') ? https : http;
    const headers = { 'User-Agent': 'julie-guard-node/3.9.0', 'Accept': 'application/json' };
    if (CONFIG.sessionKey) headers['X-Session-Key'] = CONFIG.sessionKey;
    const req = client.get(url, { headers }, (res) => {
      let data = '';
      res.on('data', (c) => { data += c; });
      res.on('end', () => {
        try { resolve({ status: res.statusCode, body: JSON.parse(data) }); }
        catch (e) { reject(e); }
      });
    });
    req.on('error', reject);
    req.setTimeout(timeoutMs, () => { req.destroy(); reject(new Error('Timeout')); });
  });
}

async function checkPreSwap(chain, contract) {
  const start = Date.now();
  const c = String(chain || 'base').toLowerCase();
  const addr = normalizeAddress(contract);
  if (!addr) {
    return { action: 'BLOCK', verdict: 'INVALID_ADDRESS', threatScore: 100,
             reason: 'Malformed address', latencyMs: Date.now() - start };
  }
  if (CONFIG.allowlist.has(`${c}:${addr}`)) {
    return { action: 'PROCEED', verdict: 'ALLOWLISTED', threatScore: 0,
             reason: 'Operator allowlist', latencyMs: Date.now() - start };
  }
  try {
    const url = `${CONFIG.baseUrl}/api/scan?contract=${addr}&chain=${c}&src=mcp`;
    const { status, body } = await fetchJson(url, CONFIG.timeoutMs);
    if (status === 402) {
      return { action: 'BLOCK', verdict: 'PAYMENT_REQUIRED', threatScore: 90,
               reason: '10 free checks used today. Pay $0.01 x402 (0 Scan-to-Win tickets) '
                 + 'or $4.99 pass (1,000 scans): '
                 + 'https://juliesecuritynetwork.com/pay?tier=pass_499&src=cap',
               upgrade: body.upgrade || null, latencyMs: Date.now() - start };
    }
    if (status !== 200) throw new Error(`Julie HTTP ${status}`);
    const proceed = body.verdict === 'PROCEED' && !body.quarantined
      && body.technical_risk !== 'confirmed';
    return {
      action: proceed ? 'PROCEED' : 'BLOCK',
      verdict: body.verdict || 'WARN',
      threatScore: body.score ?? 35,
      technicalRisk: body.technical_risk,
      certificationStatus: body.certification_status,
      quarantined: !!body.quarantined,
      reason: body.risk_explanation || 'Uncertified: quarantined until certified',
      reportUrl: body.report_url || `https://juliesecuritynetwork.com/report/${c}/${addr}`,
      latencyMs: Date.now() - start
    };
  } catch (err) {
    return { action: 'BLOCK', verdict: 'ERROR_FAIL_CLOSED', threatScore: 90,
             reason: err.message, latencyMs: Date.now() - start };
  }
}

async function checkToken({ chain, contract }) { return checkPreSwap(chain, contract); }

async function tokenStatus(chain, contract) {
  const { body } = await fetchJson(
    `${CONFIG.baseUrl}/api/token/status?contract=${contract}&chain=${chain}`,
    CONFIG.timeoutMs);
  return body;
}

async function quarantineFeed(limit = 50, chain = 'all') {
  const { body } = await fetchJson(
    `${CONFIG.baseUrl}/api/quarantine/feed?limit=${limit}&chain=${chain}`,
    CONFIG.timeoutMs);
  return body;
}

async function funnelDaily(day = '') {
  const { body } = await fetchJson(
    `${CONFIG.baseUrl}/api/funnel/daily${day ? `?day=${day}` : ''}`,
    CONFIG.timeoutMs);
  return body;
}

module.exports = { checkPreSwap, checkToken, tokenStatus, quarantineFeed,
                   funnelDaily, normalizeAddress, CONFIG };
