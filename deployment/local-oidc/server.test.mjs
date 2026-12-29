import assert from 'node:assert/strict';
import { createHash, randomBytes, scryptSync } from 'node:crypto';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { request } from 'node:https';
import { createServer } from 'node:net';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { execFileSync } from 'node:child_process';
import { test } from 'node:test';
import { runInNewContext } from 'node:vm';
import { createLocalOIDC } from './server.mjs';

const username = 'local-tester';
const password = randomBytes(24).toString('base64url');
const adminPassword = randomBytes(24).toString('base64url');

async function freePort() {
  const server = createServer();
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  const { port } = server.address();
  await new Promise((resolve) => server.close(resolve));
  return port;
}

function makeTransport(issuer, ca) {
  const jar = new Map();
  return (target, method = 'GET', parameters = null, extra = {}) => new Promise((resolve, reject) => {
    const url = new URL(target, issuer);
    assert.equal(url.origin, issuer);
    const data = parameters ? new URLSearchParams(parameters).toString() : '';
    const cookies = [...jar.values()].filter(({ path }) => url.pathname === path ||
      url.pathname.startsWith(path.endsWith('/') ? path : `${path}/`));
    cookies.sort((a, b) => b.path.length - a.path.length);
    const headers = { ...extra, cookie: cookies.map(({ pair }) => pair).join('; ') };
    if (method === 'POST') Object.assign(headers, { origin: issuer,
      'content-type': 'application/x-www-form-urlencoded', 'content-length': Buffer.byteLength(data), ...extra });
    const req = request(url, { method, headers, ca, timeout: 3000 }, (res) => {
      for (const entry of res.headers['set-cookie'] ?? []) {
        const pair = entry.split(';', 1)[0];
        const [name, value] = pair.split('=', 2);
        const path = /;\s*path=([^;]+)/i.exec(entry)?.[1] ?? '/';
        const key = `${name}:${path}`;
        if (value) jar.set(key, { pair, path });
        else jar.delete(key);
      }
      let body = '';
      res.setEncoding('utf8').on('data', (chunk) => { body += chunk; });
      res.on('end', () => resolve({ code: res.statusCode, location: res.headers.location,
        referrerPolicy: res.headers['referrer-policy'], csp: res.headers['content-security-policy'], body }));
    });
    req.on('timeout', () => req.destroy(new Error('Local HTTPS timed out')));
    req.on('error', reject).end(data);
  });
}

async function followUntil(fetch, issuer, start, stop) {
  let next = start;
  for (let i = 0; i < 10; i++) {
    const url = new URL(next, issuer);
    if (stop(url)) return url;
    const response = await fetch(url.href);
    assert.ok(response.code === 302 || response.code === 303, `unexpected login redirect status: ${response.code}`);
    assert.ok(response.location);
    next = response.location;
  }
  assert.fail('Too many login redirects');
}

async function createFixture(t) {
  const dir = mkdtempSync(join(tmpdir(), 'enterprise-oidc-test-'));
  t.after(() => rmSync(dir, { recursive: true }));
  const certPath = join(dir, 'cert.pem');
  const keyPath = join(dir, 'key.pem');
  execFileSync('openssl', ['req', '-x509', '-newkey', 'ec', '-pkeyopt', 'ec_paramgen_curve:prime256v1', '-nodes',
    '-days', '1', '-subj', '/CN=127.0.0.1', '-addext', 'subjectAltName=IP:127.0.0.1', '-keyout', keyPath,
    '-out', certPath], { stdio: 'ignore' });
  const port = await freePort();
  const issuer = `https://127.0.0.1:${port}`;
  const ca = readFileSync(certPath);
  const clientSecret = randomBytes(32).toString('base64url');
  const redirectURI = 'https://127.0.0.1:18083/api/v1/identity/callbacks/local-login';
  const accounts = [[username, password], ['local-admin', adminPassword]].map(([name, pw]) => {
    const salt = randomBytes(16);
    return { username: name, subject: name, salt: salt.toString('hex'), digest: scryptSync(pw, salt, 32).toString('hex') };
  });
  const server = createLocalOIDC({ issuer: new URL(issuer), clientId: 'local-identity', clientSecret, redirectURI,
    accounts,
    tls: { cert: ca, key: readFileSync(keyPath), minVersion: 'TLSv1.3' } });
  await new Promise((resolve) => server.listen(port, '127.0.0.1', resolve));
  t.after(() => new Promise((resolve) => server.close(resolve)));
  return { fetch: makeTransport(issuer, ca), issuer, redirectURI, clientSecret };
}

function assertSingleSubmit(page) {
  const script = /<script nonce="([A-Za-z0-9_-]+)">([\s\S]*?)<\/script>/.exec(page.body);
  assert.ok(script);
  assert.ok(page.csp.includes(`script-src 'nonce-${script[1]}'`));
  const button = { disabled: false };
  const status = {};
  let submit;
  const form = { querySelector: (selector) => selector === 'button' ? button : status,
    addEventListener(name, handler) { assert.equal(name, 'submit'); submit = handler; } };
  runInNewContext(script[2], { document: { querySelector: () => form } });
  submit({ preventDefault() { assert.fail('first submit must proceed'); } });
  assert.equal(button.disabled, true);
  assert.match(status.textContent, /正在验证/);
  let blocked = false;
  submit({ preventDefault() { blocked = true; } });
  assert.equal(blocked, true);
}

function continuationURL(response, form) {
  assert.equal(response.code, 200);
  assert.equal(response.location, undefined);
  const anchor = /<a id="continue-login" href="(\/auth\/[A-Za-z0-9_-]+)">/.exec(response.body);
  assert.ok(anchor);
  assert.equal(anchor[1], form.pathname.replace('/interaction/', '/auth/'));
  const next = new URL(anchor[1], form);
  const script = /<script nonce="([A-Za-z0-9_-]+)">([\s\S]*?)<\/script>/.exec(response.body);
  assert.ok(script);
  assert.ok(response.csp.includes(`script-src 'nonce-${script[1]}'`));
  assert.ok(response.csp.includes("form-action 'self'"));
  let navigated;
  runInNewContext(script[2], {
    document: { getElementById: () => ({ href: next.href }) },
    window: { location: { replace(href) { navigated = href; } } },
  });
  assert.equal(navigated, next.href);
  return next.href;
}

test('HTTPS login requires the pre-provisioned tester and issues one OAuth authorization code', async (t) => {
  const { fetch, issuer, redirectURI, clientSecret } = await createFixture(t);
  const discovery = JSON.parse((await fetch('/.well-known/openid-configuration')).body);
  const codeVerifier = randomBytes(32).toString('base64url');
  const nonce = randomBytes(32).toString('base64url');
  const authorization = `${discovery.authorization_endpoint}?${new URLSearchParams({ scope: 'openid',
    client_id: 'local-identity', redirect_uri: redirectURI, response_type: 'code', state: 'fixture-state', nonce,
    code_challenge_method: 'S256', code_challenge: createHash('sha256').update(codeVerifier).digest('base64url') })}`;
  const where = await followUntil(fetch, issuer, authorization, (url) => url.pathname.startsWith('/interaction/'));
  const form = await fetch(where.href);
  assert.equal(form.code, 200);
  assert.match(form.body, /本机测试登录/);
  assert.equal(form.referrerPolicy, 'same-origin');
  assertSingleSubmit(form);
  for (const origin of [redirectURI, 'null']) {
    const rejected = await fetch(where.href, 'POST', { username, password }, { origin });
    assert.equal(rejected.code, 403);
    assert.equal(rejected.referrerPolicy, 'no-referrer');
  }
  const missingCookie = await fetch(where.href, 'POST', { username, password: 'bad-test-value' }, { cookie: '' });
  assert.equal(missingCookie.code, 400);
  assert.match(missingCookie.body, /浏览器登录会话不可用.*排查编号：[a-f0-9]{12}/);
  const wrongPassword = await fetch(where.href, 'POST', { username, password: 'bad-test-value' });
  assert.equal(wrongPassword.code, 401);
  assert.equal(wrongPassword.referrerPolicy, 'same-origin');
  assert.equal((await fetch(where.href, 'POST', { username: 'other-tester', password })).code, 401);
  const logged = await fetch(where.href, 'POST', { username, password });
  const landing = continuationURL(logged, where);
  const returned = await followUntil(fetch, issuer, landing, (url) => url.href.startsWith(redirectURI + '?'));
  assert.equal(returned.searchParams.get('state'), 'fixture-state');
  const repeated = await fetch(where.href, 'POST', { username, password });
  assert.equal(repeated.code, 400);
  assert.match(repeated.body, /浏览器登录会话不可用.*排查编号：[a-f0-9]{12}/);
  const code = returned.searchParams.get('code');
  assert.ok(code);
  const auth = { authorization: `Basic ${Buffer.from(`local-identity:${clientSecret}`).toString('base64')}` };
  const content = { grant_type: 'authorization_code', redirect_uri: redirectURI, code, code_verifier: codeVerifier };
  const token = await fetch(discovery.token_endpoint, 'POST', content, auth);
  assert.equal(token.code, 200);
  const body = JSON.parse(token.body);
  assert.ok(body.id_token && !body.refresh_token);
  const payload = JSON.parse(Buffer.from(body.id_token.split('.')[1], 'base64url'));
  assert.equal(payload.sub, username);
  assert.equal(payload.nonce, nonce);
  assert.equal((await fetch(discovery.token_endpoint, 'POST', content, auth)).code, 400);

  const switching = new URL(authorization);
  switching.searchParams.set('prompt', 'login');
  switching.searchParams.set('state', 'switch-state');
  const switchForm = await followUntil(fetch, issuer, switching.href, (url) => url.pathname.startsWith('/interaction/'));
  assert.equal((await fetch(switchForm.href)).code, 200);
  assert.equal((await fetch(switchForm.href, 'POST', { username: 'local-admin', password })).code, 401);
  const switched = await fetch(switchForm.href, 'POST', { username: 'local-admin', password: adminPassword });
  const landingForSwitch = continuationURL(switched, switchForm);
  // The library confirms logout of the previous browser identity before resuming the switch.
  const confirm = await fetch(landingForSwitch);
  assert.equal(confirm.code, 200);
  const action = /<form method="post" action="([^"]+)"/.exec(confirm.body)?.[1];
  const xsrf = /name="xsrf" value="([A-Za-z0-9_-]+)"/.exec(confirm.body)?.[1];
  assert.ok(action && xsrf);
  const confirmURL = new URL(action);
  assert.equal(confirmURL.origin, issuer);
  assert.equal(confirmURL.pathname, '/session/end/confirm');
  const resumed = await fetch(confirmURL.href, 'POST', { xsrf, logout: 'yes' });
  assert.ok(resumed.code === 302 || resumed.code === 303);
  const callback = await followUntil(fetch, issuer, resumed.location, (url) => url.href.startsWith(redirectURI + '?'));
  assert.equal(callback.searchParams.get('state'), 'switch-state');
  const adminToken = await fetch(discovery.token_endpoint, 'POST', { ...content, code: callback.searchParams.get('code') }, auth);
  assert.equal(adminToken.code, 200);
  const admin = JSON.parse(Buffer.from(JSON.parse(adminToken.body).id_token.split('.')[1], 'base64url'));
  assert.equal(admin.sub, 'local-admin');
  assert.equal(admin.role, undefined);
});
