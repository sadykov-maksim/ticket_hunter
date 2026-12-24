import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-xs font-medium whitespace-nowrap transition-colors",
  {
    variants: {
      variant: {
        default: "border-primary/25 bg-primary/15 text-rose-200",
        secondary: "border-white/10 bg-zinc-800/80 text-zinc-200",
        outline: "border-white/15 bg-transparent text-zinc-300",
        success: "border-emerald-500/25 bg-emerald-500/15 text-emerald-300",
        warning: "border-amber-500/25 bg-amber-500/15 text-amber-300",
        destructive: "border-red-500/25 bg-red-500/15 text-red-300",
      },
    },
    defaultVariants: {
      variant: "secondary",
    },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}

export { Badge, badgeVariants };
