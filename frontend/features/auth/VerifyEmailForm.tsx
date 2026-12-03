"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/Button";
import {
  authService,
  clearPendingVerification,
  extractApiError,
  getPendingVerification,
  maskEmailDisplay,
  setPendingVerification,
  updatePendingCooldown,
} from "./authService";

export function VerifyEmailForm() {
  const router = useRouter();

  const [email, setEmail] = useState("");
  const [editingEmail, setEditingEmail] = useState(false);
  const [code, setCode] = useState("");
  const [cooldownSeconds, setCooldownSeconds] = useState(0);
  const [isVerifying, setIsVerifying] = useState(false);
  const [isResending, setIsResending] = useState(false);
  const [isVerified, setIsVerified] = useState(false);

  const [fieldErrors, setFieldErrors] = useState<{ email?: string; code?: string }>({});
  const [statusMessage, setStatusMessage] = useState<{
    type: "error" | "info" | "success";
    text: string;
  } | null>(null);

  const emailInputRef = useRef<HTMLInputElement>(null);
  const otpInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    let cancelled = false;
    queueMicrotask(() => {
      if (cancelled) return;
      const pending = getPendingVerification();
      if (pending?.email) {
        setEmail(pending.email);
        const remaining = Math.max(0, Math.ceil((pending.cooldownUntilMs - Date.now()) / 1000));
        setCooldownSeconds(remaining);
        setEditingEmail(false);
      } else {
        setEditingEmail(true);
      }
    });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (cooldownSeconds <= 0) return;
    const timer = window.setInterval(() => {
      setCooldownSeconds((prev) => (prev <= 1 ? 0 : prev - 1));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [cooldownSeconds]);

  const normalizedEmail = email.trim().toLowerCase();
  const hasValidEmail = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(normalizedEmail);
  const maskedEmail = hasValidEmail ? maskEmailDisplay(normalizedEmail) : "";

  const handleOtpChange = (raw: string) => {
    const digitsOnly = raw.replace(/\D/g, "").slice(0, 6);
    setCode(digitsOnly);
    if (fieldErrors.code && /^\d{6}$/.test(digitsOnly)) {
      setFieldErrors((prev) => ({ ...prev, code: undefined }));
    }
  };

  const handleVerifySubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (isVerifying || isResending || isVerified) return;
    setStatusMessage(null);

    const nextErrors: { email?: string; code?: string } = {};
    if (!normalizedEmail || !hasValidEmail) {
      nextErrors.email = "Enter the email address you registered with.";
    }
    if (!/^\d{6}$/.test(code)) {
      nextErrors.code = "Enter the 6-digit numeric verification code from your email.";
    }

    setFieldErrors(nextErrors);
    if (nextErrors.email) {
      setEditingEmail(true);
      emailInputRef.current?.focus();
      return;
    }
    if (nextErrors.code) {
      otpInputRef.current?.focus();
      return;
    }

    setIsVerifying(true);
    try {
      const result = await authService.verifyEmail({
        email: normalizedEmail,
        code,
      });

      clearPendingVerification();
      setIsVerified(true);
      setStatusMessage({
        type: "success",
        text: result.message || "Email verified! Redirecting you to Sign In...",
      });

      window.setTimeout(() => {
        router.push("/login?verified=1");
      }, 900);
    } catch (err: unknown) {
      const parsed = extractApiError(
        err,
        "Verification failed. Please double-check your 6-digit code and try again."
      );
      setStatusMessage({
        type: "error",
        text: parsed.message,
      });
    } finally {
      setIsVerifying(false);
    }
  };

  const handleResend = async () => {
    if (isResending || isVerifying || isVerified || cooldownSeconds > 0) return;
    setStatusMessage(null);

    if (!normalizedEmail || !hasValidEmail) {
      setFieldErrors({ email: "Please enter a valid email address before resending." });
      setEditingEmail(true);
      emailInputRef.current?.focus();
      return;
    }

    setIsResending(true);
    try {
      const result = await authService.resendVerification({ email: normalizedEmail });
      setPendingVerification(normalizedEmail, result.resend_cooldown_seconds);
      setCooldownSeconds(result.resend_cooldown_seconds);
      setCode("");
      setFieldErrors({});
      setStatusMessage({
        type: "info",
        text: result.message,
      });
      otpInputRef.current?.focus();
    } catch (err: unknown) {
      const parsed = extractApiError(err, "Unable to resend verification code right now.");
      if (parsed.retryAfter && parsed.retryAfter > 0) {
        updatePendingCooldown(parsed.retryAfter);
        setCooldownSeconds(parsed.retryAfter);
      }
      setStatusMessage({
        type: "error",
        text: parsed.message,
      });
    } finally {
      setIsResending(false);
    }
  };

  return (
    <div className="bg-white/95 backdrop-blur-md rounded-[28px] border border-[#f1e5d8] p-6 sm:p-9 shadow-xl shadow-[#32190f]/5 w-full">
      <div className="text-center mb-6">
        <div className="mx-auto w-12 h-12 rounded-2xl bg-[#fff7ed] border border-[#fed7aa] flex items-center justify-center mb-3.5 text-[#e77a00]">
          <svg aria-hidden="true" className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
            />
          </svg>
        </div>

        <h1 className="text-[24px] sm:text-[27px] font-extrabold text-[#32190f] leading-tight tracking-tight">
          Check your email
        </h1>
        {hasValidEmail && !editingEmail ? (
          <p className="text-[13.5px] text-[#7c6c62] mt-2 leading-relaxed">
            We sent a 6-digit confirmation code to{" "}
            <strong className="text-[#32190f] font-semibold">{maskedEmail}</strong>.
          </p>
        ) : (
          <p className="text-[13.5px] text-[#7c6c62] mt-2 leading-relaxed">
            Enter your registered email address and the 6-digit confirmation code sent to your inbox.
          </p>
        )}
      </div>

      {statusMessage && (
        <div
          role="alert"
          className={`mb-5 p-3.5 rounded-2xl text-[13px] leading-relaxed flex items-start gap-2.5 ${
            statusMessage.type === "error"
              ? "bg-[#fff1f0] border border-[#ffccc7] text-[#cf1322]"
              : statusMessage.type === "success"
              ? "bg-[#f6ffed] border border-[#b7eb8f] text-[#389e0d]"
              : "bg-[#fff7ed] border border-[#fed7aa] text-[#b45309]"
          }`}
        >
          <span className="flex-1 font-medium">{statusMessage.text}</span>
          <button
            type="button"
            onClick={() => setStatusMessage(null)}
            className="text-current opacity-60 hover:opacity-100 p-0.5"
            aria-label="Dismiss message"
          >
            <svg aria-hidden="true" className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
      )}

      <form onSubmit={handleVerifySubmit} noValidate className="space-y-4">
        {editingEmail ? (
          <div>
            <label
              htmlFor="verify-email-address"
              className="block text-[13px] font-semibold text-[#32190f] mb-1.5"
            >
              Email Address <span aria-hidden="true" className="text-[#e77a00]">*</span>
            </label>
            <input
              ref={emailInputRef}
              id="verify-email-address"
              name="email"
              type="email"
              autoComplete="email"
              spellCheck={false}
              autoCapitalize="none"
              autoCorrect="off"
              required
              value={email}
              onChange={(e) => {
                setEmail(e.target.value);
                setPendingVerification(e.target.value, cooldownSeconds);
                if (fieldErrors.email) setFieldErrors((prev) => ({ ...prev, email: undefined }));
              }}
              placeholder="you@example.com"
              aria-invalid={Boolean(fieldErrors.email)}
              aria-describedby={fieldErrors.email ? "verify-email-error" : undefined}
              className={`w-full px-4 py-2.5 min-h-[46px] text-base sm:text-[14px] bg-white border rounded-full outline-none text-[#32190f] placeholder:text-[#88796f]/50 transition-all ${
                fieldErrors.email
                  ? "border-red-400 focus:border-red-500 focus:ring-2 focus:ring-red-100"
                  : "border-[#f1e5d8] hover:border-[#fed7aa] focus:border-[#e77a00] focus:ring-2 focus:ring-[#fed7aa]"
              }`}
            />
            {fieldErrors.email && (
              <p id="verify-email-error" className="text-red-600 text-[12px] mt-1 ml-3 font-medium">
                {fieldErrors.email}
              </p>
            )}
          </div>
        ) : (
          <div className="flex items-center justify-between px-4 py-2.5 rounded-2xl bg-[#fffcf8] border border-[#f1e5d8] text-[13px]">
            <span className="text-[#7c6c62]">
              Verifying <strong className="text-[#32190f]">{maskedEmail}</strong>
            </span>
            <button
              type="button"
              onClick={() => setEditingEmail(true)}
              className="text-[#e77a00] hover:text-[#ff8a00] font-semibold"
            >
              Change
            </button>
          </div>
        )}

        <div>
          <label
            htmlFor="verify-otp-code"
            className="block text-[13px] font-semibold text-[#32190f] mb-1"
          >
            6-Digit Verification Code <span aria-hidden="true" className="text-[#e77a00]">*</span>
          </label>
          <p id="verify-otp-hint" className="text-[12px] text-[#7c6c62] mb-2">
            Code expires in 10 minutes. Leading zeros are preserved automatically.
          </p>
          <input
            ref={otpInputRef}
            id="verify-otp-code"
            name="code"
            type="text"
            inputMode="numeric"
            autoComplete="one-time-code"
            spellCheck={false}
            autoCapitalize="none"
            autoCorrect="off"
            enterKeyHint="done"
            pattern="\d{6}"
            maxLength={6}
            required
            disabled={isVerified}
            value={code}
            onChange={(e) => handleOtpChange(e.target.value)}
            placeholder="000000"
            aria-invalid={Boolean(fieldErrors.code)}
            aria-describedby={
              fieldErrors.code ? "verify-otp-hint verify-otp-error" : "verify-otp-hint"
            }
            className={`w-full px-4 py-3 min-h-[52px] text-center font-mono text-[22px] font-bold tracking-[0.45em] bg-white border rounded-2xl outline-none text-[#32190f] placeholder:text-[#88796f]/35 transition-all ${
              fieldErrors.code
                ? "border-red-400 focus:border-red-500 focus:ring-2 focus:ring-red-100"
                : "border-[#f1e5d8] hover:border-[#fed7aa] focus:border-[#e77a00] focus:ring-2 focus:ring-[#fed7aa]"
            }`}
          />
          {fieldErrors.code && (
            <p id="verify-otp-error" className="text-red-600 text-[12px] mt-1.5 ml-1 font-medium">
              {fieldErrors.code}
            </p>
          )}
        </div>

        <Button
          type="submit"
          variant="primary"
          size="lg"
          fullWidth
          disabled={isVerifying || isResending || isVerified}
          className="rounded-full h-[48px] text-[15px] shadow-sm shadow-[#e77a00]/25"
        >
          {isVerifying ? (
            <span className="inline-flex items-center gap-2">
              <svg aria-hidden="true" className="animate-spin w-4 h-4 text-white" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path
                  className="opacity-75"
                  fill="currentColor"
                  d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                />
              </svg>
              <span>Verifying Email...</span>
            </span>
          ) : isVerified ? (
            "Email Verified"
          ) : (
            "Verify Email"
          )}
        </Button>
      </form>

      <div className="mt-5 pt-4 border-t border-[#f1e5d8] flex flex-col items-center gap-2 text-[13px]">
        <p className="text-[#7c6c62]">Didn&apos;t receive the code?</p>
        <button
          type="button"
          onClick={handleResend}
          disabled={cooldownSeconds > 0 || isResending || isVerifying || isVerified}
          className="font-semibold text-[#e77a00] hover:text-[#ff8a00] disabled:text-[#88796f] disabled:cursor-not-allowed transition-colors py-1 px-3 rounded-full hover:bg-[#fff7ed]"
        >
          {isResending
            ? "Sending new code..."
            : cooldownSeconds > 0
            ? `Resend code in ${cooldownSeconds}s`
            : "Resend Code"}
        </button>
      </div>

      <div className="text-center mt-4 text-[13px] text-[#7c6c62]">
        Already verified?{" "}
        <Link href="/login" className="font-semibold text-[#e77a00] hover:underline">
          Back to Sign In
        </Link>
      </div>
    </div>
  );
}
