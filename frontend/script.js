import { request, setToken, getToken } from './api.js';

const auth = document.getElementById('authForm');
const view = document.getElementById('chatView');
const error = document.getElementById('authError');
const chat = document.getElementById('chatMessages');
const input = document.getElementById('messageInput');
const send = document.getElementById('sendBtn');
const clear = document.getElementById('clearBtn');
const typing = document.getElementById('typingIndicator');
const initial = 'Привет! Я простой бот. Спроси меня о чём-нибудь или напиши «что ты можешь?».';
let sessionId = null;
let busy = false;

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
  chat.scrollTop = chat.scrollHeight;
}
function setBusy(value) {
  busy = value;
  input.disabled = send.disabled = clear.disabled = value;
  document.getElementById('logoutBtn').disabled = value;
  typing.classList.toggle('active', value);
}
function showAuth() { auth.hidden = false; view.hidden = true; sessionId = null; }
async function openChat() {
  let saved = localStorage.getItem('botti-session');
  let messages = [];
  if (saved) {
    try { messages = await request(`/chat/history/${saved}`); sessionId = Number(saved); }
    catch (err) { if (err.message === 'Необходимо войти') throw err; localStorage.removeItem('botti-session'); }
  }
  if (!sessionId) {
    const session = await request('/chat/session', 'POST');
    sessionId = session.id;
    localStorage.setItem('botti-session', String(sessionId));
  }
  chat.replaceChildren();
  display(initial, 'bot');
  messages.forEach(message => display(message.text, message.sender));
  auth.hidden = true;
  view.hidden = false;
}
function credentials() { return { username: document.getElementById('username').value.trim(), password: document.getElementById('password').value }; }
auth.addEventListener('submit', async event => {
  event.preventDefault(); error.textContent = '';
  try {
    const data = await request('/auth/login', 'POST', credentials());
    setToken(data.access_token);
    await openChat();
    document.getElementById('password').value = '';
  } catch (err) { error.textContent = err.message; }
});
document.getElementById('registerBtn').addEventListener('click', async () => {
  if (!auth.reportValidity()) return;
  try { await request('/auth/register', 'POST', credentials()); error.textContent = 'Регистрация успешна. Теперь войдите.'; }
  catch (err) { error.textContent = err.message; }
});
document.getElementById('logoutBtn').addEventListener('click', () => { setToken(''); localStorage.removeItem('botti-session'); showAuth(); });
clear.addEventListener('click', async () => {
  if (busy) return;
  setBusy(true);
  try {
    const session = await request('/chat/session', 'POST');
    sessionId = session.id;
    localStorage.setItem('botti-session', String(sessionId));
    chat.replaceChildren(); display(initial, 'bot');
  } catch (err) { display(`Ошибка: ${err.message}`, 'bot'); }
  finally { setBusy(false); }
});
async function handleSend() {
  if (busy || !sessionId) return;
  const text = input.value.trim();
  if (!text || text.length > 500) { input.setCustomValidity('Введите от 1 до 500 символов'); input.reportValidity(); return; }
  input.setCustomValidity('');
  display(text, 'user');
  input.value = '';
  setBusy(true);
  try {
    const [data] = await Promise.all([request('/chat/message', 'POST', {session_id: sessionId, text}), new Promise(resolve => setTimeout(resolve, 1000))]);
    display(data.bot_message.text, 'bot');
  } catch (err) { display(`Не удалось отправить сообщение: ${err.message}`, 'bot'); }
  finally { setBusy(false); input.focus(); }
}
input.addEventListener('input', () => input.setCustomValidity(''));
input.addEventListener('keydown', event => { if (event.key === 'Enter') { event.preventDefault(); handleSend(); } });
send.addEventListener('click', handleSend);
if (getToken()) openChat().catch(() => { setToken(''); showAuth(); });
else showAuth();
