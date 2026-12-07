import axios from 'axios';

function isNativeMobileApp() {
  return (
    typeof window !== 'undefined' &&
    Boolean(window.Capacitor?.isNativePlatform?.())
  );
}

function resolveApiBaseUrl() {
  const configured = (import.meta.env.VITE_API_BASE_URL || '').trim();
  const isLocalHostRef =
    configured.includes('127.0.0.1') || configured.includes('localhost');

  // Inside Capacitor native APK/IPA, honor any explicit URL (including adb-reversed localhost)
  if (isNativeMobileApp() && configured && configured !== '/api') {
    return configured.replace(/\/+$/, '');
  }

  // Use explicit non-local backend URL (e.g. https://interviewgpt-api.onrender.com)
  // or relative path (e.g. /api) when configured.
  if (configured && !isLocalHostRef) {
    return configured.replace(/\/+$/, '');
  }

  // In local Vite dev / preview, route via same-origin /api proxy so localhost,
  // Wi-Fi LAN IPs, and port-forwarded tunnels work from any laptop without CORS/port issues.
  return '/api';
}

export const API_BASE_URL = resolveApiBaseUrl();

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 90000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('interviewgpt_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      const currentPath = window.location.pathname;
      if (currentPath !== '/login' && currentPath !== '/register' && currentPath !== '/') {
        localStorage.removeItem('interviewgpt_token');
        localStorage.removeItem('interviewgpt_user');
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

export function getApiErrorMessage(err, fallback = 'Something went wrong. Please try again.') {
  const detail = err?.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    return detail.map((d) => d.msg || JSON.stringify(d)).join(', ');
  }

  if (isNativeMobileApp() && API_BASE_URL === '/api') {
    return 'Mobile app is missing VITE_API_BASE_URL. Set VITE_API_BASE_URL to your deployed backend HTTPS URL (or LAN IP) before building the APK.';
  }

  const isProdRemoteMissing =
    import.meta.env.PROD &&
    API_BASE_URL === '/api' &&
    typeof window !== 'undefined' &&
    !['localhost', '127.0.0.1'].includes(window.location.hostname);

  if (isProdRemoteMissing && (!err?.response || err?.response?.status === 404)) {
    return 'Frontend is deployed without VITE_API_BASE_URL configured. Set VITE_API_BASE_URL to your deployed Render backend URL.';
  }
  if (err?.code === 'ECONNABORTED') {
    return 'The request took too long and timed out. Please try again.';
  }
  if (!err?.response) {
    return `Cannot reach the InterviewGPT backend server (${API_BASE_URL}). Make sure the backend is running (or set VITE_API_BASE_URL to your deployed backend URL).`;
  }
  return err?.message || fallback;
}

export default api;
