import { generateKeyPairSync, randomBytes, scrypt, timingSafeEqual } from 'node:crypto';
import { readFileSync, statSync } from 'node:fs';
import { createServer } from 'node:https';
import { pathToFileURL } from 'node:url';
import { promisify } from 'node:util';
import { Provider } from 'oidc-provider';

const derive = promisify(scrypt);
const interactionPath = /^\/interaction\/([A-Za-z0-9_-]{10,128})$/;
const scopeID = /^[A-Za-z0-9_-]{1,128}$/;
const secretFormat = /^[A-Za-z0-9_-]{43}$/;

function loopbackOrigin(value) {
  const parsed = new URL(value);
  if (parsed.origin !== value || parsed.protocol !== 'https:' || parsed.hostname !== '127.0.0.1' ||
      Number(parsed.port) < 1024 || Number(parsed.port) > 65535) {
    throw new Error('Expected a canonical 127.0.0.1 HTTPS origin with an explicit unprivileged port');
  }
  return parsed;
}

function readPrivate(path) {
  const stat = statSync(path);
  if (!stat.isFile() || (stat.mode & 0o077) !== 0 || stat.size > 64 * 1024) {
    throw new Error('Secret files must be private regular files');
  }
  return readFileSync(path);
}

function readAccount(path, username) {
  const account = JSON.parse(readPrivate(path));
  if (account.username !== username || account.subject !== username ||
      !/^[a-f0-9]{32}$/.test(account.salt ?? '') || !/^[a-f0-9]{64}$/.test(account.digest ?? '')) {
    throw new Error('Expected valid pre-provisioned local account');
  }
  return account;
}

export function loadConfig(env = process.env) {
  if (env.IDENTITY_ENVIRONMENT_REF !== 'local-managed') throw new Error('Only local-managed is accepted');
  const issuer = loopbackOrigin(env.LOCAL_OIDC_ISSUER);
  const identity = loopbackOrigin(env.IDENTITY_PUBLIC_ORIGIN);
  const connection = env.IDENTITY_LOCAL_OIDC_CONNECTION_ID;
  const clientId = env.IDENTITY_LOCAL_OIDC_CLIENT_ID;
  if (issuer.origin === identity.origin || !scopeID.test(connection ?? '') || !scopeID.test(clientId ?? '')) {
    throw new Error('Expected a distinct issuer and an explicit Identity connection and client');
  }
  const clientSecret = readPrivate(env.LOCAL_OIDC_CLIENT_SECRET_FILE).toString().trim();
  if (!secretFormat.test(clientSecret)) throw new Error('Expected valid mounted client credentials');
  const accounts = [readAccount(env.LOCAL_OIDC_ACCOUNT_FILE, 'local-tester')];
  if (env.LOCAL_OIDC_ADMIN_ACCOUNT_FILE) accounts.push(readAccount(env.LOCAL_OIDC_ADMIN_ACCOUNT_FILE, 'local-admin'));
  return {
    issuer, clientId, clientSecret, accounts,
    redirectURI: `${identity.origin}/api/v1/identity/callbacks/${connection}`,
    tls: { cert: readFileSync(env.LOCAL_OIDC_TLS_CERT_FILE), key: readPrivate(env.LOCAL_OIDC_TLS_KEY_FILE),
      minVersion: 'TLSv1.3' },
  };
}

function makeProvider(cfg) {
  // The library owns protocol state, signing, PKCE and one-time authorization codes.
  // Upstream signing and browser state are ephemeral and never used by the platform session signer.
  const { privateKey } = generateKeyPairSync('ec', { namedCurve: 'P-256' });
  const signingKey = { ...privateKey.export({ format: 'jwk' }), kid: randomBytes(16).toString('hex'), use: 'sig' };
  return new Provider(cfg.issuer.origin, {
    clients: [{ client_id: cfg.clientId, client_secret: cfg.clientSecret, token_endpoint_auth_method: 'client_secret_basic',
      redirect_uris: [cfg.redirectURI], response_types: ['code'], grant_types: ['authorization_code'],
      id_token_signed_response_alg: 'ES256', }],
    jwks: { keys: [signingKey] },
    cookies: { keys: [randomBytes(32).toString('base64url')] },
    features: { devInteractions: { enabled: false }, resourceIndicators: { enabled: false } },
    interactions: { url: (_ctx, { uid }) => `/interaction/${uid}` },
    clientBasedCORS: (_ctx, origin, client) => origin === cfg.issuer.origin && client.clientId === cfg.clientId,
    pkce: { required: () => true },
    scopes: ['openid'],
    ttl: { AccessToken: 120, AuthorizationCode: 60, Grant: 600, IdToken: 120, Interaction: 180, Session: 600 },
    findAccount: async (_ctx, id) => cfg.accounts.some(account => account.subject === id)
      ? { accountId: id, claims: async () => ({ sub: id }) } : undefined,
  });
}

function send(res, status, message, scriptNonce) {
  res.writeHead(status, {
    'Content-Type': scriptNonce ? 'text/html; charset=utf-8' : 'text/plain; charset=utf-8',
    // no-referrer can make a browser navigation POST send Origin: null.
    // For the form, keep same-origin metadata without sending it across origins.
    'Cache-Control': 'no-store', 'Referrer-Policy': scriptNonce ? 'same-origin' : 'no-referrer',
    'X-Content-Type-Options': 'nosniff',
    'Content-Security-Policy': "default-src 'none'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'" +
      (scriptNonce ? `; script-src 'nonce-${scriptNonce}'` : ''),
  });
  res.end(message);
}

function loginPage(res, status = 200) {
  const nonce = randomBytes(18).toString('base64url');
  const failed = status !== 200 ? '<p role="alert">账号或口令不正确。</p>' : '';
  send(res, status, `<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<title>企业 AI 平台本机测试登录</title><h1>本机测试登录</h1>${failed}
<form method="post"><p><label>测试账号 <input name="username" autocomplete="username" required></label></p>
<p><label>口令 <input name="password" type="password" autocomplete="current-password" required></label></p>
<button type="submit">登录</button><p role="status"></p></form>
<script nonce="${nonce}">
  const form = document.querySelector('form');
  const button = form.querySelector('button');
  const status = form.querySelector('[role=status]');
  let submitting = false;
  form.addEventListener('submit', (event) => {
    if (submitting) { event.preventDefault(); return; }
    submitting = true;
    button.disabled = true;
    status.textContent = '正在验证，请等待跳转。';
  });
</script></html>`, nonce);
}

async function readForm(req) {
  if (req.headers['content-type']?.split(';')[0] !== 'application/x-www-form-urlencoded') return null;
  let body = '';
  for await (const chunk of req.iterator({ destroyOnReturn: false })) {
    body += chunk.toString('utf8');
    if (Buffer.byteLength(body) > 2048) return null;
  }
  const form = new URLSearchParams(body);
  if (form.getAll('username').length !== 1 || form.getAll('password').length !== 1 ||
      Buffer.byteLength(form.get('password')) > 256 || [...form].length !== 2) return null;
  return form;
}

function verifier(accounts) {
  const users = new Map(accounts.map(account => [account.username, account]));
  let count = 0;
  let since = 0;
  let pending = false;
  return async (form) => {
    if (Date.now() - since >= 60_000) { since = Date.now(); count = 0; }
    if (pending || count >= 8) return { status: 429 };
    count++;
    pending = true;
    try {
      const known = users.get(form.get('username'));
      const account = known ?? accounts[0];
      const digest = Buffer.from(account.digest, 'hex');
      const attempt = await derive(form.get('password'), Buffer.from(account.salt, 'hex'), digest.length);
      if (timingSafeEqual(attempt, digest) && known) {
        count = 0;
        return { status: 200, subject: account.subject };
      }
      return { status: 401 };
    } finally { pending = false; }
  };
}

// Keep diagnostics limited to known categories; never emit URLs, cookie values or upstream errors.
function interactionFailure(error) {
  switch (error?.error_description) {
    case 'interaction session id cookie not found': return 'cookie-missing-or-invalid';
    case 'interaction session not found': return 'interaction-missing';
    case 'session not found': return 'browser-session-missing';
    case 'session principal changed': return 'browser-account-changed';
    default: return 'unexpected';
  }
}

function continueLogin(cfg, res, uid, destination) {
  const next = new URL(destination);
  const path = `/auth/${uid}`;
  if (next.href !== `${cfg.issuer.origin}${path}`) return send(res, 503, 'Local login unavailable');
  const nonce = randomBytes(18).toString('base64url');
  // End the form submission here. The separate top-level GET may follow OIDC redirects
  // to Identity and the desktop without relaxing the form's same-origin policy.
  return send(res, 200, `<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<title>正在继续登录</title><p>验证通过，正在继续登录。</p>
<a id="continue-login" href="${path}">如果没有自动跳转，点击继续登录</a>
<script nonce="${nonce}">window.location.replace(document.getElementById('continue-login').href);</script></html>`, nonce);
}

function resumeDestination(cfg, location) {
  if (typeof location !== 'string') return 'none';
  try {
    const next = new URL(location, cfg.issuer);
    const callback = new URL(cfg.redirectURI);
    if (next.origin === callback.origin && next.pathname === callback.pathname) {
      return next.searchParams.has('code') ? 'identity-code' : 'identity-other';
    }
    if (next.origin !== cfg.issuer.origin) return 'other-origin';
    return interactionPath.test(next.pathname) ? 'next-interaction' : 'other-local';
  } catch { return 'invalid'; }
}

function browserTrace(cfg, provider) {
  const records = new Map();
  const resumes = new Map();
  provider.on('interaction.started', (ctx) => {
    const current = ctx.oidc.entities.Interaction;
    const resume = new URL(current.returnTo).pathname;
    if (records.size >= 256) {
      const [oldest, record] = records.entries().next().value;
      records.delete(oldest);
      resumes.delete(record.resume);
    }
    records.set(current.uid, { started: Date.now(), resume, forms: 0, accepted: 0, resumed: 0 });
    resumes.set(resume, current.uid);
  });
  return {
    form(uid) { const record = records.get(uid); if (record) record.forms++; },
    accepted(uid) { const record = records.get(uid); if (record) record.accepted++; },
    resume(path, res) {
      const record = records.get(resumes.get(path));
      if (!record) return;
      record.resumed++;
      res.once('finish', () => {
        record.resumeStatus = res.statusCode;
        record.destination = resumeDestination(cfg, res.getHeader('Location'));
      });
    },
    describe(req, uid) {
      const name = provider.cookieName('interaction');
      const offered = (req.headers.cookie ?? '').split(';').map((item) => item.trim())
        .filter((item) => item.startsWith(`${name}=`));
      const matched = offered.some((item) => item === `${name}=${uid}`);
      const record = records.get(uid);
      const age = record ? Math.round((Date.now() - record.started) / 1000) : 'none';
      return `age_s=${age} forms=${record?.forms ?? 0} accepted=${record?.accepted ?? 0}` +
        ` resumes=${record?.resumed ?? 0} resume_status=${record?.resumeStatus ?? 'none'}` +
        ` destination=${record?.destination ?? 'none'} cookie_offered=${offered.length} cookie_matches_path=${matched}`;
    },
  };
}

async function interaction(cfg, provider, verify, trace, req, res, uid) {
  if (req.method !== 'GET' && req.method !== 'POST') return send(res, 405, 'Method not allowed');
  if (req.method === 'POST' && req.headers.origin !== cfg.issuer.origin) return send(res, 403, 'Untrusted origin');
  let details;
  try { details = await provider.interactionDetails(req, res); }
  catch (error) {
    const reason = interactionFailure(error);
    const reference = randomBytes(6).toString('hex');
    console.warn(`[local-oidc] interaction rejected ref=${reference} method=${req.method} reason=${reason}` +
      ` ${trace.describe(req, uid)}`);
    if (reason === 'unexpected') return send(res, 503, `本机登录暂不可用。排查编号：${reference}`);
    return send(res, 400, `浏览器登录会话不可用。请关闭此页，回到桌面重新点击「企业登录」。排查编号：${reference}`);
  }
  if (details.uid !== uid || details.params.client_id !== cfg.clientId) return send(res, 400, 'Invalid transaction');
  if (details.prompt.name === 'login') {
    if (req.method === 'GET') {
      trace.form(uid);
      return loginPage(res);
    }
    const form = await readForm(req);
    if (!form) return send(res, 400, 'Invalid form');
    const { status, subject } = await verify(form);
    if (status === 429) return send(res, 429, 'Try again later');
    if (status === 401) return loginPage(res, 401);
    trace.accepted(uid);
    const destination = await provider.interactionResult(req, res, { login: { accountId: subject } },
      { mergeWithLastSubmission: false });
    return continueLogin(cfg, res, uid, destination);
  }
  // The sole trusted Identity client receives only the openid scope and the pre-provisioned subject.
  const scope = details.prompt.details.missingOIDCScope ?? [];
  const accountId = details.session?.accountId;
  if (req.method !== 'GET' || details.prompt.name !== 'consent' || !cfg.accounts.some(account => account.subject === accountId) ||
      scope.some((value) => value !== 'openid') || details.prompt.details.missingOIDCClaims?.length ||
      details.prompt.details.missingResourceScopes) return send(res, 403, 'Consent not available');
  const grant = new provider.Grant({ accountId, clientId: cfg.clientId });
  grant.addOIDCScope('openid');
  return provider.interactionFinished(req, res, { consent: { grantId: await grant.save() } },
    { mergeWithLastSubmission: true });
}

export function createLocalOIDC(cfg) {
  const provider = makeProvider(cfg);
  const protocol = provider.callback();
  const verify = verifier(cfg.accounts);
  const trace = browserTrace(cfg, provider);
  return createServer({ ...cfg.tls, requestTimeout: 6000, headersTimeout: 4000, maxHeaderSize: 8192 }, (req, res) => {
    if (req.headers.host !== cfg.issuer.host) return send(res, 400, 'Invalid local host');
    const match = interactionPath.exec(req.url);
    if (!match) {
      trace.resume(req.url.split('?', 1)[0], res);
      return protocol(req, res);
    }
    interaction(cfg, provider, verify, trace, req, res, match[1]).catch(() => {
      if (!res.headersSent) send(res, 503, 'Local login unavailable');
      else res.destroy();
    });
  });
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const cfg = loadConfig();
    const server = createLocalOIDC(cfg);
    server.on('error', () => { console.error('Local OIDC listener unavailable'); process.exitCode = 1; });
    server.listen(Number(cfg.issuer.port), '127.0.0.1', () => console.log(`Local OIDC ready at ${cfg.issuer.origin}`));
    for (const signal of ['SIGINT', 'SIGTERM']) process.on(signal, () => server.close());
  } catch {
    console.error('Local OIDC configuration or initialization failed');
    process.exitCode = 1;
  }
}
