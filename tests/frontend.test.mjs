// Run with Node.js 22.12+ using node --test tests/frontend.test.mjs.
import test from 'node:test';
import assert from 'node:assert/strict';
import { validEmail } from '../frontend/validation.js';

test('email format and boundaries', () => {
  for (const value of ['abc', 'a@', 'a@b', 'a..b@site.com', 'a@-host.ru',
    'a b@example.org', 'a'.repeat(65) + '@example.org']) {
    assert.equal(validEmail(value), false, value);
  }
  assert.ok(validEmail(' Student+tag@sub.example.com '));
});

const elements = new Map();
function element(id) {
  if (!elements.has(id)) {
    elements.set(id, {
      elements: [], value: '', events: {}, children: [],
      addEventListener(name, callback) { this.events[name] = callback; },
      focus() {}, setAttribute() {}, append(...nodes) { this.children.push(...nodes); },
      replaceChildren() { this.children = []; },
    });
  }
  return elements.get(id);
}

const storage = new Map();
globalThis.localStorage = {
  getItem: key => storage.get(key),
  setItem: (key, value) => storage.set(key, value),
  removeItem: key => storage.delete(key),
};
globalThis.document = { getElementById: element, createElement: () => element(Symbol()) };
const calls = [];
globalThis.fetch = async (url, options) => {
  calls.push([url, JSON.parse(options.body ?? 'null')]);
  if (url === '/auth/login') return Response.json({access_token: 'test'});
  if (url.startsWith('/chat/history/')) return new Response('Unavailable', {status: 503});
  return Response.json({});
};
await import('../frontend/script.js');

function submit(submitter) {
  return element('authForm').events.submit({preventDefault() {}, submitter});
}

test('invalid address prevents login and registration requests', async () => {
  element('password').value = 'password123';
  for (const value of ['', 'abc', 'name@site', 'a b@site.ru']) {
    element('email').value = value;
    await submit(element('registerBtn'));
    await submit();
    assert.match(element('authError').textContent, /email/);
  }
  assert.equal(calls.length, 0);
});

test('valid registration sends the trimmed address', async () => {
  element('email').value = ' student@example.com ';
  element('password').value = 'password123';
  await submit(element('registerBtn'));
  assert.deepEqual(calls.at(-1), ['/auth/register', {
    email: 'student@example.com', password: 'password123',
  }]);
});

test('temporary history failure preserves session and skips creation', async () => {
  storage.set('botti-session', '42');
  element('email').value = 'student@example.com';
  element('password').value = 'password123';
  await submit();
  assert.deepEqual(calls.slice(-2).map(([url]) => url), ['/auth/login', '/chat/history/42']);
  assert.equal(storage.get('botti-session'), '42');
  assert.match(element('authError').textContent, /Ошибка сервера/);
});
