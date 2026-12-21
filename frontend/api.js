let token = localStorage.getItem('botti-token') || '';

export function setToken(value) {
  token = value;
  if (value) localStorage.setItem('botti-token', value);
  else localStorage.removeItem('botti-token');
}

export function getToken() { return token; }

export async function request(path, method = 'GET', body) {
  const headers = {};
  if (body) headers['Content-Type'] = 'application/json';
  if (token && !path.startsWith('/auth/')) headers.Authorization = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(path, { method, headers, body: JSON.stringify(body) });
  } catch {
    throw new Error('Нет связи с сервером. Проверьте подключение и повторите попытку.');
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const message = response.status >= 500 ? 'Ошибка сервера. Попробуйте позже.'
      : typeof data?.detail === 'string' ? data.detail : 'Проверьте введённые данные';
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }
  if (data === null) throw new Error('Сервер вернул некорректный ответ');
  return data;
}
