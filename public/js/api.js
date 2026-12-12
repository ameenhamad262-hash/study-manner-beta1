// The client side of the client–server split (Part A 6.1): every request to the
// server goes through apiRequest, which turns server errors into Error messages.

const API_ENTRY = '/api/index?route=';

/** Send one request and return the parsed JSON. Throws an Error with the server's message. */
export async function apiRequest(route, method = 'GET', data = undefined) {
  const response = await fetch(API_ENTRY + encodeURIComponent(route), {
    method,
    headers: data ? { 'Content-Type': 'application/json' } : {},
    body: data ? JSON.stringify(data) : undefined,
  });
  let body;
  try {
    body = await response.json();
  } catch {
    throw new Error(response.ok ? 'Unexpected server response.' : `The server is unavailable (${response.status}). Try again.`);
  }
  if (!response.ok) {
    const error = new Error(body.error || 'Something went wrong.');
    error.status = response.status;
    throw error;
  }
  return body;
}

export const api = {
  state: () => apiRequest('state'),
  register: (details) => apiRequest('register', 'POST', details),
  login: (details) => apiRequest('login', 'POST', details),
  logout: () => apiRequest('logout', 'POST', {}),
  addSubject: (name) => apiRequest('subjects', 'POST', { name }),
  deleteSubject: (id) => apiRequest(`subjects/${id}`, 'DELETE'),
  saveTask: (details, id) => apiRequest(id ? `tasks/${id}` : 'tasks', id ? 'PUT' : 'POST', details),
  deleteTask: (id) => apiRequest(`tasks/${id}`, 'DELETE'),
  saveSession: (details, id) => apiRequest(id ? `sessions/${id}` : 'sessions', id ? 'PUT' : 'POST', details),
  recordMinutes: (id, minutes) => apiRequest(`sessions/${id}/minutes`, 'PUT', { actual_minutes: minutes }),
  deleteSession: (id) => apiRequest(`sessions/${id}`, 'DELETE'),
  markReminderRead: (id) => apiRequest(`reminders/${id}`, 'PUT', {}),
};
