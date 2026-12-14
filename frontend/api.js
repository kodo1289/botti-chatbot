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
  if (token) headers.Authorization = `Bearer ${token}`;
  const response = await fetch(path, { method, headers, body: body ? JSON.stringify(body) : undefined });
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Проверьте введённые данные');
  return data;
}
