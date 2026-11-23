"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/Button";
import { GoogleIcon } from "@/components/ui/GoogleIcon";
import { authService } from "./authService";

export function RegisterForm() {
  const router = useRouter();

  // Form input state
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  // Interaction & validation state
  const [errors, setErrors] = useState<{ fullName?: string; email?: string; password?: string }>({});
  const [serverMessage, setServerMessage] = useState<{ type: "error" | "info" | "success"; text: string } | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const validate = (): boolean => {
    const nextErrors: { fullName?: string; email?: string; password?: string } = {};

    if (!fullName.trim()) {
      nextErrors.fullName = "Please enter your full name";
    }

    if (!email.trim()) {
      nextErrors.email = "Please enter your email address";
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      nextErrors.email = "Please enter a valid email address";
    }

    if (!password) {
      nextErrors.password = "Please create a strong password";
    } else if (password.length < 8) {
      nextErrors.password = "Password must be at least 8 characters";
    }

    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setServerMessage(null);

    if (!validate()) {
      return;
    }

    setIsLoading(true);

    try {
      const result = await authService.register({
        fullName: fullName.trim(),
        email: email.trim(),
        password,
      });

      setServerMessage({
        type: "success",
        text: result.message || "Account created successfully! Redirecting to sign in...",
      });

      setTimeout(() => {
        router.push("/login");
      }, 1200);
    } catch (err: unknown) {
      const errorObj = err as { response?: { status?: number; data?: { message?: string; detail?: string } }; message?: string };
      const status = errorObj?.response?.status;
      const apiMessage = errorObj?.response?.data?.message || errorObj?.response?.data?.detail;

      if (status === 400 || status === 409) {
        setServerMessage({
          type: "error",
          text: apiMessage || "An account with this email address already exists. Please sign in instead.",
        });
      } else if (status === 404) {
        setServerMessage({
          type: "info",
          text: "The CouponMart registration service is currently in Stage 1 foundation. User account creation endpoints will be active in Stage 2.",
        });
      } else {
        setServerMessage({
          type: "error",
          text: "Unable to connect to the authentication service. Please ensure the backend is running and try again.",
        });
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleGoogleClick = () => {
    if (authService.isGoogleConfigured()) {
      const baseUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";
      // Redirect to external backend Google OAuth endpoint
      // eslint-disable-next-line @next/next/no-location-assign-relative-destination
      window.location.href = `${baseUrl}/auth/google/login`;
    } else {
      setServerMessage({
        type: "info",
        text: "Google OAuth credentials are not configured on this environment. Please register using your email address.",
      });
    }
  };

  return (
    <div className="bg-white/95 backdrop-blur-md rounded-[28px] border border-[#f1e5d8] p-6 sm:p-9 shadow-xl shadow-[#32190f]/5 w-full">
      {/* Header inside card */}
      <div className="text-center mb-6">
        <h2 className="text-[24px] sm:text-[27px] font-extrabold text-[#32190f] leading-tight tracking-tight">
          Create your CouponMart account
        </h2>
        <p className="text-[13.5px] text-[#7c6c62] mt-1.5 leading-snug">
          Get started in just a few seconds.
        </p>
      </div>

      {/* Global alert banner */}
      {serverMessage && (
        <div
          role="alert"
          className={`mb-5 p-3.5 rounded-2xl text-[13px] leading-relaxed flex items-start gap-2.5 transition-all ${
            serverMessage.type === "error"
              ? "bg-[#fff1f0] border border-[#ffccc7] text-[#cf1322]"
              : serverMessage.type === "success"
              ? "bg-[#f6ffed] border border-[#b7eb8f] text-[#389e0d]"
              : "bg-[#fff7ed] border border-[#fed7aa] text-[#b45309]"
          }`}
        >
          <svg className="w-4 h-4 shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            {serverMessage.type === "error" ? (
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            ) : serverMessage.type === "success" ? (
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
            ) : (
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            )}
          </svg>
          <span className="flex-1 font-medium">{serverMessage.text}</span>
          <button
            type="button"
            onClick={() => setServerMessage(null)}
            className="text-current opacity-60 hover:opacity-100 p-0.5"
            aria-label="Dismiss alert"
          >
            <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
      )}

      {/* Continue with Google button */}
      <button
        type="button"
        onClick={handleGoogleClick}
        className="w-full h-12 rounded-full border border-[#f1e5d8] hover:border-[#fed7aa] bg-white hover:bg-[#fff7ed] active:bg-[#ffedd5] flex items-center justify-center gap-3 text-[#32190f] font-semibold text-[14.5px] shadow-2xs transition-all duration-150 select-none group"
      >
        <GoogleIcon className="w-5 h-5 group-hover:scale-105 transition-transform" />
        <span>Continue with Google</span>
      </button>

      {/* OR divider */}
      <div className="relative flex items-center justify-center my-6">
        <div className="w-full border-t border-[#f1e5d8]" />
        <span className="absolute px-3 bg-white text-[12px] font-medium text-[#88796f] uppercase tracking-wider">
          or
        </span>
      </div>

      {/* Registration Form */}
      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        {/* Full Name */}
        <div>
          <label
            htmlFor="register-name"
            className="block text-[13px] font-semibold text-[#32190f] mb-1.5"
          >
            Full Name
          </label>
          <div className="relative flex items-center">
            <span className="absolute left-3.5 text-[#88796f]/70 pointer-events-none">
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
              </svg>
            </span>
            <input
              id="register-name"
              type="text"
              autoComplete="name"
              value={fullName}
              onChange={(e) => {
                setFullName(e.target.value);
                if (errors.fullName) setErrors((prev) => ({ ...prev, fullName: undefined }));
              }}
              placeholder="Enter your full name"
              aria-invalid={Boolean(errors.fullName)}
              aria-describedby={errors.fullName ? "register-name-error" : undefined}
              className={`w-full pl-10 pr-4 py-2.5 text-[14px] bg-white border rounded-full outline-none text-[#32190f] placeholder:text-[#88796f]/50 transition-all ${
                errors.fullName
                  ? "border-red-400 focus:border-red-500 focus:ring-2 focus:ring-red-100"
                  : "border-[#f1e5d8] hover:border-[#fed7aa] focus:border-[#e77a00] focus:ring-2 focus:ring-[#fed7aa]"
              }`}
            />
          </div>
          {errors.fullName && (
            <p id="register-name-error" className="text-red-600 text-[11.5px] mt-1 ml-3 font-medium">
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
            Email Address
          </label>
          <div className="relative flex items-center">
            <span className="absolute left-3.5 text-[#88796f]/70 pointer-events-none">
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
              </svg>
            </span>
            <input
              id="register-email"
              type="email"
              autoComplete="email"
              value={email}
              onChange={(e) => {
                setEmail(e.target.value);
                if (errors.email) setErrors((prev) => ({ ...prev, email: undefined }));
              }}
              placeholder="Enter your email address"
              aria-invalid={Boolean(errors.email)}
              aria-describedby={errors.email ? "register-email-error" : undefined}
              className={`w-full pl-10 pr-4 py-2.5 text-[14px] bg-white border rounded-full outline-none text-[#32190f] placeholder:text-[#88796f]/50 transition-all ${
                errors.email
                  ? "border-red-400 focus:border-red-500 focus:ring-2 focus:ring-red-100"
                  : "border-[#f1e5d8] hover:border-[#fed7aa] focus:border-[#e77a00] focus:ring-2 focus:ring-[#fed7aa]"
              }`}
            />
          </div>
          {errors.email && (
            <p id="register-email-error" className="text-red-600 text-[11.5px] mt-1 ml-3 font-medium">
              {errors.email}
            </p>
          )}
        </div>

        {/* Create Password */}
        <div>
          <label
            htmlFor="register-password"
            className="block text-[13px] font-semibold text-[#32190f] mb-1.5"
          >
            Create Password
          </label>
          <div className="relative flex items-center">
            <span className="absolute left-3.5 text-[#88796f]/70 pointer-events-none">
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
              </svg>
            </span>
            <input
              id="register-password"
              type={showPassword ? "text" : "password"}
              autoComplete="new-password"
              value={password}
              onChange={(e) => {
                setPassword(e.target.value);
                if (errors.password) setErrors((prev) => ({ ...prev, password: undefined }));
              }}
              placeholder="Create a strong password"
              aria-invalid={Boolean(errors.password)}
              aria-describedby={errors.password ? "register-password-error" : undefined}
              className={`w-full pl-10 pr-11 py-2.5 text-[14px] bg-white border rounded-full outline-none text-[#32190f] placeholder:text-[#88796f]/50 transition-all ${
                errors.password
                  ? "border-red-400 focus:border-red-500 focus:ring-2 focus:ring-red-100"
                  : "border-[#f1e5d8] hover:border-[#fed7aa] focus:border-[#e77a00] focus:ring-2 focus:ring-[#fed7aa]"
              }`}
            />
            <button
              type="button"
              onClick={() => setShowPassword(!showPassword)}
              aria-label={showPassword ? "Hide password" : "Show password"}
              className="absolute right-3.5 text-[#88796f]/70 hover:text-[#e77a00] p-1 rounded-full transition-colors focus:outline-none"
            >
              {showPassword ? (
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.88 9.88l-3.29-3.29m7.532 7.532l3.29 3.29M3 3l18 18" />
                </svg>
              ) : (
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                </svg>
              )}
            </button>
          </div>
          {errors.password && (
            <p id="register-password-error" className="text-red-600 text-[11.5px] mt-1 ml-3 font-medium">
              {errors.password}
            </p>
          )}
        </div>

        {/* Create Account submit button */}
        <Button
          type="submit"
          variant="primary"
          size="lg"
          fullWidth
          disabled={isLoading}
          className="rounded-full h-[48px] text-[15px] shadow-sm shadow-[#e77a00]/25 mt-4"
        >
          {isLoading ? (
            <span className="inline-flex items-center gap-2">
              <svg className="animate-spin w-4 h-4 text-white" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
              </svg>
              <span>Creating Account...</span>
            </span>
          ) : (
            "Create Account"
          )}
        </Button>
      </form>

      {/* Already have an account link */}
      <div className="text-center mt-6 text-[13.5px] text-[#7c6c62]">
        Already have an account?{" "}
        <Link
          href="/login"
          className="font-semibold text-[#e77a00] hover:text-[#ff8a00] hover:underline transition-colors"
        >
          Sign In
        </Link>
      </div>

      {/* Terms & Privacy Notice */}
      <p className="text-center text-[11.5px] text-[#88796f]/80 mt-5 leading-relaxed">
        By creating an account, you agree to our{" "}
        <a href="#" className="font-semibold text-[#32190f] hover:text-[#e77a00] underline">
          Terms of Service
        </a>{" "}
        and{" "}
        <a href="#" className="font-semibold text-[#32190f] hover:text-[#e77a00] underline">
          Privacy Policy
        </a>
        .
      </p>
    </div>
  );
}
