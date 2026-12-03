"use client";

import React, { useRef, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Button } from "@/components/ui/Button";
import { GoogleIcon } from "@/components/ui/GoogleIcon";
import {
  authService,
  extractApiError,
  getOAuthErrorMessage,
  getSafePostAuthPath,
  setPendingVerification,
} from "./authService";

type RegisterField = "fullName" | "email" | "password" | "confirmPassword";

interface FieldErrors {
  fullName?: string;
  email?: string;
  password?: string;
  confirmPassword?: string;
}

const PASSWORD_RULES = [
  { id: "len", label: "At least 8 characters", test: (v: string) => v.length >= 8 },
  { id: "upper", label: "One uppercase letter", test: (v: string) => /[A-Z]/.test(v) },
  { id: "lower", label: "One lowercase letter", test: (v: string) => /[a-z]/.test(v) },
  { id: "digit", label: "One number", test: (v: string) => /\d/.test(v) },
  { id: "special", label: "One special character", test: (v: string) => /[^A-Za-z0-9\s]/.test(v) },
] as const;

function validateSingleField(
  field: RegisterField,
  values: { fullName: string; email: string; password: string; confirmPassword: string }
): string | undefined {
  if (field === "fullName") {
    const trimmed = values.fullName.trim();
    if (!trimmed) return "Please enter your full name.";
    if (trimmed.length < 2) return "Full name must be at least 2 characters.";
    if (trimmed.length > 150) return "Full name must not exceed 150 characters.";
    return undefined;
  }

  if (field === "email") {
    const trimmed = values.email.trim();
    if (!trimmed) return "Please enter your email address.";
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmed)) {
      return "Enter an email address in the format you@example.com.";
    }
    return undefined;
  }

  if (field === "password") {
    const pw = values.password;
    if (!pw || !pw.trim()) return "Please create a password.";
    if (pw.length > 128) return "Password must not exceed 128 characters.";
    const failedRule = PASSWORD_RULES.find((r) => !r.test(pw));
    if (failedRule) return "Password does not meet all security requirements above.";
    return undefined;
  }

  if (field === "confirmPassword") {
    if (!values.confirmPassword) return "Please confirm your password.";
    if (values.confirmPassword !== values.password) return "Passwords do not match.";
    return undefined;
  }

  return undefined;
}

export function RegisterForm() {
  const router = useRouter();
  const searchParams = useSearchParams();

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const [errors, setErrors] = useState<FieldErrors>({});
  const [touched, setTouched] = useState<Partial<Record<RegisterField, boolean>>>({});
  const [liveAnnouncement, setLiveAnnouncement] = useState("");
  const [serverMessage, setServerMessage] = useState<{
    type: "error" | "info" | "success";
    text: string;
  } | null>(null);
  const [urlBannerDismissed, setUrlBannerDismissed] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [isGoogleLoading, setIsGoogleLoading] = useState(false);

  const nextParam = searchParams.get("next");
  const oauthErrorMessage = getOAuthErrorMessage(searchParams.get("oauth_error"));
  const activeBanner =
    serverMessage ??
    (!urlBannerDismissed && oauthErrorMessage
      ? { type: "error" as const, text: oauthErrorMessage }
      : null);

  const nameRef = useRef<HTMLInputElement>(null);
  const emailRef = useRef<HTMLInputElement>(null);
  const passwordRef = useRef<HTMLInputElement>(null);
  const confirmRef = useRef<HTMLInputElement>(null);

  const valuesSnapshot = (
    overrides?: Partial<{
      fullName: string;
      email: string;
      password: string;
      confirmPassword: string;
    }>
  ) => ({
    fullName: overrides?.fullName ?? fullName,
    email: overrides?.email ?? email,
    password: overrides?.password ?? password,
    confirmPassword: overrides?.confirmPassword ?? confirmPassword,
  });

  const handleBlur = (field: RegisterField) => {
    setTouched((prev) => ({ ...prev, [field]: true }));
    const err = validateSingleField(field, valuesSnapshot());
    setErrors((prev) => ({ ...prev, [field]: err }));
    if (err) {
      setLiveAnnouncement(err);
    }
  };

  const validateAll = (): boolean => {
    const vals = valuesSnapshot();
    const nextErrors: FieldErrors = {
      fullName: validateSingleField("fullName", vals),
      email: validateSingleField("email", vals),
      password: validateSingleField("password", vals),
      confirmPassword: validateSingleField("confirmPassword", vals),
    };
    setErrors(nextErrors);
    setTouched({ fullName: true, email: true, password: true, confirmPassword: true });

    const firstInvalid: [RegisterField, React.RefObject<HTMLInputElement | null>][] = [
      ["fullName", nameRef],
      ["email", emailRef],
      ["password", passwordRef],
      ["confirmPassword", confirmRef],
    ];

    for (const [key, ref] of firstInvalid) {
      if (nextErrors[key]) {
        setLiveAnnouncement(nextErrors[key] || "");
        ref.current?.focus();
        return false;
      }
    }
    return true;
  };

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (isLoading) return;
    setServerMessage(null);

    if (!validateAll()) {
      return;
    }

    setIsLoading(true);
    const normalizedEmail = email.trim().toLowerCase();
    const cleanedName = fullName.trim();

    try {
      const result = await authService.register({
        full_name: cleanedName,
        email: normalizedEmail,
        password,
        confirm_password: confirmPassword,
      });

      setPendingVerification(normalizedEmail, result.resend_cooldown_seconds);

      setServerMessage({
        type: "success",
        text: result.message,
      });

      router.push("/verify-email");
    } catch (err: unknown) {
      const parsed = extractApiError(
        err,
        "Could not create your account right now. Please try again."
      );
      setServerMessage({
        type: "error",
        text: parsed.message,
      });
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
      source: "register",
      next: safeNext || null,
    });
    window.location.assign(targetUrl);
  };

  return (
    <div className="bg-white/95 backdrop-blur-md rounded-[28px] border border-[#f1e5d8] p-6 sm:p-9 shadow-xl shadow-[#32190f]/5 w-full">
      <div aria-live="polite" className="visually-hidden">
        {liveAnnouncement}
      </div>

      <div className="text-center mb-6">
        <h2 className="text-[24px] sm:text-[27px] font-extrabold text-[#32190f] leading-tight tracking-tight">
          Create your CouponMart account
        </h2>
        <p className="text-[13.5px] text-[#7c6c62] mt-1.5 leading-snug">
          Register and confirm your email to start buying or selling coupons.
        </p>
      </div>

      {activeBanner && (
        <div
          role="alert"
          className={`mb-5 p-3.5 rounded-2xl text-[13px] leading-relaxed flex items-start gap-2.5 transition-all ${
            activeBanner.type === "error"
              ? "bg-[#fff1f0] border border-[#ffccc7] text-[#cf1322]"
              : activeBanner.type === "success"
              ? "bg-[#f6ffed] border border-[#b7eb8f] text-[#389e0d]"
              : "bg-[#fff7ed] border border-[#fed7aa] text-[#b45309]"
          }`}
        >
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

      <div className="relative flex items-center justify-center my-5">
        <div className="w-full border-t border-[#f1e5d8]" />
        <span className="absolute px-3 bg-white text-[12px] font-medium text-[#88796f] uppercase tracking-wider">
          or
        </span>
      </div>

      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        {/* Full Name */}
        <div>
          <label
            htmlFor="register-name"
            className="block text-[13px] font-semibold text-[#32190f] mb-1.5"
          >
            Full Name <span aria-hidden="true" className="text-[#e77a00]">*</span>
          </label>
          <div className="relative flex items-center">
            <span className="absolute left-3.5 text-[#88796f]/70 pointer-events-none">
              <svg aria-hidden="true" className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"
                />
              </svg>
            </span>
            <input
              ref={nameRef}
              id="register-name"
              name="full_name"
              type="text"
              autoComplete="name"
              enterKeyHint="next"
              required
              value={fullName}
              onChange={(e) => {
                const nextVal = e.target.value;
                setFullName(nextVal);
                if (errors.fullName || touched.fullName) {
                  setErrors((prev) => ({
                    ...prev,
                    fullName: validateSingleField("fullName", valuesSnapshot({ fullName: nextVal })),
                  }));
                }
              }}
              onBlur={() => handleBlur("fullName")}
              placeholder="Enter your full name"
              aria-invalid={Boolean(errors.fullName)}
              aria-describedby={errors.fullName ? "register-name-error" : undefined}
              className={`w-full pl-10 pr-4 py-2.5 min-h-[46px] text-base sm:text-[14px] bg-white border rounded-full outline-none text-[#32190f] placeholder:text-[#88796f]/50 transition-all ${
                errors.fullName
                  ? "border-red-400 focus:border-red-500 focus:ring-2 focus:ring-red-100"
                  : "border-[#f1e5d8] hover:border-[#fed7aa] focus:border-[#e77a00] focus:ring-2 focus:ring-[#fed7aa]"
              }`}
            />
          </div>
          {errors.fullName && (
            <p id="register-name-error" className="text-red-600 text-[12px] mt-1 ml-3 font-medium">
              {errors.fullName}
            </p>
          )}
        </div>

        {/* Email Address */}
        <div>
          <label
            htmlFor="register-email"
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
              id="register-email"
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
                const nextVal = e.target.value;
                setEmail(nextVal);
                if (errors.email) {
                  setErrors((prev) => ({
                    ...prev,
                    email: validateSingleField("email", valuesSnapshot({ email: nextVal })),
                  }));
                }
              }}
              onBlur={() => handleBlur("email")}
              placeholder="you@example.com"
              aria-invalid={Boolean(errors.email)}
              aria-describedby={errors.email ? "register-email-error" : undefined}
              className={`w-full pl-10 pr-4 py-2.5 min-h-[46px] text-base sm:text-[14px] bg-white border rounded-full outline-none text-[#32190f] placeholder:text-[#88796f]/50 transition-all ${
                errors.email
                  ? "border-red-400 focus:border-red-500 focus:ring-2 focus:ring-red-100"
                  : "border-[#f1e5d8] hover:border-[#fed7aa] focus:border-[#e77a00] focus:ring-2 focus:ring-[#fed7aa]"
              }`}
            />
          </div>
          {errors.email && (
            <p id="register-email-error" className="text-red-600 text-[12px] mt-1 ml-3 font-medium">
              {errors.email}
            </p>
          )}
        </div>

        {/* Create Password */}
        <div>
          <label
            htmlFor="register-password"
            className="block text-[13px] font-semibold text-[#32190f] mb-1"
          >
            Create Password <span aria-hidden="true" className="text-[#e77a00]">*</span>
          </label>
          <ul
            id="register-password-rules"
            className="grid grid-cols-2 gap-x-2 gap-y-0.5 text-[11.5px] mb-2 text-[#7c6c62]"
          >
            {PASSWORD_RULES.map((rule) => {
              const met = rule.test(password);
              return (
                <li
                  key={rule.id}
                  className={`flex items-center gap-1 ${
                    password.length > 0 && met ? "text-[#389e0d] font-medium" : ""
                  }`}
                >
                  <span aria-hidden="true">{password.length > 0 && met ? "✓" : "•"}</span>
                  <span>{rule.label}</span>
                </li>
              );
            })}
          </ul>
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
              id="register-password"
              name="password"
              type={showPassword ? "text" : "password"}
              autoComplete="new-password"
              enterKeyHint="next"
              required
              minLength={8}
              value={password}
              onChange={(e) => {
                const nextVal = e.target.value;
                setPassword(nextVal);
                if (errors.password) {
                  setErrors((prev) => ({
                    ...prev,
                    password: validateSingleField("password", valuesSnapshot({ password: nextVal })),
                  }));
                }
                if (touched.confirmPassword || errors.confirmPassword) {
                  setErrors((prev) => ({
                    ...prev,
                    confirmPassword: validateSingleField(
                      "confirmPassword",
                      valuesSnapshot({ password: nextVal })
                    ),
                  }));
                }
              }}
              onBlur={() => handleBlur("password")}
              placeholder="Create a strong password"
              aria-invalid={Boolean(errors.password)}
              aria-describedby={
                errors.password
                  ? "register-password-rules register-password-error"
                  : "register-password-rules"
              }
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
              aria-describedby="register-password-toggle-warning"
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
            <span id="register-password-toggle-warning" className="visually-hidden">
              Warning: showing your password will display it on the screen.
            </span>
          </div>
          {errors.password && (
            <p id="register-password-error" className="text-red-600 text-[12px] mt-1 ml-3 font-medium">
              {errors.password}
            </p>
          )}
        </div>

        {/* Confirm Password */}
        <div>
          <label
            htmlFor="register-confirm-password"
            className="block text-[13px] font-semibold text-[#32190f] mb-1.5"
          >
            Confirm Password <span aria-hidden="true" className="text-[#e77a00]">*</span>
          </label>
          <div className="relative flex items-center">
            <span className="absolute left-3.5 text-[#88796f]/70 pointer-events-none">
              <svg aria-hidden="true" className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"
                />
              </svg>
            </span>
            <input
              ref={confirmRef}
              id="register-confirm-password"
              name="confirm_password"
              type={showConfirmPassword ? "text" : "password"}
              autoComplete="new-password"
              enterKeyHint="done"
              required
              value={confirmPassword}
              onChange={(e) => {
                const nextVal = e.target.value;
                setConfirmPassword(nextVal);
                if (errors.confirmPassword) {
                  setErrors((prev) => ({
                    ...prev,
                    confirmPassword: validateSingleField(
                      "confirmPassword",
                      valuesSnapshot({ confirmPassword: nextVal })
                    ),
                  }));
                }
              }}
              onBlur={() => handleBlur("confirmPassword")}
              placeholder="Re-enter your password"
              aria-invalid={Boolean(errors.confirmPassword)}
              aria-describedby={errors.confirmPassword ? "register-confirm-error" : undefined}
              className={`w-full pl-10 pr-11 py-2.5 min-h-[46px] text-base sm:text-[14px] bg-white border rounded-full outline-none text-[#32190f] placeholder:text-[#88796f]/50 transition-all ${
                errors.confirmPassword
                  ? "border-red-400 focus:border-red-500 focus:ring-2 focus:ring-red-100"
                  : "border-[#f1e5d8] hover:border-[#fed7aa] focus:border-[#e77a00] focus:ring-2 focus:ring-[#fed7aa]"
              }`}
            />
            <button
              type="button"
              onClick={() => setShowConfirmPassword((prev) => !prev)}
              aria-pressed={showConfirmPassword}
              aria-label={showConfirmPassword ? "Hide confirmation password" : "Show confirmation password"}
              className="absolute right-3.5 text-[#88796f]/70 hover:text-[#e77a00] p-1.5 rounded-full transition-colors focus:outline-none"
            >
              {showConfirmPassword ? (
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
          {errors.confirmPassword && (
            <p id="register-confirm-error" className="text-red-600 text-[12px] mt-1 ml-3 font-medium">
              {errors.confirmPassword}
            </p>
          )}
        </div>

        <Button
          type="submit"
          variant="primary"
          size="lg"
          fullWidth
          disabled={isLoading}
          className="rounded-full h-[48px] text-[15px] shadow-sm shadow-[#e77a00]/25 mt-3"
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
              <span>Creating Account...</span>
            </span>
          ) : (
            "Create Account"
          )}
        </Button>
      </form>

      <div className="text-center mt-5 text-[13.5px] text-[#7c6c62]">
        Already have an account?{" "}
        <Link
          href="/login"
          className="font-semibold text-[#e77a00] hover:text-[#ff8a00] hover:underline transition-colors"
        >
          Sign In
        </Link>
      </div>

      <p className="text-center text-[11.5px] text-[#88796f]/80 mt-4 leading-relaxed">
        By creating an account, you agree to our{" "}
        <Link href="/#how-it-works" className="font-semibold text-[#32190f] hover:text-[#e77a00] underline">
          Terms of Service
        </Link>{" "}
        and{" "}
        <Link href="/#how-it-works" className="font-semibold text-[#32190f] hover:text-[#e77a00] underline">
          Privacy Policy
        </Link>
        .
      </p>
    </div>
  );
}
