import axios, { AxiosError, InternalAxiosRequestConfig } from "axios";

const isServer = typeof window === "undefined";
const API_URL = isServer
  ? process.env.API_URL ||
    process.env.API_BASE_URL ||
    process.env.NEXT_PUBLIC_API_URL ||
    "http://localhost:8000/api/v1"
  : process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export const apiClient = axios.create({
  baseURL: API_URL,
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
  },
});

interface ApiAuthCallbacks {
  getAccessToken: () => string | null;
  refreshAccessToken: () => Promise<string | null>;
  onAuthFailure: () => void;
}

let authCallbacks: ApiAuthCallbacks | null = null;
let refreshPromise: Promise<string | null> | null = null;

export function configureApiAuth(callbacks: ApiAuthCallbacks | null): void {
  authCallbacks = callbacks;
}

const _SKIP_REFRESH_PATHS = [
  "/auth/login",
  "/auth/register",
  "/auth/verify-email",
  "/auth/resend-verification",
  "/auth/refresh",
  "/auth/logout",
  "/auth/providers",
];

function shouldSkipRefresh(url?: string): boolean {
  if (!url) return false;
  return _SKIP_REFRESH_PATHS.some((path) => url.includes(path));
}

apiClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = authCallbacks?.getAccessToken();
  if (token && !config.headers.Authorization) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as
      | (InternalAxiosRequestConfig & { _retry?: boolean })
      | undefined;

    if (
      error.response?.status === 401 &&
      originalRequest &&
      !originalRequest._retry &&
      !shouldSkipRefresh(originalRequest.url) &&
      authCallbacks
    ) {
      originalRequest._retry = true;
      try {
        if (!refreshPromise) {
          refreshPromise = authCallbacks.refreshAccessToken().finally(() => {
            refreshPromise = null;
          });
        }
        const nextToken = await refreshPromise;
        if (nextToken) {
          originalRequest.headers.Authorization = `Bearer ${nextToken}`;
          return apiClient(originalRequest);
        }
        authCallbacks.onAuthFailure();
      } catch {
        authCallbacks.onAuthFailure();
      }
    }

    const status = error?.response?.status;
    if (process.env.NODE_ENV !== "production" && (!status || (status >= 500 && status !== 503))) {
      console.warn("API Request failed:", status || error.message);
    }
    return Promise.reject(error);
  }
);
