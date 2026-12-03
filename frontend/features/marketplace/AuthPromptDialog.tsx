"use client";

import React, { useEffect, useRef } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/Button";

interface AuthPromptDialogProps {
  open: boolean;
  title: string;
  description: string;
  nextPath: string;
  onClose: () => void;
}

export function AuthPromptDialog({
  open,
  title,
  description,
  nextPath,
  onClose,
}: AuthPromptDialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open && !dialog.open) {
      dialog.showModal();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  }, [open]);

  const encodedNext = encodeURIComponent(nextPath);

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby="auth-prompt-title"
      onCancel={(e) => {
        e.preventDefault();
        onClose();
      }}
      onClick={(e) => {
        if (e.target === dialogRef.current) onClose();
      }}
      className="backdrop:bg-black/45 bg-transparent p-4 m-auto max-w-md w-full rounded-3xl"
    >
      <div className="bg-white rounded-3xl border border-[#f1e5d8] p-6 sm:p-7 shadow-2xl text-[#32190f]">
        <div className="flex items-start justify-between gap-4">
          <div className="w-11 h-11 rounded-2xl bg-[#fff7ed] border border-[#fed7aa] text-[#e77a00] flex items-center justify-center shrink-0">
            <svg aria-hidden="true" className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"
              />
            </svg>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close sign-in prompt"
            className="w-8 h-8 rounded-full hover:bg-[#fff7ed] text-[#7c6c62] flex items-center justify-center transition-colors"
          >
            <svg aria-hidden="true" className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <h2 id="auth-prompt-title" className="text-xl font-extrabold text-[#32190f] mt-4">
          {title}
        </h2>
        <p className="text-sm text-[#7c6c62] mt-2 leading-relaxed">{description}</p>

        <div className="mt-6 flex flex-col sm:flex-row gap-2.5">
          <Button
            href={`/login?next=${encodedNext}`}
            variant="primary"
            size="md"
            fullWidth
            onClick={onClose}
          >
            Sign In to Continue
          </Button>
          <Button
            href="/register"
            variant="secondary"
            size="md"
            fullWidth
            onClick={onClose}
          >
            Create Account
          </Button>
        </div>

        <p className="mt-4 text-center text-xs text-[#88796f]">
          You can keep browsing deals and using your guest{" "}
          <Link href="/cart" onClick={onClose} className="font-semibold text-[#e77a00] hover:underline">
            Shopping Cart
          </Link>{" "}
          without an account.
        </p>
      </div>
    </dialog>
  );
}
