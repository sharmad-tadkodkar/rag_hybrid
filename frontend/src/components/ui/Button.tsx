import { forwardRef } from "react";
import clsx from "clsx";

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "ghost" | "danger";
  size?: "sm" | "md";
}

const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ variant = "primary", size = "md", className, children, ...props }, ref) => {
    return (
      <button
        ref={ref}
        className={clsx(
          "inline-flex items-center justify-center gap-2 font-mono font-medium transition-all duration-150 rounded disabled:opacity-40 disabled:cursor-not-allowed",
          {
            "bg-accent text-bg hover:brightness-110 active:brightness-95":
              variant === "primary",
            "bg-transparent border border-border text-text hover:border-accent hover:text-accent":
              variant === "ghost",
            "bg-danger/10 border border-danger text-danger hover:bg-danger/20":
              variant === "danger",
            "px-3 py-1.5 text-xs": size === "sm",
            "px-4 py-2 text-sm": size === "md",
          },
          className
        )}
        {...props}
      >
        {children}
      </button>
    );
  }
);

Button.displayName = "Button";
export default Button;
