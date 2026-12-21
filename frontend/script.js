import { request, setToken, getToken } from './api.js';
import { validEmail } from './validation.js';

const byId = id => document.getElementById(id);
const auth = byId('authForm');
const identity = byId('email');
const password = byId('password');
const register = byId('registerBtn');
const legacy = byId('legacyBtn');
const error = byId('authError');
const view = byId('chatView');
const chat = byId('chatMessages');
const input = byId('messageInput');
const send = byId('sendBtn');
const clear = byId('clearBtn');
const logout = byId('logoutBtn');
const typing = byId('typingIndicator');
let sessionId = null;
let legacyMode = false;

function display(text, sender) {
  const row = document.createElement('div');
  row.className = `message-row ${sender}`;
  const avatar = document.createElement('div');
  avatar.className = `avatar ${sender}-avatar`;
  avatar.textContent = sender === 'bot' ? '✦' : '●';
  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  bubble.textContent = text;
  row.append(avatar, bubble);
  chat.append(row);
}

function showAuth(message = '') {
  setToken('');
  sessionId = null;
  chat.replaceChildren();
  input.value = password.value = '';
  auth.hidden = false;
  view.hidden = true;
  error.textContent = message;
}

function showChat(id, messages = []) {
  sessionId = id;
  localStorage.setItem('botti-session', String(id));
  chat.replaceChildren();
  display('Привет! Я Ботти. Напиши «что ты можешь?», чтобы увидеть список тем.', 'bot');
  messages.forEach(message => display(message.text, message.sender));
  password.value = input.value = '';
  auth.hidden = true;
  view.hidden = false;
  chat.scrollTop = chat.scrollHeight;
  input.focus();
}

async function newChat() {
  const session = await request('/chat/session', 'POST');
  showChat(session.id);
}

async function openChat() {
  const saved = Number(localStorage.getItem('botti-session'));
  if (Number.isSafeInteger(saved) && saved > 0) {
    try {
      const messages = await request(`/chat/history/${saved}`);
      showChat(saved, messages);
      return;
    } catch (err) {
      if (err.status !== 404) throw err;
    }
  }
  await newChat();
}

function lockForm(locked) {
  for (const control of auth.elements) control.disabled = locked;
}

legacy.addEventListener('click', () => {
  legacyMode = !legacyMode;
  identity.type = legacyMode ? 'text' : 'email';
  identity.maxLength = legacyMode ? 50 : 254;
  identity.placeholder = legacyMode ? 'Старый логин' : 'name@example.com';
  byId('identityLabel').textContent = legacyMode ? 'Старый логин' : 'Электронная почта';
  legacy.textContent = legacyMode ? 'Вернуться ко входу по email' : 'Войти по старому логину';
  legacy.setAttribute('aria-pressed', String(legacyMode));
  register.hidden = legacyMode;
  identity.value = password.value = error.textContent = '';
  identity.focus();
});

auth.addEventListener('input', () => { error.textContent = ''; });
auth.addEventListener('submit', async event => {
  event.preventDefault();
  if (identity.disabled) return;
  const value = identity.value.trim();
  if (legacyMode ? !value : !validEmail(value)) {
    error.textContent = legacyMode ? 'Введите старый логин' : 'Введите email в формате name@example.com';
    identity.focus();
    return;
  }
  if (!password.value.trim() || password.value.length < 8 || password.value.length > 128) {
    error.textContent = 'Введите пароль длиной от 8 до 128 символов';
    password.focus();
    return;
  }
  const data = { [legacyMode ? 'username' : 'email']: value, password: password.value };
  error.textContent = '';
  lockForm(true);
  try {
    if (!legacyMode && event.submitter === register) {
      await request('/auth/register', 'POST', data);
      error.textContent = 'Регистрация успешна. Теперь нажмите «Войти».';
    } else {
      const result = await request('/auth/login', 'POST', data);
      setToken(result.access_token);
      await openChat();
    }
  } catch (err) {
    error.textContent = err.message;
  } finally {
    lockForm(false);
  }
});

logout.addEventListener('click', () => {
  localStorage.removeItem('botti-session');
  showAuth();
});

function lockChat(locked) {
  input.disabled = send.disabled = clear.disabled = logout.disabled = locked;
}

async function runChatAction(action) {
  if (send.disabled || !sessionId) return;
  lockChat(true);
  try {
    await action();
  } catch (err) {
    if (err.status === 401) showAuth('Срок входа истёк. Войдите снова.');
    else display(err.message, 'bot');
  } finally {
    typing.classList.remove('active');
    lockChat(false);
    chat.scrollTop = chat.scrollHeight;
    if (!view.hidden) input.focus();
  }
}

clear.addEventListener('click', () => runChatAction(newChat));

function handleSend() {
  const text = input.value.trim();
  if (!text || [...text].length > 500) {
    input.setCustomValidity('Введите от 1 до 500 символов');
    input.reportValidity();
    return;
  }
  runChatAction(async () => {
    typing.classList.add('active');
    const result = await request('/chat/message', 'POST', { session_id: sessionId, text });
    display(result.user_message.text, 'user');
    display(result.bot_message.text, 'bot');
    input.value = '';
  });
}

input.addEventListener('input', () => input.setCustomValidity(''));
input.addEventListener('keydown', event => {
  if (event.key === 'Enter' && !event.isComposing) {
    event.preventDefault();
    handleSend();
  }
});
send.addEventListener('click', handleSend);

if (getToken()) {
  lockForm(true);
  openChat().catch(err => {
    if (err.status === 401) showAuth('Войдите снова, чтобы продолжить диалог.');
    else error.textContent = `${err.message} Обновите страницу для повторной загрузки чата.`;
  }).finally(() => lockForm(false));
}
