"use client"

import { useTheme } from "next-themes"
import { Toaster as Sonner } from "sonner"

type ToasterProps = React.ComponentProps<typeof Sonner>

const Toaster = ({ ...props }: ToasterProps) => {
  const { theme = "system" } = useTheme()

  return (
    <Sonner
      theme={theme as ToasterProps["theme"]}
      className="toaster group"
      // Sonner's own [data-styled] rules beat utility classes: its colors and
      // radius are driven by these variables (same approach as shadcn).
      style={
        {
          "--normal-bg": "var(--inverse)",
          "--normal-text": "var(--inverse-foreground)",
          "--normal-border": "transparent",
          "--error-bg": "var(--destructive-container)",
          "--error-text": "var(--destructive-container-foreground)",
          "--error-border": "transparent",
          "--success-bg": "var(--inverse)",
          "--success-text": "var(--inverse-foreground)",
          "--success-border": "transparent",
          "--border-radius": "var(--sd-corner-extra-small)",
        } as React.CSSProperties
      }
      toastOptions={{
        classNames: {
          toast:
            "group toast group-[.toaster]:min-h-12 group-[.toaster]:rounded-corner-xs group-[.toaster]:border-0 group-[.toaster]:bg-inverse group-[.toaster]:text-inverse-foreground group-[.toaster]:shadow-md",
          title:
            "group-[.toast]:text-[length:var(--sd-typescale-label-large-size)] group-[.toast]:font-medium",
          description:
            "group-[.toast]:text-[length:var(--sd-typescale-body-medium-size)] group-[.toast]:text-inverse-foreground",
          actionButton:
            // `!`: Sonner's own [data-styled] [data-button] rules (24px high) are more specific.
            "state-layer touch-target h-10! rounded-corner-full! bg-transparent! px-3! sd-type-label-large text-inverse-primary! focus-ring",
          cancelButton:
            "state-layer touch-target h-10! rounded-corner-full! bg-transparent! px-3! sd-type-label-large text-inverse-foreground! focus-ring",
          closeButton:
            "group-[.toast]:border-0 group-[.toast]:bg-inverse group-[.toast]:text-inverse-foreground",
          error:
            "group-[.toaster]:bg-destructive-container group-[.toaster]:text-destructive-container-foreground",
        },
      }}
      {...props}
    />
  )
}

export { Toaster }
