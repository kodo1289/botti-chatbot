// Keep the supported address format in sync with backend/schemas.py.
const emailPattern = /^[A-Za-z0-9_%+-]+(?:\.[A-Za-z0-9_%+-]+)*@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}$/;

export function validEmail(value) {
  const email = value.trim();
  return email.length <= 254 && email.split('@')[0].length <= 64 && emailPattern.test(email);
}
