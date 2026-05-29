import clsx from "clsx";

interface BadgeProps {
  children: React.ReactNode;
  variant?: "default" | "success" | "error" | "accent";
  className?: string;
}

export default function Badge({ children, variant = "default", className }: BadgeProps) {
  return (
    <span
      className={clsx(
        "inline-flex items-center px-2 py-0.5 rounded text-xs font-mono",
        {
          "bg-bg-3 text-muted border border-border": variant === "default",
          "bg-green-900/30 text-green-400 border border-green-800": variant === "success",
          "bg-danger/10 text-danger border border-danger/30": variant === "error",
          "bg-accent/15 text-accent border border-accent/30": variant === "accent",
        },
        className
      )}
    >
      {children}
    </span>
  );
}
