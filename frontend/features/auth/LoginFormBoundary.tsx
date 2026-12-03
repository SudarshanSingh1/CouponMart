"use client";

import { useEffect } from "react";
import { useAuth } from "./AuthContext";
import { LoginForm } from "./LoginForm";

/**
 * Resets transient LoginForm state after session teardown or logout so Next.js
 * router caching never preserves prior credentials or post-login notices.
 */
export function LoginFormBoundary() {
  const { sessionResetKey, isLoggingOut, isAuthenticated, finishLogout } = useAuth();

  useEffect(() => {
    if (isLoggingOut && !isAuthenticated) {
      finishLogout();
    }
  }, [isLoggingOut, isAuthenticated, finishLogout]);

  return <LoginForm key={sessionResetKey} />;
}
