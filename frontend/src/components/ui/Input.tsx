import { forwardRef } from "react";
import clsx from "clsx";

type InputProps = React.InputHTMLAttributes<HTMLInputElement> & {
  label?: string;
};

const Input = forwardRef<HTMLInputElement, InputProps>(
  ({ label, className, ...props }, ref) => {
    return (
      <div className="flex flex-col gap-1">
        {label && (
          <label className="text-xs text-muted font-mono uppercase tracking-widest">
            {label}
          </label>
        )}
        <input
          ref={ref}
          className={clsx(
            "bg-bg-2 border border-border rounded px-3 py-2 text-sm text-text font-mono placeholder:text-muted focus:outline-none focus:border-accent transition-colors",
            className
          )}
          {...props}
        />
      </div>
    );
  }
);

Input.displayName = "Input";
export default Input;
