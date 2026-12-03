"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Button } from "@/components/ui/Button";
import { GoogleIcon } from "@/components/ui/GoogleIcon";
import { useAuth } from "./AuthContext";
import {
  authService,
  extractApiError,
  getOAuthErrorMessage,
  getSafePostAuthPath,
  setPendingVerification,
} from "./authService";

export function LoginForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { user, isAuthenticated, isLoading: authLoading, setSession } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [rememberMe, setRememberMe] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  const [errors, setErrors] = useState<{ email?: string; password?: string }>({});
  const [serverMessage, setServerMessage] = useState<{
    type: "error" | "info" | "success";
    text: string;
    showVerifyAction?: boolean;
  } | null>(null);
  const [urlBannerDismissed, setUrlBannerDismissed] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [isGoogleLoading, setIsGoogleLoading] = useState(false);

  const emailRef = useRef<HTMLInputElement>(null);
  const passwordRef = useRef<HTMLInputElement>(null);

  const nextParam = searchParams.get("next");
  const verifiedFlag = searchParams.get("verified");
  const loggedOutFlag = searchParams.get("loggedOut");
  const reasonFlag = searchParams.get("reason");
  const oauthErrorMessage = getOAuthErrorMessage(searchParams.get("oauth_error"));

  const urlBanner: {
    type: "error" | "info" | "success";
    text: string;
    showVerifyAction?: boolean;
  } | null = urlBannerDismissed
    ? null
    : oauthErrorMessage
    ? {
        type: "error",
        text: oauthErrorMessage,
      }
    : verifiedFlag === "1"
    ? {
        type: "success",
        text: "Your email address is verified! Sign in below to access your CouponMart account.",
      }
    : loggedOutFlag === "1"
    ? {
        type: "info",
        text: "You have been signed out securely.",
      }
    : reasonFlag === "session_revoked"
    ? {
        type: "error",
        text: "Your session was invalidated or revoked for security. Please sign in again.",
      }
    : reasonFlag === "session_expired"
    ? {
        type: "info",
        text: "Your session expired. Please sign in again.",
      }
    : reasonFlag === "account_inactive"
    ? {
        type: "error",
        text: "Your account is currently suspended, disabled, or inactive. Please contact support.",
      }
    : reasonFlag === "checkout_auth"
    ? {
        type: "info",
        text: "Sign in to continue to checkout. Any items in your guest cart will be restored automatically.",
      }
    : null;

  const activeBanner = serverMessage ?? urlBanner;

  useEffect(() => {
    if (!authLoading && isAuthenticated && user) {
      const target = getSafePostAuthPath(nextParam, user.dashboard_route || "/dashboard");
      router.replace(target);
    }
  }, [authLoading, isAuthenticated, user, nextParam, router]);

  const validate = (): boolean => {
    const nextErrors: { email?: string; password?: string } = {};

    if (!email.trim()) {
      nextErrors.email = "Please enter your email address.";
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      nextErrors.email = "Enter an email address in the format you@example.com.";
    }

    if (!password) {
      nextErrors.password = "Please enter your password.";
    }

    setErrors(nextErrors);
    if (nextErrors.email) {
      emailRef.current?.focus();
      return false;
    }
    if (nextErrors.password) {
      passwordRef.current?.focus();
      return false;
    }
    return true;
  };

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (isLoading) return;
    setServerMessage(null);

    if (!validate()) {
      return;
    }

    setIsLoading(true);
    const normalizedEmail = email.trim().toLowerCase();

    try {
      const result = await authService.login({
        email: normalizedEmail,
        password,
        remember_me: rememberMe,
      });

      setSession(result.access_token, result.user);
      setServerMessage({
        type: "success",
        text: result.message || "Signed in successfully. Redirecting...",
      });

      const target = getSafePostAuthPath(nextParam, result.user.dashboard_route || "/dashboard");
      router.push(target);
    } catch (err: unknown) {
      const parsed = extractApiError(
        err,
        "Invalid email or password. Please verify your credentials and try again."
      );

      if (parsed.errorCode === "EMAIL_NOT_VERIFIED") {
        setPendingVerification(normalizedEmail, 0);
        setServerMessage({
          type: "info",
          text: parsed.message,
          showVerifyAction: true,
        });
      } else {
        setServerMessage({
          type: "error",
          text: parsed.message,
        });
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleGoogleClick = () => {
    if (isLoading || isGoogleLoading) return;
    setServerMessage(null);
    setIsGoogleLoading(true);
    const safeNext = getSafePostAuthPath(nextParam, "");
    const targetUrl = authService.getGoogleLoginUrl({
      source: "login",
      next: safeNext || null,
    });
    window.location.assign(targetUrl);
  };

  const handleForgotPassword = () => {
    setServerMessage({
      type: "info",
      text: "Self-service password reset is not yet enabled in Phase 1. Contact support@couponmart.com for assistance.",
    });
  };

  return (
    <div className="bg-white/95 backdrop-blur-md rounded-[28px] border border-[#f1e5d8] p-6 sm:p-9 shadow-xl shadow-[#32190f]/5 w-full">
      <div className="text-center mb-6">
        <h2 className="text-[24px] sm:text-[27px] font-extrabold text-[#32190f] leading-tight tracking-tight">
          Sign In to Your Account
        </h2>
        <p className="text-[13.5px] text-[#7c6c62] mt-1.5 leading-snug">
          Access your coupons, orders, and account workspace.
        </p>
      </div>

      {activeBanner && (
        <div
          role="alert"
          className={`mb-5 p-3.5 rounded-2xl text-[13px] leading-relaxed flex flex-col gap-2 transition-all ${
            activeBanner.type === "error"
              ? "bg-[#fff1f0] border border-[#ffccc7] text-[#cf1322]"
              : activeBanner.type === "success"
              ? "bg-[#f6ffed] border border-[#b7eb8f] text-[#389e0d]"
              : "bg-[#fff7ed] border border-[#fed7aa] text-[#b45309]"
          }`}
        >
          <div className="flex items-start gap-2.5">
            <svg
              aria-hidden="true"
              className="w-4 h-4 shrink-0 mt-0.5"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              {activeBanner.type === "error" ? (
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                />
              ) : activeBanner.type === "success" ? (
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
              ) : (
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                />
              )}
            </svg>
            <span className="flex-1 font-medium">{activeBanner.text}</span>
            <button
              type="button"
              onClick={() => {
                setServerMessage(null);
                setUrlBannerDismissed(true);
              }}
              className="text-current opacity-60 hover:opacity-100 p-0.5"
              aria-label="Dismiss alert"
            >
              <svg aria-hidden="true" className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
          {activeBanner.showVerifyAction && (
            <div className="pl-6">
              <Link
                href="/verify-email"
                className="inline-flex items-center gap-1 text-[12.5px] font-bold text-[#e77a00] hover:underline"
              >
                Verify your email now →
              </Link>
            </div>
          )}
        </div>
      )}

      <button
        type="button"
        disabled={isLoading || isGoogleLoading}
        onClick={handleGoogleClick}
        className="w-full h-12 rounded-full border border-[#f1e5d8] hover:border-[#fed7aa] bg-white hover:bg-[#fff7ed] active:bg-[#ffedd5] disabled:opacity-60 flex items-center justify-center gap-3 text-[#32190f] font-semibold text-[14.5px] shadow-2xs transition-all duration-150 select-none group"
      >
        <GoogleIcon className="w-5 h-5 group-hover:scale-105 transition-transform" />
        <span>{isGoogleLoading ? "Connecting to Google..." : "Continue with Google"}</span>
      </button>

      <div className="relative flex items-center justify-center my-6">
        <div className="w-full border-t border-[#f1e5d8]" />
        <span className="absolute px-3 bg-white text-[12px] font-medium text-[#88796f] uppercase tracking-wider">
          or
        </span>
      </div>

      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <div>
          <label
            htmlFor="login-email"
            className="block text-[13px] font-semibold text-[#32190f] mb-1.5"
          >
            Email Address <span aria-hidden="true" className="text-[#e77a00]">*</span>
          </label>
          <div className="relative flex items-center">
            <span className="absolute left-3.5 text-[#88796f]/70 pointer-events-none">
              <svg aria-hidden="true" className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
                />
              </svg>
            </span>
            <input
              ref={emailRef}
              id="login-email"
              name="email"
              type="email"
              autoComplete="email"
              spellCheck={false}
              autoCapitalize="none"
              autoCorrect="off"
              enterKeyHint="next"
              required
              value={email}
              onChange={(e) => {
                setEmail(e.target.value);
                if (errors.email) setErrors((prev) => ({ ...prev, email: undefined }));
              }}
              placeholder="you@example.com"
              aria-invalid={Boolean(errors.email)}
              aria-describedby={errors.email ? "login-email-error" : undefined}
              className={`w-full pl-10 pr-4 py-2.5 min-h-[46px] text-base sm:text-[14px] bg-white border rounded-full outline-none text-[#32190f] placeholder:text-[#88796f]/50 transition-all ${
                errors.email
                  ? "border-red-400 focus:border-red-500 focus:ring-2 focus:ring-red-100"
                  : "border-[#f1e5d8] hover:border-[#fed7aa] focus:border-[#e77a00] focus:ring-2 focus:ring-[#fed7aa]"
              }`}
            />
          </div>
          {errors.email && (
            <p id="login-email-error" className="text-red-600 text-[12px] mt-1 ml-3 font-medium">
              {errors.email}
            </p>
          )}
        </div>

        <div>
          <label
            htmlFor="login-password"
            className="block text-[13px] font-semibold text-[#32190f] mb-1.5"
          >
            Password <span aria-hidden="true" className="text-[#e77a00]">*</span>
          </label>
          <div className="relative flex items-center">
            <span className="absolute left-3.5 text-[#88796f]/70 pointer-events-none">
              <svg aria-hidden="true" className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"
                />
              </svg>
            </span>
            <input
              ref={passwordRef}
              id="login-password"
              name="password"
              type={showPassword ? "text" : "password"}
              autoComplete="current-password"
              enterKeyHint="done"
              required
              value={password}
              onChange={(e) => {
                setPassword(e.target.value);
                if (errors.password) setErrors((prev) => ({ ...prev, password: undefined }));
              }}
              placeholder="Enter your password"
              aria-invalid={Boolean(errors.password)}
              aria-describedby={errors.password ? "login-password-error" : undefined}
              className={`w-full pl-10 pr-11 py-2.5 min-h-[46px] text-base sm:text-[14px] bg-white border rounded-full outline-none text-[#32190f] placeholder:text-[#88796f]/50 transition-all ${
                errors.password
                  ? "border-red-400 focus:border-red-500 focus:ring-2 focus:ring-red-100"
                  : "border-[#f1e5d8] hover:border-[#fed7aa] focus:border-[#e77a00] focus:ring-2 focus:ring-[#fed7aa]"
              }`}
            />
            <button
              type="button"
              onClick={() => setShowPassword((prev) => !prev)}
              aria-pressed={showPassword}
              aria-label={showPassword ? "Hide password" : "Show password"}
              className="absolute right-3.5 text-[#88796f]/70 hover:text-[#e77a00] p-1.5 rounded-full transition-colors focus:outline-none"
            >
              {showPassword ? (
                <svg aria-hidden="true" className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.88 9.88l-3.29-3.29m7.532 7.532l3.29 3.29M3 3l18 18"
                  />
                </svg>
              ) : (
                <svg aria-hidden="true" className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
                  />
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"
                  />
                </svg>
              )}
            </button>
          </div>
          {errors.password && (
            <p id="login-password-error" className="text-red-600 text-[12px] mt-1 ml-3 font-medium">
              {errors.password}
            </p>
          )}
        </div>

        <div className="flex items-center justify-between text-[13px] pt-1 pb-1">
          <label className="inline-flex items-center gap-2 cursor-pointer select-none text-[#7c6c62] hover:text-[#32190f] transition-colors">
            <input
              type="checkbox"
              checked={rememberMe}
              onChange={(e) => setRememberMe(e.target.checked)}
              className="w-4 h-4 rounded border-[#f1e5d8] text-[#e77a00] focus:ring-[#e77a00] accent-[#e77a00] cursor-pointer"
            />
            <span>Remember me</span>
          </label>

          <button
            type="button"
            onClick={handleForgotPassword}
            className="text-[#e77a00] hover:text-[#ff8a00] font-semibold transition-colors focus:outline-none"
          >
            Forgot password?
          </button>
        </div>

        <Button
          type="submit"
          variant="primary"
          size="lg"
          fullWidth
          disabled={isLoading || authLoading}
          className="rounded-full h-[48px] text-[15px] shadow-sm shadow-[#e77a00]/25 mt-2"
        >
          {isLoading ? (
            <span className="inline-flex items-center gap-2">
              <svg aria-hidden="true" className="animate-spin w-4 h-4 text-white" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path
                  className="opacity-75"
                  fill="currentColor"
                  d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                />
              </svg>
              <span>Signing In...</span>
            </span>
          ) : (
            "Sign In"
          )}
        </Button>
      </form>

      <div className="text-center mt-6 text-[13.5px] text-[#7c6c62]">
        New to CouponMart?{" "}
        <Link
          href="/register"
          className="font-semibold text-[#e77a00] hover:text-[#ff8a00] hover:underline transition-colors"
        >
          Create an account
        </Link>
      </div>
    </div>
  );
}
