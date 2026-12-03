"use client";

import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { configureApiAuth } from "@/services/api";
import { authService, extractApiError, UserProfile } from "./authService";

export type AuthFailureReason = "session_revoked" | "session_expired" | "account_inactive" | null;

function mapRefreshErrorToReason(errorCode: string | null): AuthFailureReason {
  if (errorCode === "SESSION_REVOKED") return "session_revoked";
  if (errorCode === "SESSION_EXPIRED" || errorCode === "INVALID_SESSION") return "session_expired";
  if (errorCode === "ACCOUNT_INACTIVE") return "account_inactive";
  return null;
}

interface AuthContextValue {
  user: UserProfile | null;
  accessToken: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  isLoggingOut: boolean;
  sessionResetKey: number;
  authErrorReason: AuthFailureReason;
  setSession: (accessToken: string, user: UserProfile) => void;
  clearSession: () => void;
  refreshSession: () => Promise<string | null>;
  logout: () => Promise<void>;
  finishLogout: () => void;
  updateUser: (user: UserProfile) => void;
}

const LOGOUT_UI_MAX_WAIT_MS = 450;
const LOGOUT_FLAG_RESET_FALLBACK_MS = 4000;
const LOGOUT_NAVIGATION_FALLBACK_MS = 900;

/**
 * Redirect cleanly to the login page after logout, falling back to hard
 * location replacement only if the client router stays stuck on the origin route.
 */
export function navigateToLoggedOutLogin(
  router: { replace: (href: string) => void },
  target = "/login?loggedOut=1"
): void {
  const originHref =
    typeof window !== "undefined" ? `${window.location.pathname}${window.location.search}` : "";

  router.replace(target);

  if (typeof window !== "undefined") {
    window.setTimeout(() => {
      const currentHref = `${window.location.pathname}${window.location.search}`;
      if (window.location.pathname !== "/login" && currentHref === originHref) {
        window.location.replace(target);
      }
    }, LOGOUT_NAVIGATION_FALLBACK_MS);
  }
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isLoggingOut, setIsLoggingOut] = useState(false);
  const [sessionResetKey, setSessionResetKey] = useState(0);
  const [authErrorReason, setAuthErrorReason] = useState<AuthFailureReason>(null);

  const tokenRef = useRef<string | null>(null);
  const authEpochRef = useRef(0);
  const isLoggingOutRef = useRef(false);
  const logoutPromiseRef = useRef<Promise<void> | null>(null);
  const logoutResetTimerRef = useRef<number | null>(null);
  const authChannelRef = useRef<BroadcastChannel | null>(null);

  const clearLogoutResetTimer = useCallback(() => {
    if (logoutResetTimerRef.current !== null && typeof window !== "undefined") {
      window.clearTimeout(logoutResetTimerRef.current);
      logoutResetTimerRef.current = null;
    }
  }, []);

  const finishLogout = useCallback(() => {
    clearLogoutResetTimer();
    isLoggingOutRef.current = false;
    setIsLoggingOut(false);
  }, [clearLogoutResetTimer]);

  const setSession = useCallback(
    (nextToken: string, nextUser: UserProfile) => {
      clearLogoutResetTimer();
      authService.abortPendingLogout();
      authEpochRef.current += 1;
      isLoggingOutRef.current = false;
      setIsLoggingOut(false);
      tokenRef.current = nextToken;
      setAccessToken(nextToken);
      setUser(nextUser);
      setAuthErrorReason(null);
    },
    [clearLogoutResetTimer]
  );

  const clearSessionState = useCallback((forceResetKey = false) => {
    const hadToken = Boolean(tokenRef.current);
    tokenRef.current = null;
    setAccessToken(null);
    setUser(null);
    if (hadToken || forceResetKey) {
      setSessionResetKey((prev) => prev + 1);
    }
  }, []);

  const clearSession = useCallback(() => {
    clearSessionState(false);
  }, [clearSessionState]);

  const updateUser = useCallback((nextUser: UserProfile) => {
    setUser(nextUser);
  }, []);

  const refreshSession = useCallback(async (): Promise<string | null> => {
    if (isLoggingOutRef.current) {
      return null;
    }
    const epoch = authEpochRef.current;
    try {
      const data = await authService.refresh();
      if (epoch !== authEpochRef.current || isLoggingOutRef.current) {
        return null;
      }
      tokenRef.current = data.access_token;
      setAccessToken(data.access_token);
      setUser(data.user);
      setAuthErrorReason(null);
      return data.access_token;
    } catch (err: unknown) {
      if (epoch !== authEpochRef.current || isLoggingOutRef.current) {
        return null;
      }
      const parsed = extractApiError(err, "");
      clearSessionState(false);
      setAuthErrorReason(mapRefreshErrorToReason(parsed.errorCode));
      return null;
    }
  }, [clearSessionState]);

  const logout = useCallback(async (): Promise<void> => {
    if (logoutPromiseRef.current) {
      return logoutPromiseRef.current;
    }
    if (isLoggingOutRef.current) {
      return Promise.resolve();
    }

    const promise = (async () => {
      authEpochRef.current += 1;
      isLoggingOutRef.current = true;
      setIsLoggingOut(true);

      clearLogoutResetTimer();
      if (typeof window !== "undefined") {
        logoutResetTimerRef.current = window.setTimeout(() => {
          isLoggingOutRef.current = false;
          setIsLoggingOut(false);
          logoutResetTimerRef.current = null;
        }, LOGOUT_FLAG_RESET_FALLBACK_MS);
      }

      const tokenSnapshot = tokenRef.current;
      clearSessionState(true);
      setAuthErrorReason(null);

      try {
        authChannelRef.current?.postMessage({ type: "LOGOUT" });
      } catch {
        // Ignore BroadcastChannel unavailability
      }

      const backendLogoutPromise = authService.logout(tokenSnapshot).catch(() => {
        // Backend logout errors or network failures must never trap the user on protected views
      });

      await Promise.race([
        backendLogoutPromise,
        new Promise<void>((resolve) => {
          setTimeout(resolve, LOGOUT_UI_MAX_WAIT_MS);
        }),
      ]);
    })().finally(() => {
      logoutPromiseRef.current = null;
    });

    logoutPromiseRef.current = promise;
    return promise;
  }, [clearLogoutResetTimer, clearSessionState]);

  useEffect(() => {
    configureApiAuth({
      getAccessToken: () => tokenRef.current,
      refreshAccessToken: refreshSession,
      onAuthFailure: clearSession,
    });
    return () => configureApiAuth(null);
  }, [refreshSession, clearSession]);

  useEffect(() => {
    if (typeof window === "undefined" || typeof BroadcastChannel === "undefined") {
      return;
    }
    const channel = new BroadcastChannel("couponmart_auth");
    authChannelRef.current = channel;
    channel.onmessage = (event: MessageEvent<{ type?: string }>) => {
      if (event.data?.type === "LOGOUT") {
        authEpochRef.current += 1;
        clearSessionState(true);
        setAuthErrorReason(null);
      }
    };
    return () => {
      channel.close();
      if (authChannelRef.current === channel) {
        authChannelRef.current = null;
      }
    };
  }, [clearSessionState]);

  useEffect(() => {
    if (typeof window === "undefined") {
      return;
    }
    const handlePageShow = (event: PageTransitionEvent) => {
      if (!event.persisted || isLoggingOutRef.current) {
        return;
      }
      void refreshSession();
    };
    window.addEventListener("pageshow", handlePageShow);
    return () => {
      window.removeEventListener("pageshow", handlePageShow);
    };
  }, [refreshSession]);

  useEffect(() => {
    return () => {
      clearLogoutResetTimer();
    };
  }, [clearLogoutResetTimer]);

  useEffect(() => {
    let active = true;
    const epoch = authEpochRef.current;

    const hasSessionHint =
      typeof document !== "undefined" &&
      /(?:^|;\s*)cm_has_session=1(?:;|$)/.test(document.cookie);
    const currentPath = typeof window !== "undefined" ? window.location.pathname : "";
    const isProtectedOrAccountPath = /^\/(dashboard|checkout|auth)(\/|$)/.test(currentPath);

    (async () => {
      try {
        if (!hasSessionHint && !isProtectedOrAccountPath) {
          await Promise.resolve();
          return;
        }
        const data = await authService.refresh();
        if (active && epoch === authEpochRef.current && !isLoggingOutRef.current) {
          tokenRef.current = data.access_token;
          setAccessToken(data.access_token);
          setUser(data.user);
          setAuthErrorReason(null);
        }
      } catch (err: unknown) {
        if (active && epoch === authEpochRef.current && !isLoggingOutRef.current) {
          const parsed = extractApiError(err, "");
          clearSessionState(false);
          setAuthErrorReason(mapRefreshErrorToReason(parsed.errorCode));
        }
      } finally {
        if (active) {
          setIsLoading(false);
        }
      }
    })();
    return () => {
      active = false;
    };
  }, [clearSessionState]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      accessToken,
      isAuthenticated: Boolean(accessToken && user),
      isLoading,
      isLoggingOut,
      sessionResetKey,
      authErrorReason,
      setSession,
      clearSession,
      refreshSession,
      logout,
      finishLogout,
      updateUser,
    }),
    [
      user,
      accessToken,
      isLoading,
      isLoggingOut,
      sessionResetKey,
      authErrorReason,
      setSession,
      clearSession,
      refreshSession,
      logout,
      finishLogout,
      updateUser,
    ]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within an AuthProvider.");
  }
  return ctx;
}
