import axios from 'axios';
import { env } from '@/config/environment';
import { tokens } from './tokens';

export const httpClient = axios.create({
  baseURL: env.API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor: injects bearer token
httpClient.interceptors.request.use(
  (config) => {
    const token = tokens.acceso();
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor: handles 401 unauth
httpClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      // Optional auto-redirect to login or token refresh trigger
    }
    return Promise.reject(error);
  }
);
