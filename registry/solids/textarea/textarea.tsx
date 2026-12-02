import * as React from "react"
import { type VariantProps } from "class-variance-authority"

import { cn } from "@/lib/utils"
import { inputVariants } from "@/components/ui/input"

type TextareaProps = React.ComponentProps<"textarea"> &
  Pick<VariantProps<typeof inputVariants>, "variant">

const Textarea = React.forwardRef<HTMLTextAreaElement, TextareaProps>(
  ({ className, variant, ...props }, ref) => {
    return (
      <textarea
        data-slot="textarea"
        className={cn(
          inputVariants({ variant, size: null }),
          "min-h-20 px-4 py-4 sd-type-body-large",
          className
        )}
        ref={ref}
        {...props}
      />
    )
  }
)
Textarea.displayName = "Textarea"

export { Textarea }
export type { TextareaProps }
