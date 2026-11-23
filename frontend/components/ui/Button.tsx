import React from "react";
import Link from "next/link";

export type ButtonVariant = "primary" | "secondary" | "dark-secondary" | "outline" | "text" | "icon";
export type ButtonSize = "sm" | "md" | "lg";

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  href?: string;
  icon?: React.ReactNode;
  iconPosition?: "left" | "right";
  fullWidth?: boolean;
}

export const Button = React.forwardRef<HTMLButtonElement | HTMLAnchorElement, ButtonProps>(
  (
    {
      children,
      variant = "primary",
      size = "md",
      href,
      icon,
      iconPosition = "left",
      fullWidth = false,
      className = "",
      disabled,
      ...props
    },
    ref
  ) => {
    // Base interactive styles
    const baseStyles =
      "inline-flex items-center justify-center font-semibold rounded-full transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#e77a00] focus-visible:ring-offset-2 select-none active:scale-[0.98] disabled:opacity-50 disabled:pointer-events-none disabled:active:scale-100";

    // Size variants
    const sizeStyles: Record<ButtonSize, string> = {
      sm: "text-[13px] px-3.5 py-1.5 gap-1.5 h-8",
      md: "text-[14.5px] px-5 py-2.5 gap-2 h-11",
      lg: "text-[15.5px] px-6 py-3.5 gap-2.5 h-[50px]",
    };

    // Variant color tokens
    const variantStyles: Record<ButtonVariant, string> = {
      primary:
        "bg-[#e77a00] hover:bg-[#ff8a00] active:bg-[#d06c00] text-white shadow-sm shadow-[#e77a00]/25",
      secondary:
        "bg-white hover:bg-[#fff7ed] active:bg-[#ffedd5] text-[#32190f] border border-[#f1e5d8] hover:border-[#fed7aa] shadow-2xs hover:shadow-xs",
      "dark-secondary":
        "bg-white/10 hover:bg-white/20 active:bg-white/25 text-white border border-white/20 hover:border-white/30 backdrop-blur-xs",
      outline:
        "bg-transparent hover:bg-[#fff7ed] text-[#e77a00] border border-[#fed7aa] hover:border-[#fb923c]",
      text:
        "bg-transparent hover:bg-[#fff7ed] text-[#32190f] hover:text-[#e77a00]",
      icon:
        "p-2 rounded-full bg-[#fff7ed] hover:bg-[#e77a00] text-[#e77a00] hover:text-white border border-[#fed7aa]/60 transition-colors",
    };

    const widthStyle = fullWidth ? "w-full" : "w-auto";
    const combinedClasses = `${baseStyles} ${sizeStyles[size]} ${variantStyles[variant]} ${widthStyle} ${className}`.trim();

    const content = (
      <>
        {icon && iconPosition === "left" && <span className="shrink-0">{icon}</span>}
        {children}
        {icon && iconPosition === "right" && <span className="shrink-0">{icon}</span>}
      </>
    );

    if (href) {
      return (
        <Link
          href={href}
          ref={ref as React.Ref<HTMLAnchorElement>}
          className={combinedClasses}
          {...(props as React.AnchorHTMLAttributes<HTMLAnchorElement>)}
        >
          {content}
        </Link>
      );
    }

    return (
      <button
        ref={ref as React.Ref<HTMLButtonElement>}
        disabled={disabled}
        className={combinedClasses}
        {...props}
      >
        {content}
      </button>
    );
  }
);

Button.displayName = "Button";
