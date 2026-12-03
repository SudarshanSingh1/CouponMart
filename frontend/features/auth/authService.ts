import { AxiosError } from "axios";
import { apiClient } from "@/services/api";

export type AccountStatus = "PENDING_VERIFICATION" | "ACTIVE" | "SUSPENDED" | "DISABLED";
export type RoleName = "BUYER" | "SELLER" | "ADMIN" | "SUPER_ADMIN";
export type DashboardPanel = "buyer" | "seller" | "admin" | "super-admin";

export interface UserProfile {
  id: number;
  full_name: string;
  email: string;
  is_email_verified: boolean;
  email_verified_at: string | null;
  account_status: AccountStatus;
  roles: RoleName[];
  permissions: string[];
  dashboard_route: string;
  created_at: string;
  last_login_at: string | null;
}

export interface RegisterPayload {
  full_name: string;
  email: string;
  password: string;
  confirm_password: string;
}

export interface RegisterResponse {
  message: string;
  email_masked: string;
  requires_email_verification: boolean;
  otp_expires_in_seconds: number;
  resend_cooldown_seconds: number;
}

export interface VerifyEmailPayload {
  email: string;
  code: string;
}

export interface VerifyEmailResponse {
  message: string;
  verified: boolean;
  redirect_to: string;
}

export interface ResendVerificationPayload {
  email: string;
}

export interface ResendVerificationResponse {
  message: string;
  resend_cooldown_seconds: number;
}

export interface LoginPayload {
  email: string;
  password: string;
  remember_me?: boolean;
}

export interface AuthResponse {
  message: string;
  access_token: string;
  token_type: string;
  expires_in: number;
  user: UserProfile;
}

export interface MessageResponse {
  message: string;
}

export interface DashboardPanelResponse {
  panel: string;
  authorized: boolean;
  message: string;
  user: UserProfile;
}

export interface ParsedApiError {
  status: number | null;
  message: string;
  errorCode: string | null;
  retryAfter: number | null;
  attemptsRemaining: number | null;
  isNetworkError: boolean;
}

interface BackendErrorBody {
  message?: string;
  detail?: string;
  error_code?: string;
  retry_after?: number;
  attempts_remaining?: number;
}

export function extractApiError(err: unknown, fallbackMessage: string): ParsedApiError {
  const axiosErr = err as AxiosError<BackendErrorBody>;
  const status = axiosErr?.response?.status ?? null;
  const data = axiosErr?.response?.data;
  const isNetworkError = !axiosErr?.response;

  const message =
    data?.message ||
    (typeof data?.detail === "string" ? data.detail : undefined) ||
    (isNetworkError
      ? "Unable to reach the CouponMart authentication server. Please check your connection and try again."
      : fallbackMessage);

  return {
    status,
    message,
    errorCode: data?.error_code ?? null,
    retryAfter: typeof data?.retry_after === "number" ? data.retry_after : null,
    attemptsRemaining:
      typeof data?.attempts_remaining === "number" ? data.attempts_remaining : null,
    isNetworkError,
  };
}

export function maskEmailDisplay(email: string): string {
  const normalized = email.trim().toLowerCase();
  const atIndex = normalized.indexOf("@");
  if (atIndex <= 0) return "***";
  const local = normalized.slice(0, atIndex);
  const domain = normalized.slice(atIndex + 1);
  if (local.length <= 1) return `*@${domain}`;
  if (local.length === 2) return `${local[0]}*@${domain}`;
  return `${local.slice(0, 2)}${"*".repeat(Math.min(local.length - 2, 5))}@${domain}`;
}

const PENDING_EMAIL_KEY = "cm_pending_verification_email";
const PENDING_COOLDOWN_KEY = "cm_pending_resend_until";

export function setPendingVerification(email: string, resendCooldownSeconds = 60): void {
  if (typeof window === "undefined") return;
  try {
    const normalized = email.trim().toLowerCase();
    window.sessionStorage.setItem(PENDING_EMAIL_KEY, normalized);
    if (resendCooldownSeconds > 0) {
      const deadline = Date.now() + resendCooldownSeconds * 1000;
      window.sessionStorage.setItem(PENDING_COOLDOWN_KEY, String(deadline));
    }
  } catch {
    // Ignore storage unavailability (e.g., restricted privacy mode)
  }
}

export function updatePendingCooldown(resendCooldownSeconds: number): void {
  if (typeof window === "undefined") return;
  try {
    const deadline = Date.now() + Math.max(0, resendCooldownSeconds) * 1000;
    window.sessionStorage.setItem(PENDING_COOLDOWN_KEY, String(deadline));
  } catch {
    // Ignore storage unavailability
  }
}

export function getPendingVerification(): { email: string; cooldownUntilMs: number } | null {
  if (typeof window === "undefined") return null;
  try {
    const email = window.sessionStorage.getItem(PENDING_EMAIL_KEY);
    if (!email) return null;
    const rawDeadline = window.sessionStorage.getItem(PENDING_COOLDOWN_KEY);
    const parsedDeadline = rawDeadline ? Number(rawDeadline) : 0;
    return {
      email,
      cooldownUntilMs: Number.isFinite(parsedDeadline) ? parsedDeadline : 0,
    };
  } catch {
    return null;
  }
}

export function clearPendingVerification(): void {
  if (typeof window === "undefined") return;
  try {
    window.sessionStorage.removeItem(PENDING_EMAIL_KEY);
    window.sessionStorage.removeItem(PENDING_COOLDOWN_KEY);
  } catch {
    // Ignore storage unavailability
  }
}

export const OAUTH_ERROR_MESSAGES: Record<string, string> = {
  google_not_configured:
    "Google sign-in is not configured on the server yet. Please sign in with your email and password or contact an administrator.",
  discovery_unavailable:
    "Google OpenID Connect discovery is temporarily unavailable. Please try again shortly.",
  invalid_state:
    "Your Google sign-in session expired or could not be verified. Please try again.",
  access_denied: "Google sign-in was cancelled before authorization completed.",
  missing_code: "Google sign-in did not return an authorization code. Please try again.",
  token_exchange_failed:
    "Unable to exchange credentials with Google right now. Please try again.",
  invalid_token:
    "Google returned an invalid or unverifiable identity token. Please try again.",
  unverified_email:
    "Your Google account must have a verified email address before signing in to CouponMart.",
  account_restricted:
    "Your CouponMart account is suspended or disabled. Please contact support.",
  account_conflict:
    "This email address is already linked to a different Google account.",
  oauth_failed: "Google sign-in could not be completed. Please try again.",
};

export function getOAuthErrorMessage(code: string | null): string | null {
  if (!code) return null;
  return OAUTH_ERROR_MESSAGES[code] ?? OAUTH_ERROR_MESSAGES.oauth_failed;
}

export interface AuthProvidersStatus {
  google_oauth_enabled: boolean;
}

export function getSafePostAuthPath(candidate: string | null, fallback = ""): string {
  if (!candidate) return fallback;
  if (!candidate.startsWith("/") || candidate.startsWith("//")) return fallback;
  if (
    candidate.startsWith("/login") ||
    candidate.startsWith("/register") ||
    candidate.startsWith("/verify-email")
  ) {
    return fallback;
  }
  return candidate;
}

let inFlightRefreshPromise: Promise<AuthResponse> | null = null;
let logoutAbortController: AbortController | null = null;
const LOGOUT_REQUEST_TIMEOUT_MS = 5000;

function getApiBaseUrl(): string {
  return (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1").replace(/\/+$/, "");
}

async function executeRefreshRequest(): Promise<AuthResponse> {
  const runRequest = async () => {
    const response = await apiClient.post<AuthResponse>("/auth/refresh", {});
    return response.data;
  };

  if (typeof navigator !== "undefined" && typeof navigator.locks?.request === "function") {
    return navigator.locks.request("couponmart_auth_refresh", runRequest);
  }
  return runRequest();
}

export const authService = {
  abortPendingLogout(): void {
    if (logoutAbortController) {
      logoutAbortController.abort();
      logoutAbortController = null;
    }
  },

  async register(payload: RegisterPayload): Promise<RegisterResponse> {
    const response = await apiClient.post<RegisterResponse>("/auth/register", payload);
    return response.data;
  },

  async verifyEmail(payload: VerifyEmailPayload): Promise<VerifyEmailResponse> {
    const response = await apiClient.post<VerifyEmailResponse>("/auth/verify-email", payload);
    return response.data;
  },

  async resendVerification(payload: ResendVerificationPayload): Promise<ResendVerificationResponse> {
    const response = await apiClient.post<ResendVerificationResponse>(
      "/auth/resend-verification",
      payload
    );
    return response.data;
  },

  async login(payload: LoginPayload): Promise<AuthResponse> {
    this.abortPendingLogout();
    const response = await apiClient.post<AuthResponse>("/auth/login", payload);
    return response.data;
  },

  async refresh(): Promise<AuthResponse> {
    if (inFlightRefreshPromise) {
      return inFlightRefreshPromise;
    }
    inFlightRefreshPromise = executeRefreshRequest().finally(() => {
      inFlightRefreshPromise = null;
    });
    return inFlightRefreshPromise;
  },

  async logout(accessToken?: string | null): Promise<MessageResponse> {
    this.abortPendingLogout();
    const controller = typeof AbortController !== "undefined" ? new AbortController() : null;
    logoutAbortController = controller;
    const timeoutId =
      controller && typeof window !== "undefined"
        ? window.setTimeout(() => controller.abort(), LOGOUT_REQUEST_TIMEOUT_MS)
        : null;

    const headers: Record<string, string> = {
      "Content-Type": "application/json",
    };
    if (accessToken) {
      headers.Authorization = `Bearer ${accessToken}`;
    }

    try {
      const response = await fetch(`${getApiBaseUrl()}/auth/logout`, {
        method: "POST",
        credentials: "include",
        keepalive: true,
        headers,
        body: "{}",
        signal: controller?.signal,
      });

      if (!response.ok) {
        throw new Error(`Logout failed with status ${response.status}`);
      }

      const contentType = response.headers.get("content-type") || "";
      if (contentType.includes("application/json")) {
        return (await response.json()) as MessageResponse;
      }
      return { message: "Signed out successfully." };
    } finally {
      if (timeoutId !== null) {
        window.clearTimeout(timeoutId);
      }
      if (logoutAbortController === controller) {
        logoutAbortController = null;
      }
    }
  },

  async getMe(): Promise<UserProfile> {
    const response = await apiClient.get<UserProfile>("/auth/me");
    return response.data;
  },

  async updateProfile(fullName: string): Promise<UserProfile> {
    const response = await apiClient.patch<UserProfile>("/users/me", { full_name: fullName });
    return response.data;
  },

  async getDashboardPanel(panel: DashboardPanel): Promise<DashboardPanelResponse> {
    const response = await apiClient.get<DashboardPanelResponse>(`/dashboard/${panel}`);
    return response.data;
  },

  async getAuthProviders(): Promise<AuthProvidersStatus> {
    const response = await apiClient.get<AuthProvidersStatus>("/auth/providers");
    return response.data;
  },

  getGoogleLoginUrl(options?: { next?: string | null; source?: "login" | "register" }): string {
    const baseUrl = getApiBaseUrl();
    const params = new URLSearchParams();
    params.set("source", options?.source === "register" ? "register" : "login");
    const safeNext = getSafePostAuthPath(options?.next ?? null, "");
    if (safeNext) {
      params.set("next", safeNext);
    }
    return `${baseUrl}/auth/google/login?${params.toString()}`;
  },
};
