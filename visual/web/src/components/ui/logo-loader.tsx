import * as React from "react";

import { LogoMark, type LogoAppearance } from "@/lib/icons";
import { cn } from "@/lib/utils";

type LogoLoaderAnimation = "spin" | "pulse" | "none";

export interface LogoLoaderProps extends React.HTMLAttributes<HTMLDivElement> {
  /**
   * Optional custom logo source (svg/png).
   * When omitted, the loader uses the Soli monogram (<LogoMark appearance="brand">, theme-aware).
   * A custom image does not follow the theme: on dark themes pass the `-inverse` asset.
   */
  src?: string;
  alt?: string;
  /** Width in px of the custom image; side of the square Soli monogram when `src` is omitted. */
  size?: number;
  animation?: LogoLoaderAnimation;
  durationMs?: number;
  /** Colours of the Soli monogram (ignored with `src`). `brand` follows the theme; the overlay uses `inverse`. */
  appearance?: LogoAppearance;
  imageClassName?: string;
}

export interface LogoLoaderOverlayProps
  extends Omit<LogoLoaderProps, "className">,
    React.HTMLAttributes<HTMLDivElement> {
  message?: string;
  blur?: boolean;
}

function LogoLoader({
  src,
  alt = "Loading",
  size = 96,
  animation = "spin",
  durationMs = 1400,
  appearance = "brand",
  className,
  imageClassName,
  style,
  ...props
}: LogoLoaderProps) {
  const animationClassName =
    // motion-safe: con prefers-reduced-motion: reduce il monogramma resta fermo (role="status" resta annunciato).
    animation === "spin" ? "motion-safe:animate-spin" : animation === "pulse" ? "motion-safe:animate-pulse" : "";

  const animationStyle: React.CSSProperties =
    animation === "spin" ? { animationDuration: `${durationMs}ms` } : {};

  return (
    <div
      role="status"
      aria-label={alt}
      className={cn("inline-flex items-center justify-center", className)}
      style={{ ...style }}
      {...props}
    >
      <div
        className={cn(animationClassName)}
        style={animationStyle}
      >
        {src ? (
          <img
            src={src}
            alt={alt}
            width={size}
            className={cn("h-auto max-w-none", imageClassName)}
          />
        ) : (
          <LogoMark
            size={size}
            appearance={appearance}
            decorative
            className={cn(imageClassName)}
          />
        )}
      </div>
    </div>
  );
}

function LogoLoaderOverlay({
  message = "Loading...",
  blur = true,
  size = 120,
  animation = "spin",
  durationMs = 1400,
  src,
  alt,
  appearance = "inverse",
  imageClassName,
  style,
  className,
  ...props
}: LogoLoaderOverlayProps) {
  return (
    <div
      className={cn(
        "fixed inset-0 z-(--sd-z-modal,60) flex flex-col items-center justify-center gap-3",
        className
      )}
      style={{
        background: "var(--sd-color-bg-overlay)",
        color: "var(--sd-color-text-inverse)",
        backdropFilter: blur ? "blur(4px)" : undefined,
        ...style,
      }}
      {...props}
    >
      <LogoLoader
        src={src}
        alt={alt ?? message}
        size={size}
        animation={animation}
        durationMs={durationMs}
        appearance={appearance}
        imageClassName={imageClassName}
      />
      {message ? (
        <p
          className="text-sm"
          style={{
            color: "var(--sd-color-text-inverse)",
            fontFamily: "var(--sd-font-body)",
          }}
        >
          {message}
        </p>
      ) : null}
    </div>
  );
}

export { LogoLoader, LogoLoaderOverlay };
