import axios, { AxiosError } from 'axios';
import type {
  ActivityLog, AdminCredentials, Alert, CreatedUser, DashboardStats, Health, Reply, Session,
  SessionDetail, User, UserHistory,
} from './types';

/** Passed on to the Python server by next.config.js, unless another address is given. */
const API_BASE_URL = (process.env.NEXT_PUBLIC_API_URL || '/backend').replace(/\/+$/, '');
const client = axios.create({ baseURL: `${API_BASE_URL}/dashboard/api/v1/dashboard` });
/** The immersive session lives beside the dashboard, behind the same sign-in. */
export const request = axios.create({ baseURL: `${API_BASE_URL}/api/v1` });

export type Role = 'admin' | 'user';

/** Someone who came in with only a name. Kept on this device after they leave, so their sessions are not lost. */
export type Visitor = { token: string; name: string; number: string };

export const visitor = {
  get(): Visitor | null {
    try { return JSON.parse(localStorage.getItem('visitor') || 'null'); } catch { return null; }
  },
  save: (v: Visitor) => localStorage.setItem('visitor', JSON.stringify(v)),
  forget: () => localStorage.removeItem('visitor'),
  /** The visitor who is signed in now, not one who was here before */
  here(): Visitor | null {
    const v = visitor.get();
    return v && v.token === localStorage.getItem('auth_token') ? v : null;
  },
};

export const auth = {
  save(token: string, role: Role, name: string) {
    localStorage.setItem('auth_token', token);
    localStorage.setItem('user_type', role);
    localStorage.setItem('user_name', name);
  },
  clear() {
    ['auth_token', 'user_type', 'user_name'].forEach((k) => localStorage.removeItem(k));
  },
  role: () => (localStorage.getItem('auth_token') ? (localStorage.getItem('user_type') as Role | null) : null),
  name: () => localStorage.getItem('user_name') || '',
};

for (const c of [client, request]) {
  c.interceptors.request.use((config) => {
    const token = localStorage.getItem('auth_token');
    if (token) config.headers.Authorization = `Bearer ${token}`;
    return config;
  });
  c.interceptors.response.use(undefined, failed);
}
function failed(error: AxiosError) {
  // Requests for sound or files get their error text back as bytes
  if (error.response?.data instanceof ArrayBuffer) {
    try { error.response.data = JSON.parse(new TextDecoder().decode(error.response.data)); } catch { /* not JSON */ }
  }
  // A wrong password is also a 401. Only an expired sign-in should leave the page.
  const signingIn = /\/(login|verify-code|enter)$/.test(error.config?.url || '');
  if (error.response?.status === 401 && !signingIn) {
    if (visitor.here()) visitor.forget();
    auth.clear();
    window.location.assign('/login?expired=1');
  }
  return Promise.reject(error);
}

/** Turn any failure into a sentence that says what to do next. */
export function explain(error: unknown): string {
  if (!axios.isAxiosError(error)) return 'Something went wrong. Please try again.';
  if (!error.response) return 'The server is not answering. Check that the backend is running, then try again.';
  const detail = (error.response.data as { detail?: unknown } | undefined)?.detail;
  if (typeof detail === 'string' && error.response.status < 500) return detail;
  if (error.response.status === 503 && typeof detail === 'string') return detail;
  if (error.response.status === 422) return 'Some details are missing or not valid. Please check them.';
  return 'The server had a problem. Please try again in a moment.';
}

const data = <T>(request: Promise<{ data: T }>) => request.then((r) => r.data);

type SignIn = { access_token: string; username: string; name?: string; user_id?: string };

export const api = {
  health: () => axios.get<Health>(`${API_BASE_URL}/health`, { validateStatus: () => true }).then((r) => r.data),

  enter: (name: string) => data<Required<SignIn>>(client.post('/user/enter', { name })),
  userLogin: (username: string, password: string) => data<SignIn>(client.post('/user/login', { username, password })),
  adminLogin: (username: string, password: string) => data<SignIn>(client.post('/admin/login', { username, password })),
  adminAccess: (access_code: string) => data<AdminCredentials>(client.post('/admin/verify-code', { access_code })),

  mySessions: () => data<Session[]>(client.get('/sessions/my-sessions')),
  startSession: (session_type: 'web' | 'vr' = 'web') => data<{ session_id: string }>(client.post('/sessions/create', { session_type })),
  session: (id: string) => data<SessionDetail>(client.get(`/sessions/${id}`)),
  say: (session_id: string, message: string) => data<Reply>(client.post('/chat/message', { session_id, message })),
  speak: (session_id: string, audio: Blob) => {
    const form = new FormData();
    form.append('session_id', session_id);
    form.append('audio', audio, audio.type.includes('mp4') ? 'voice.mp4' : 'voice.webm');
    return data<Reply & { transcription: string }>(client.post('/chat/audio', form));
  },
  analyze: (id: string) => client.post(`/sessions/${id}/analyze`),
  report: (id: string) => client.post(`/sessions/${id}/report`, { include_conversation: true }),
  reportFile: (id: string) => data<Blob>(client.get(`/reports/${id}/download`, { responseType: 'blob' })),

  stats: () => data<DashboardStats>(client.get('/admin/stats')),
  activity: (limit = 50) => data<ActivityLog[]>(client.get('/admin/activity', { params: { limit } })),
  alerts: () => data<Alert[]>(client.get('/admin/alerts')),
  allSessions: () => data<Session[]>(client.get('/admin/sessions', { params: { limit: 500 } })),
  users: () => data<User[]>(client.get('/admin/all-users', { params: { limit: 500, include_inactive: true } })),
  createUser: (user: { name: string; email?: string; phone?: string; notes?: string }) =>
    data<CreatedUser>(client.post('/admin/users/create', user)),
  history: (id: string) => data<UserHistory>(client.get(`/admin/users/${encodeURIComponent(id)}/history`)),
  setActive: (id: string, active: boolean) =>
    active
      ? client.post(`/admin/users/${encodeURIComponent(id)}/reactivate`)
      : client.delete(`/admin/users/${encodeURIComponent(id)}`),
};
