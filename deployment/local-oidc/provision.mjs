import { randomBytes, scryptSync } from 'node:crypto';
import { lstatSync, writeFileSync } from 'node:fs';
import { isAbsolute, join } from 'node:path';

function createAccount(write, username, filename) {
  const password = randomBytes(24).toString('base64url');
  const salt = randomBytes(16);
  const account = { username, subject: username, salt: salt.toString('hex'),
    digest: scryptSync(password, salt, 32).toString('hex') };
  write(filename, JSON.stringify(account) + '\n');
  write(`${username}.password`, password + '\n');
}

// Keep test credentials out of the source tree and shell history.
try {
  const dir = process.argv[2];
  const mode = process.argv[3];
  if (!dir || !isAbsolute(dir) || (process.argv.length !== 3 &&
      (process.argv.length !== 4 || mode !== '--add-admin'))) throw new Error();
  const info = lstatSync(dir);
  if (!info.isDirectory() || info.uid !== process.getuid() || (info.mode & 0o077) !== 0) throw new Error();
  const write = (name, content) => writeFileSync(join(dir, name), content, { mode: 0o600, flag: 'wx' });
  if (!mode) {
    createAccount(write, 'local-tester', 'local-oidc-account.json');
    write('local-oidc-client.secret', randomBytes(32).toString('base64url') + '\n');
  }
  createAccount(write, 'local-admin', 'local-oidc-admin-account.json');
  console.log('Local test credentials provisioned without overwriting existing files.');
} catch {
  console.error('Provisioning failed: supply a fresh private directory; existing files are never overwritten.');
  process.exitCode = 1;
}
