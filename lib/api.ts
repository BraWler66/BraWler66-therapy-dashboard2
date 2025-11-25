import axios from 'axios';

// API Base URL - Update this to your backend URL
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// Create axios instance
export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('auth_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor to handle errors
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Clear token and redirect to login
      localStorage.removeItem('auth_token');
      localStorage.removeItem('user_type');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// API endpoints
export const API_ENDPOINTS = {
  // Admin endpoints
  ADMIN_VERIFY_CODE: '/dashboard/api/v1/dashboard/admin/verify-code',
  ADMIN_LOGIN: '/dashboard/api/v1/dashboard/admin/login',
  ADMIN_CREATE_USER: '/dashboard/api/v1/dashboard/admin/users/create',
  ADMIN_GET_USERS: '/dashboard/api/v1/dashboard/admin/users',
  ADMIN_GET_USER: (userId: string) => `/dashboard/api/v1/dashboard/admin/users/${userId}`,
  ADMIN_UPDATE_USER: (userId: string) => `/dashboard/api/v1/dashboard/admin/users/${userId}`,
  ADMIN_DELETE_USER: (userId: string) => `/dashboard/api/v1/dashboard/admin/users/${userId}`,
  ADMIN_STATS: '/dashboard/api/v1/dashboard/admin/stats',
  ADMIN_ACTIVITY: '/dashboard/api/v1/dashboard/admin/activity',
  ADMIN_ALL_SESSIONS: '/dashboard/api/v1/dashboard/admin/sessions',
  ADMIN_USER_HISTORY: (userId: string) => `/dashboard/api/v1/dashboard/admin/users/${userId}/history`,

  // User endpoints
  USER_LOGIN: '/dashboard/api/v1/dashboard/user/login',
  
  // Session endpoints
  SESSION_CREATE: '/dashboard/api/v1/dashboard/sessions/create',
  SESSION_MY_SESSIONS: '/dashboard/api/v1/dashboard/sessions/my-sessions',
  SESSION_ANALYZE: (sessionId: string) => `/dashboard/api/v1/dashboard/sessions/${sessionId}/analyze`,
  
  // Chat endpoints
  CHAT_MESSAGE: '/dashboard/api/v1/dashboard/chat/message',
  CHAT_AUDIO: '/dashboard/api/v1/dashboard/chat/audio',
  
  // Report endpoints
  REPORT_GENERATE: (sessionId: string) => `/dashboard/api/v1/dashboard/sessions/${sessionId}/report`,
  REPORT_DOWNLOAD: (sessionId: string) => `/dashboard/api/v1/dashboard/reports/${sessionId}/download`,
};

// Auth helpers
export const saveAuthToken = (token: string, userType: 'admin' | 'user') => {
  localStorage.setItem('auth_token', token);
  localStorage.setItem('user_type', userType);
};

export const getAuthToken = () => {
  return localStorage.getItem('auth_token');
};

export const getUserType = (): 'admin' | 'user' | null => {
  return localStorage.getItem('user_type') as 'admin' | 'user' | null;
};

export const clearAuth = () => {
  localStorage.removeItem('auth_token');
  localStorage.removeItem('user_type');
};

export const isAuthenticated = () => {
  return !!getAuthToken();
};