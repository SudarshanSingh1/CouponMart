import axios from 'axios';

const isServer = typeof window === 'undefined';
const API_URL = isServer 
  ? (process.env.API_URL || process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1')
  : (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1');

export const apiClient = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Interceptor for attaching auth token if needed in the future
apiClient.interceptors.request.use((config) => {
  // Add token here if needed
  return config;
});

// Basic error handling interceptor
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (process.env.NODE_ENV !== "production") {
      console.error("API Request failed:", error?.response?.status || error.message);
    }
    return Promise.reject(error);
  }
);
