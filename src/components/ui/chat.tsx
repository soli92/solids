"use client"

import * as React from "react"
import { cva } from "class-variance-authority"
import {
  ArrowDown,
  ArrowUp,
  Bug,
  Check,
  ChevronRight,
  Circle,
  CircleAlert,
  CircleCheck,
  Copy,
  Info,
  LoaderCircle,
  Square,
  TriangleAlert,
} from "lucide-react"

import { cn } from "@/lib/utils"
import { Button } from "@/components/ui/button"

/*
 * Chat — conversational UI and live agent console.
 *
 * Two variants share one set of parts:
 * - `default`: assistant-style chat (user bubbles on the right, assistant text
 *   full width, composer card at the bottom).
 * - `console`: dense, monospace stream for listening to agentic activity
 *   (events, tool calls, streamed output, prompt line).
 *
 * `ChatMessages` follows new content while the reader is at the bottom, stops
 * following when they scroll up and offers a "jump to latest" button. It
 * observes size changes, so streamed tokens, tool output and images that load
 * late all keep the view pinned without any wiring from the consumer.
 *
 * Content is a plain ReactNode: plug any markdown renderer in
 * `ChatMessageContent`, its output is styled (lists, code, tables, quotes).
 */

type ChatVariant = "default" | "console"
type ChatRole = "user" | "assistant" | "system" | "tool"
type ChatMessageStatus = "streaming" | "complete" | "error"
type ChatToolStatus = "pending" | "running" | "success" | "error"
type ChatEventLevel = "debug" | "info" | "success" | "warning" | "error"

/* -------------------------------------------------------------------------- */
/* Context                                                                    */
/* -------------------------------------------------------------------------- */

type ChatContextValue = {
  variant: ChatVariant
  /** Scrolls the message list to the latest item and resumes following. */
  scrollToBottom: (behavior?: ScrollBehavior) => void
  /** @internal ChatMessages registers its scroller here. */
  registerScroller: (fn: ((behavior?: ScrollBehavior) => void) | null) => void
}

const ChatContext = React.createContext<ChatContextValue>({
  variant: "default",
  scrollToBottom: () => {},
  registerScroller: () => {},
})

/** Variant of the surrounding `Chat` and an imperative `scrollToBottom`. */
function useChat() {
  const { variant, scrollToBottom } = React.useContext(ChatContext)
  return { variant, scrollToBottom }
}

/* -------------------------------------------------------------------------- */
/* Hooks                                                                      */
/* -------------------------------------------------------------------------- */

type UseStickToBottomOptions = {
  /** Follow new content while at the bottom. */
  enabled?: boolean
  /** Distance from the bottom (px) still counted as "at the bottom". */
  threshold?: number
}

/**
 * Keeps a scroll container pinned to the bottom while its content grows,
 * unless the reader scrolled up. Attach `scrollRef` to the scrolling element
 * and `contentRef` to the element whose size changes.
 */
function useStickToBottom({
  enabled = true,
  threshold = 48,
}: UseStickToBottomOptions = {}) {
  const scrollRef = React.useRef<HTMLDivElement>(null)
  const contentRef = React.useRef<HTMLDivElement>(null)
  const stuck = React.useRef(true)
  const jumping = React.useRef(false)
  const [isAtBottom, setIsAtBottom] = React.useState(true)

  // While following, the browser must not anchor the scroll: when old items
  // leave the top of a capped list, scroll anchoring moves the view up and
  // that would read as the reader scrolling up. Away from the bottom
  // anchoring stays on, so what the reader is looking at does not drift.
  const setStuck = React.useCallback((value: boolean) => {
    stuck.current = value
    const el = scrollRef.current
    if (el) el.style.overflowAnchor = value ? "none" : ""
  }, [])

  const scrollToBottom = React.useCallback(
    (behavior: ScrollBehavior = "auto") => {
      const el = scrollRef.current
      if (!el) return
      setStuck(true)
      jumping.current = behavior === "smooth"
      setIsAtBottom(true)
      el.scrollTo({ top: el.scrollHeight, behavior })
    },
    [setStuck]
  )

  React.useEffect(() => {
    const el = scrollRef.current
    const content = contentRef.current
    if (!el || !content) return

    let lastTop = el.scrollTop
    const distance = () => el.scrollHeight - el.scrollTop - el.clientHeight

    const onScroll = () => {
      const near = distance() <= threshold
      if (jumping.current) {
        if (near) jumping.current = false
      } else if (near) {
        setStuck(true)
      } else if (el.scrollTop < lastTop) {
        // Moved up by the reader: stop following.
        setStuck(false)
      }
      lastTop = el.scrollTop
      setIsAtBottom(near)
    }

    const onResize = () => {
      if (enabled && stuck.current) {
        // Runs before paint: no visible jump while content streams in.
        jumping.current = false
        el.scrollTop = el.scrollHeight
        lastTop = el.scrollTop
        setIsAtBottom(true)
      } else {
        setIsAtBottom(distance() <= threshold)
      }
    }

    const ro = new ResizeObserver(onResize)
    ro.observe(content)
    ro.observe(el)
    el.addEventListener("scroll", onScroll, { passive: true })
    setStuck(stuck.current)
    if (enabled) el.scrollTop = el.scrollHeight

    return () => {
      ro.disconnect()
      el.removeEventListener("scroll", onScroll)
    }
  }, [enabled, threshold, setStuck])

  return { scrollRef, contentRef, isAtBottom, scrollToBottom }
}

/** Copies text to the clipboard; `copied` stays true for `timeout` ms. */
function useCopyToClipboard(timeout = 2000) {
  const [copied, setCopied] = React.useState(false)
  const timer = React.useRef<ReturnType<typeof setTimeout>>(undefined)

  React.useEffect(() => () => clearTimeout(timer.current), [])

  const copy = React.useCallback(
    async (text: string) => {
      try {
        await navigator.clipboard.writeText(text)
        setCopied(true)
        clearTimeout(timer.current)
        timer.current = setTimeout(() => setCopied(false), timeout)
        return true
      } catch {
        return false
      }
    },
    [timeout]
  )

  return { copied, copy }
}

function mergeRefs<T>(...refs: (React.Ref<T> | undefined)[]) {
  return (node: T | null) => {
    for (const ref of refs) {
      if (typeof ref === "function") ref(node)
      else if (ref) (ref as React.MutableRefObject<T | null>).current = node
    }
  }
}

function formatTime(value: Date) {
  const pad = (n: number) => String(n).padStart(2, "0")
  return `${pad(value.getHours())}:${pad(value.getMinutes())}:${pad(value.getSeconds())}`
}

function ChatTime({
  value,
  className,
}: {
  value: React.ReactNode | Date
  className?: string
}) {
  if (value instanceof Date) {
    return (
      <time
        dateTime={value.toISOString()}
        className={cn("tabular-nums", className)}
      >
        {formatTime(value)}
      </time>
    )
  }
  return <span className={cn("tabular-nums", className)}>{value}</span>
}

/**
 * Pause between adjacent parts of one line (time, level, source, text) for
 * screen readers and copied text; the layout already separates them visually.
 */
function ChatSep() {
  return <span className="sr-only">, </span>
}

/* -------------------------------------------------------------------------- */
/* Root                                                                       */
/* -------------------------------------------------------------------------- */

const chatVariants = cva("flex min-h-0 flex-col overflow-hidden", {
  variants: {
    variant: {
      default: "bg-surface text-on-surface sd-type-body-large",
      console:
        "bg-surface-container-lowest font-mono text-[13px] leading-6 text-on-surface",
    },
  },
  defaultVariants: { variant: "default" },
})

type ChatProps = React.ComponentProps<"div"> & {
  /** `default` for a chat bot, `console` for a live agent activity stream. */
  variant?: ChatVariant
}

const Chat = React.forwardRef<HTMLDivElement, ChatProps>(
  ({ className, variant = "default", ...props }, ref) => {
    const scroller = React.useRef<((b?: ScrollBehavior) => void) | null>(null)
    const value = React.useMemo<ChatContextValue>(
      () => ({
        variant,
        scrollToBottom: (behavior) => scroller.current?.(behavior),
        registerScroller: (fn) => {
          scroller.current = fn
        },
      }),
      [variant]
    )
    return (
      <ChatContext.Provider value={value}>
        <div
          ref={ref}
          data-slot="chat"
          data-variant={variant}
          className={cn(chatVariants({ variant }), className)}
          {...props}
        />
      </ChatContext.Provider>
    )
  }
)
Chat.displayName = "Chat"

/* -------------------------------------------------------------------------- */
/* Header                                                                     */
/* -------------------------------------------------------------------------- */

const ChatHeader = React.forwardRef<HTMLDivElement, React.ComponentProps<"div">>(
  ({ className, ...props }, ref) => {
    const { variant } = useChat()
    return (
      <div
        ref={ref}
        data-slot="chat-header"
        className={cn(
          "flex shrink-0 items-center gap-3 border-b border-outline-variant",
          variant === "console"
            ? "h-10 px-3 text-xs"
            : "h-14 px-4 sd-type-title-medium",
          className
        )}
        {...props}
      />
    )
  }
)
ChatHeader.displayName = "ChatHeader"

const liveIndicatorColor: Record<"live" | "idle" | "error", string> = {
  live: "bg-sd-success",
  idle: "bg-outline",
  error: "bg-destructive",
}

/** Dot + label that tells whether the stream is connected. */
function ChatLiveIndicator({
  className,
  status = "live",
  children,
  ...props
}: React.ComponentProps<"span"> & { status?: "live" | "idle" | "error" }) {
  return (
    <span
      data-slot="chat-live-indicator"
      data-status={status}
      className={cn(
        "inline-flex items-center gap-2 text-on-surface-variant sd-type-label-medium",
        className
      )}
      {...props}
    >
      <span className="relative flex size-2">
        {status === "live" && (
          <span
            aria-hidden="true"
            className="absolute inset-0 animate-ping rounded-corner-full bg-sd-success opacity-60 motion-reduce:hidden"
          />
        )}
        <span
          aria-hidden="true"
          className={cn(
            "relative size-2 rounded-corner-full",
            liveIndicatorColor[status]
          )}
        />
      </span>
      {children}
    </span>
  )
}

/* -------------------------------------------------------------------------- */
/* Message list                                                               */
/* -------------------------------------------------------------------------- */

type ChatMessagesProps = React.ComponentProps<"div"> & {
  /** Follow new content while the reader is at the bottom. Default `true`. */
  autoScroll?: boolean
  /** Distance from the bottom (px) still counted as "at the bottom". */
  threshold?: number
  /** Accessible label of the jump button; `null` hides the button. */
  scrollToBottomLabel?: string | null
  /** Classes for the inner content column (width, padding). */
  contentClassName?: string
  /**
   * How new items are announced (`aria-live` of the log). Default `polite`;
   * `off` for a fast stream that would flood a screen reader.
   */
  live?: "polite" | "assertive" | "off"
}

const ChatMessages = React.forwardRef<HTMLDivElement, ChatMessagesProps>(
  (
    {
      className,
      contentClassName,
      autoScroll = true,
      threshold,
      scrollToBottomLabel = "Scroll to latest",
      live = "polite",
      children,
      ...props
    },
    ref
  ) => {
    const { variant, registerScroller } = React.useContext(ChatContext)
    const { scrollRef, contentRef, isAtBottom, scrollToBottom } =
      useStickToBottom({ enabled: autoScroll, threshold })
    const jumpRef = React.useRef<HTMLButtonElement>(null)

    // The jump button hides once the list is at the bottom: if it holds the
    // focus then, the focus moves to the list instead of staying on a hidden,
    // unreachable control.
    React.useEffect(() => {
      if (isAtBottom && jumpRef.current === document.activeElement) {
        scrollRef.current?.focus({ preventScroll: true })
      }
    }, [isAtBottom, scrollRef])

    React.useEffect(() => {
      registerScroller(scrollToBottom)
      return () => registerScroller(null)
    }, [registerScroller, scrollToBottom])

    const isConsole = variant === "console"

    return (
      <div
        data-slot="chat-messages"
        className={cn("relative flex min-h-0 flex-1 flex-col", className)}
      >
        <div
          ref={mergeRefs(scrollRef, ref)}
          tabIndex={0}
          className="min-h-0 flex-1 overflow-y-auto overscroll-contain focus-ring-inset [scrollbar-gutter:stable]"
          {...props}
        >
          <div
            ref={contentRef}
            role="log"
            aria-live={live}
            aria-relevant="additions"
            data-slot="chat-messages-content"
            className={cn(
              isConsole
                ? "flex flex-col gap-0.5 px-3 py-2"
                : "mx-auto flex w-full max-w-3xl flex-col gap-6 px-4 py-6",
              contentClassName
            )}
          >
            {children}
          </div>
        </div>
        {scrollToBottomLabel !== null && (
          <Button
            ref={jumpRef}
            type="button"
            variant="elevated"
            size={isConsole ? "icon-sm" : "icon"}
            aria-label={scrollToBottomLabel}
            tabIndex={isAtBottom ? -1 : 0}
            aria-hidden={isAtBottom}
            onClick={() => {
              scrollRef.current?.focus({ preventScroll: true })
              scrollToBottom("smooth")
            }}
            className={cn(
              "absolute bottom-3 left-1/2 -translate-x-1/2 shadow-md",
              // default: 48x48 visible, like the send button (WCAG 2.5.8, M3 target)
              !isConsole && "size-12",
              isAtBottom
                ? "pointer-events-none scale-90 opacity-0"
                : "scale-100 opacity-100"
            )}
          >
            <ArrowDown />
          </Button>
        )}
      </div>
    )
  }
)
ChatMessages.displayName = "ChatMessages"

/* -------------------------------------------------------------------------- */
/* Message                                                                    */
/* -------------------------------------------------------------------------- */

type ChatMessageContextValue = { from: ChatRole; status: ChatMessageStatus }
const ChatMessageContext = React.createContext<ChatMessageContextValue>({
  from: "assistant",
  status: "complete",
})

type ChatMessageProps = Omit<React.ComponentProps<"article">, "content"> & {
  /** Who wrote the message. Drives alignment and style. */
  from: ChatRole
  /** `streaming` shows a caret after the content and sets `aria-busy`. */
  status?: ChatMessageStatus
  avatar?: React.ReactNode
  name?: React.ReactNode
  timestamp?: React.ReactNode | Date
  /** Row under the content (copy, retry, feedback). Shown on hover/focus. */
  actions?: React.ReactNode
  /**
   * Shorthand: the children go inside a `ChatMessageContent`. Set to `false`
   * to compose the parts yourself.
   */
  wrap?: boolean
}

const ChatMessage = React.memo(
  React.forwardRef<HTMLElement, ChatMessageProps>(
    (
      {
        className,
        from,
        status = "complete",
        avatar,
        name,
        timestamp,
        actions,
        wrap = true,
        children,
        ...props
      },
      ref
    ) => {
      const { variant } = useChat()
      const isConsole = variant === "console"
      const ctx = React.useMemo(() => ({ from, status }), [from, status])

      if (from === "system") {
        return (
          <ChatMessageContext.Provider value={ctx}>
            <article
              ref={ref}
              data-slot="chat-message"
              data-from={from}
              data-status={status}
              className={cn(
                "text-on-surface-variant",
                isConsole
                  ? "italic"
                  : "self-center text-center sd-type-body-small",
                className
              )}
              {...props}
            >
              {children}
            </article>
          </ChatMessageContext.Provider>
        )
      }

      const header =
        name != null || timestamp != null ? (
          <ChatMessageHeader>
            {name != null && (
              <span className="font-medium text-on-surface">{name}</span>
            )}
            {name != null && timestamp != null && <ChatSep />}
            {timestamp != null && <ChatTime value={timestamp} />}
          </ChatMessageHeader>
        ) : null

      const body = wrap ? (
        <ChatMessageContent>{children}</ChatMessageContent>
      ) : (
        children
      )

      return (
        <ChatMessageContext.Provider value={ctx}>
          <article
            ref={ref}
            data-slot="chat-message"
            data-from={from}
            data-status={status}
            aria-busy={status === "streaming" || undefined}
            className={cn(
              "group/message flex min-w-0",
              isConsole ? "gap-2" : "gap-3",
              !isConsole && from === "user" && "flex-row-reverse",
              className
            )}
            {...props}
          >
            {isConsole ? (
              <span
                aria-hidden="true"
                className={cn(
                  "w-3 shrink-0 select-none",
                  from === "user" ? "text-primary" : "text-on-surface-variant"
                )}
              >
                {from === "user" ? "›" : from === "tool" ? "⏺" : " "}
              </span>
            ) : (
              avatar && (
                <div data-slot="chat-message-avatar" className="shrink-0">
                  {avatar}
                </div>
              )
            )}
            <div
              className={cn(
                "flex min-w-0 flex-col gap-1",
                !isConsole && from === "user"
                  ? "max-w-[85%] items-end"
                  : "flex-1"
              )}
            >
              {header}
              {body}
              {actions && <ChatMessageActions>{actions}</ChatMessageActions>}
            </div>
          </article>
        </ChatMessageContext.Provider>
      )
    }
  )
)
ChatMessage.displayName = "ChatMessage"

const ChatMessageHeader = React.forwardRef<
  HTMLDivElement,
  React.ComponentProps<"div">
>(({ className, ...props }, ref) => {
  const { variant } = useChat()
  return (
    <div
      ref={ref}
      data-slot="chat-message-header"
      className={cn(
        "flex items-baseline gap-2 text-on-surface-variant",
        variant === "console" ? "text-xs" : "sd-type-label-medium",
        className
      )}
      {...props}
    />
  )
})
ChatMessageHeader.displayName = "ChatMessageHeader"

/** Styles for markdown-rendered HTML (any renderer). */
const proseClasses = cn(
  "min-w-0 break-words",
  "[&>:first-child]:mt-0 [&>:last-child]:mb-0",
  "[&_p]:my-3 [&_ul]:my-3 [&_ol]:my-3 [&_ul]:list-disc [&_ol]:list-decimal [&_ul]:pl-6 [&_ol]:pl-6 [&_li]:my-1 [&_li]:pl-1",
  "[&_h1]:mt-6 [&_h1]:mb-3 [&_h1]:text-xl [&_h1]:font-semibold [&_h2]:mt-6 [&_h2]:mb-2 [&_h2]:text-lg [&_h2]:font-semibold [&_h3]:mt-4 [&_h3]:mb-2 [&_h3]:text-base [&_h3]:font-semibold",
  "[&_a]:text-primary [&_a]:underline [&_a]:underline-offset-4",
  "[&_strong]:font-semibold [&_hr]:my-6 [&_hr]:border-outline-variant",
  "[&_blockquote]:my-3 [&_blockquote]:border-l-2 [&_blockquote]:border-outline [&_blockquote]:pl-4 [&_blockquote]:text-on-surface-variant",
  "[&_:not(pre)>code]:rounded-corner-xs [&_:not(pre)>code]:bg-surface-container-high [&_:not(pre)>code]:px-1.5 [&_:not(pre)>code]:py-0.5 [&_:not(pre)>code]:font-mono [&_:not(pre)>code]:text-[0.875em]",
  "[&_pre]:my-3 [&_pre]:overflow-x-auto [&_pre]:rounded-corner-md [&_pre]:bg-surface-container-low [&_pre]:p-4 [&_pre]:font-mono [&_pre]:text-sm",
  "[&_table]:my-3 [&_table]:w-full [&_table]:border-collapse [&_table]:text-sm [&_th]:border-b [&_th]:border-outline [&_th]:px-3 [&_th]:py-2 [&_th]:text-left [&_th]:font-medium [&_td]:border-b [&_td]:border-outline-variant [&_td]:px-3 [&_td]:py-2"
)

/** Blinking caret after the last block (or the text) while streaming. */
const caretClasses = cn(
  "[&:not(:has(>*))]:after:ml-0.5 [&:not(:has(>*))]:after:inline-block [&:not(:has(>*))]:after:h-[1.1em] [&:not(:has(>*))]:after:w-[0.5em] [&:not(:has(>*))]:after:translate-y-[0.2em] [&:not(:has(>*))]:after:animate-caret-blink [&:not(:has(>*))]:after:bg-current [&:not(:has(>*))]:after:content-['']",
  "[&>:last-child]:after:ml-0.5 [&>:last-child]:after:inline-block [&>:last-child]:after:h-[1.1em] [&>:last-child]:after:w-[0.5em] [&>:last-child]:after:translate-y-[0.2em] [&>:last-child]:after:animate-caret-blink [&>:last-child]:after:bg-current [&>:last-child]:after:content-['']",
  "motion-reduce:[&>:last-child]:after:animate-none motion-reduce:[&:not(:has(>*))]:after:animate-none"
)

const ChatMessageContent = React.forwardRef<
  HTMLDivElement,
  React.ComponentProps<"div">
>(({ className, ...props }, ref) => {
  const { variant } = useChat()
  const { from, status } = React.useContext(ChatMessageContext)
  const isConsole = variant === "console"
  return (
    <div
      ref={ref}
      data-slot="chat-message-content"
      className={cn(
        !isConsole && proseClasses,
        isConsole && "min-w-0 whitespace-pre-wrap break-words",
        !isConsole &&
          from === "user" &&
          "whitespace-pre-wrap rounded-corner-lg bg-surface-container-high px-4 py-2.5",
        isConsole && from === "user" && "text-primary",
        status === "error" &&
          (isConsole
            ? "text-sd-danger-text"
            : "rounded-corner-md bg-destructive-container px-4 py-3 text-destructive-container-foreground"),
        status === "streaming" && caretClasses,
        className
      )}
      {...props}
    />
  )
})
ChatMessageContent.displayName = "ChatMessageContent"

const ChatMessageActions = React.forwardRef<
  HTMLDivElement,
  React.ComponentProps<"div">
>(({ className, ...props }, ref) => {
  const { status } = React.useContext(ChatMessageContext)
  return (
    <div
      ref={ref}
      data-slot="chat-message-actions"
      className={cn(
        "flex items-center gap-1 text-on-surface-variant motion-m3",
        "opacity-0 group-hover/message:opacity-100 group-focus-within/message:opacity-100 [@media(hover:none)]:opacity-100",
        status === "streaming" && "hidden",
        className
      )}
      {...props}
    />
  )
})
ChatMessageActions.displayName = "ChatMessageActions"

type ChatCopyButtonProps = Omit<
  React.ComponentProps<typeof Button>,
  "onClick" | "children" | "value"
> & {
  /** Text to copy, or a function that returns it at click time. */
  value: string | (() => string)
  label?: string
  copiedLabel?: string
}

function ChatCopyButton({
  value,
  label = "Copy",
  copiedLabel = "Copied",
  variant = "ghost",
  size = "icon-sm",
  className,
  ...props
}: ChatCopyButtonProps) {
  const { copied, copy } = useCopyToClipboard()
  return (
    <Button
      type="button"
      variant={variant}
      size={size}
      aria-label={copied ? copiedLabel : label}
      title={copied ? copiedLabel : label}
      onClick={() => copy(typeof value === "function" ? value() : value)}
      className={cn("text-on-surface-variant", className)}
      {...props}
    >
      {copied ? <Check /> : <Copy />}
    </Button>
  )
}

/* -------------------------------------------------------------------------- */
/* Thinking                                                                   */
/* -------------------------------------------------------------------------- */

/** "The agent is working" indicator: three dots and an optional label. */
function ChatThinking({
  className,
  children,
  ...props
}: React.ComponentProps<"div">) {
  const { variant } = useChat()
  return (
    <div
      role="status"
      data-slot="chat-thinking"
      className={cn(
        "flex items-center gap-2 text-on-surface-variant",
        variant === "console" ? "pl-5" : "sd-type-body-medium",
        className
      )}
      {...props}
    >
      <span aria-hidden="true" className="flex items-center gap-1">
        {[0, 150, 300].map((delay) => (
          <span
            key={delay}
            className="size-1.5 animate-bounce rounded-corner-full bg-current motion-reduce:animate-pulse"
            style={{ animationDelay: `${delay}ms` }}
          />
        ))}
      </span>
      {children ?? <span className="sr-only">Thinking</span>}
    </div>
  )
}

/* -------------------------------------------------------------------------- */
/* Tool call                                                                  */
/* -------------------------------------------------------------------------- */

const toolStatusIcon: Record<ChatToolStatus, React.ReactNode> = {
  pending: <Circle className="text-outline" />,
  running: (
    <LoaderCircle className="animate-spin text-primary motion-reduce:animate-[spin_3s_linear_infinite]" />
  ),
  success: <CircleCheck className="text-sd-success-text" />,
  error: <CircleAlert className="text-sd-danger-text" />,
}

const toolStatusLabel: Record<ChatToolStatus, string> = {
  pending: "Pending",
  running: "Running",
  success: "Done",
  error: "Failed",
}

type ChatToolCallProps = Omit<React.ComponentProps<"details">, "title"> & {
  /** Tool name, e.g. `read_file`. */
  name: React.ReactNode
  status?: ChatToolStatus
  /** One-line summary next to the name (arguments, target path). */
  summary?: React.ReactNode
  /** Trailing meta, e.g. duration. */
  meta?: React.ReactNode
  /** Leading time, aligned with `ChatEvent` rows in the console. */
  timestamp?: React.ReactNode | Date
  /** Accessible label for the status icon. */
  statusLabel?: string
}

/**
 * Collapsible tool invocation (native `<details>`): status, name, summary;
 * the body holds `ChatToolCallSection`s with input and output.
 */
const ChatToolCall = React.forwardRef<HTMLDetailsElement, ChatToolCallProps>(
  (
    {
      className,
      name,
      status = "success",
      summary,
      meta,
      timestamp,
      statusLabel,
      children,
      ...props
    },
    ref
  ) => {
    const { variant } = useChat()
    const isConsole = variant === "console"
    const hasBody = React.Children.toArray(children).length > 0
    return (
      <details
        ref={ref}
        data-slot="chat-tool-call"
        data-status={status}
        className={cn(
          "group/tool min-w-0",
          !isConsole &&
            "rounded-corner-md border border-outline-variant bg-surface-container-lowest",
          className
        )}
        {...props}
      >
        <summary
          className={cn(
            "flex min-w-0 cursor-pointer list-none items-center gap-2 focus-ring-inset [&::-webkit-details-marker]:hidden",
            isConsole
              ? "rounded-corner-xs"
              : "h-10 rounded-corner-md px-3 state-layer sd-type-label-large",
            !hasBody && "pointer-events-none"
          )}
        >
          {timestamp != null && (
            <>
              <ChatTime
                value={timestamp}
                className="shrink-0 text-on-surface-variant"
              />
              <ChatSep />
            </>
          )}
          <span
            role="img"
            aria-label={statusLabel ?? toolStatusLabel[status]}
            className={cn(
            "flex shrink-0",
            isConsole ? "[&_svg]:size-3.5" : "[&_svg]:size-4"
          )}
          >
            {toolStatusIcon[status]}
          </span>
          <ChatSep />
          <span className="shrink-0 font-mono font-medium text-on-surface">
            {name}
          </span>
          {summary != null && <ChatSep />}
          {summary != null && (
            <span className="min-w-0 truncate font-mono text-on-surface-variant">
              {summary}
            </span>
          )}
          <span className="ml-auto flex shrink-0 items-center gap-2 text-on-surface-variant">
            {meta != null && <ChatSep />}
            {meta != null && <span className="tabular-nums text-xs">{meta}</span>}
            {hasBody && (
              <ChevronRight
                aria-hidden="true"
                className="size-4 motion-m3 group-open/tool:rotate-90"
              />
            )}
          </span>
        </summary>
        {hasBody && (
          <div
            className={cn(
              "flex flex-col gap-2",
              isConsole
                ? "ml-1.5 border-l border-outline-variant py-1 pl-4"
                : "border-t border-outline-variant p-3"
            )}
          >
            {children}
          </div>
        )}
      </details>
    )
  }
)
ChatToolCall.displayName = "ChatToolCall"

/** Labelled monospace block inside a tool call (input, output, diff). */
function ChatToolCallSection({
  className,
  label,
  children,
  ...props
}: React.ComponentProps<"div"> & { label?: React.ReactNode }) {
  return (
    <div
      data-slot="chat-tool-call-section"
      className={cn("flex min-w-0 flex-col gap-1", className)}
      {...props}
    >
      {label != null && (
        <span className="text-on-surface-variant sd-type-label-small uppercase">
          {label}
        </span>
      )}
      <pre className="max-h-80 overflow-auto rounded-corner-sm bg-surface-container-low px-3 py-2 font-mono text-xs leading-5 whitespace-pre-wrap break-words text-on-surface">
        {children}
      </pre>
    </div>
  )
}

/* -------------------------------------------------------------------------- */
/* Code block                                                                 */
/* -------------------------------------------------------------------------- */

type ChatCodeBlockProps = React.ComponentProps<"div"> & {
  code: string
  language?: string
  /** Show the copy button. Default `true`. */
  copyable?: boolean
}

function ChatCodeBlock({
  className,
  code,
  language,
  copyable = true,
  ...props
}: ChatCodeBlockProps) {
  return (
    <div
      data-slot="chat-code-block"
      className={cn(
        "my-3 min-w-0 overflow-hidden rounded-corner-md border border-outline-variant bg-surface-container-low",
        className
      )}
      {...props}
    >
      {(language || copyable) && (
        <div className="flex h-9 items-center justify-between border-b border-outline-variant pl-4 pr-1 text-on-surface-variant sd-type-label-medium">
          <span className="font-mono">{language}</span>
          {copyable && <ChatCopyButton value={code} label="Copy code" />}
        </div>
      )}
      <pre className="m-0! overflow-x-auto rounded-none! bg-transparent! p-4 font-mono text-sm leading-6">
        <code>{code}</code>
      </pre>
    </div>
  )
}

/* -------------------------------------------------------------------------- */
/* Console event                                                              */
/* -------------------------------------------------------------------------- */

const eventLevel: Record<
  ChatEventLevel,
  { icon: React.ReactNode; className: string }
> = {
  debug: { icon: <Bug />, className: "text-on-surface-variant" },
  info: { icon: <Info />, className: "text-sd-info-text" },
  success: { icon: <CircleCheck />, className: "text-sd-success-text" },
  warning: { icon: <TriangleAlert />, className: "text-sd-warning-text" },
  error: { icon: <CircleAlert />, className: "text-sd-danger-text" },
}

type ChatEventProps = React.ComponentProps<"div"> & {
  level?: ChatEventLevel
  timestamp?: React.ReactNode | Date
  /** Emitter, e.g. agent or tool name. */
  source?: React.ReactNode
  /** Override the level icon; `null` hides it. */
  icon?: React.ReactNode
}

/**
 * One line of agent activity: time, level, source, message. Off-screen rows
 * skip rendering work (`content-visibility`), so long streams stay fast.
 */
const ChatEvent = React.memo(
  React.forwardRef<HTMLDivElement, ChatEventProps>(
    (
      { className, level = "info", timestamp, source, icon, children, ...props },
      ref
    ) => {
      const lvl = eventLevel[level]
      return (
        <div
          ref={ref}
          data-slot="chat-event"
          data-level={level}
          className={cn(
            "flex min-w-0 items-start gap-2 font-mono text-[13px] leading-6 [contain-intrinsic-size:auto_24px] [content-visibility:auto]",
            level === "error" && "text-sd-danger-text",
            level === "debug" && "text-on-surface-variant",
            className
          )}
          {...props}
        >
          {timestamp != null && (
            <>
              <ChatTime
                value={timestamp}
                className="shrink-0 text-on-surface-variant"
              />
              <ChatSep />
            </>
          )}
          {icon !== null && (
            <>
              <span
                role="img"
                aria-label={level}
                className={cn(
                  "flex h-6 shrink-0 items-center [&_svg]:size-3.5",
                  lvl.className
                )}
              >
                {icon ?? lvl.icon}
              </span>
              <ChatSep />
            </>
          )}
          {source != null && (
            <>
              <span className="shrink-0 font-medium text-primary">{source}</span>
              <ChatSep />
            </>
          )}
          <span className="min-w-0 flex-1 whitespace-pre-wrap break-words">
            {children}
          </span>
        </div>
      )
    }
  )
)
ChatEvent.displayName = "ChatEvent"

/* -------------------------------------------------------------------------- */
/* Empty state & suggestions                                                  */
/* -------------------------------------------------------------------------- */

function ChatEmpty({
  className,
  icon,
  title,
  description,
  children,
  ...props
}: Omit<React.ComponentProps<"div">, "title"> & {
  icon?: React.ReactNode
  title?: React.ReactNode
  description?: React.ReactNode
}) {
  return (
    <div
      data-slot="chat-empty"
      className={cn(
        "m-auto flex max-w-xl flex-col items-center gap-3 px-4 py-12 text-center",
        className
      )}
      {...props}
    >
      {icon && (
        <div className="mb-2 flex size-14 items-center justify-center rounded-corner-lg bg-primary-container text-primary-container-foreground [&_svg]:size-7">
          {icon}
        </div>
      )}
      {title && <h2 className="sd-type-headline-small text-on-surface">{title}</h2>}
      {description && (
        <p className="sd-type-body-medium text-on-surface-variant">{description}</p>
      )}
      {children}
    </div>
  )
}

function ChatSuggestions({ className, ...props }: React.ComponentProps<"div">) {
  return (
    <div
      data-slot="chat-suggestions"
      className={cn("flex flex-wrap justify-center gap-2 pt-2", className)}
      {...props}
    />
  )
}

/** Suggestion chip. `onSelect` receives `value` (or the text child). */
const ChatSuggestion = React.forwardRef<
  HTMLButtonElement,
  Omit<React.ComponentProps<"button">, "onSelect" | "value"> & {
    value?: string
    onSelect?: (value: string) => void
  }
>(({ className, value, onSelect, onClick, children, ...props }, ref) => (
  <button
    ref={ref}
    type="button"
    data-slot="chat-suggestion"
    onClick={(e) => {
      onClick?.(e)
      if (!e.defaultPrevented)
        onSelect?.(value ?? (typeof children === "string" ? children : ""))
    }}
    className={cn(
      "inline-flex h-8 items-center gap-2 rounded-corner-sm border border-outline-variant px-3 text-on-surface-variant state-layer focus-ring motion-m3 sd-type-label-large state-disabled-content [&_svg]:size-[18px]",
      className
    )}
    {...props}
  >
    {children}
  </button>
))
ChatSuggestion.displayName = "ChatSuggestion"

/* -------------------------------------------------------------------------- */
/* Composer                                                                   */
/* -------------------------------------------------------------------------- */

type ChatComposerProps = Omit<
  React.ComponentProps<"form">,
  "onSubmit" | "onChange" | "defaultValue"
> & {
  value?: string
  defaultValue?: string
  onValueChange?: (value: string) => void
  /** Called with the trimmed text. Not called while `loading`. */
  onSubmit?: (value: string) => void
  /** Shown as a stop button while `loading`; also bound to Escape. */
  onStop?: () => void
  /** The agent is responding: the send button becomes stop. */
  loading?: boolean
  disabled?: boolean
  placeholder?: string
  /** Rows before the textarea scrolls. Default 8 (console: 4). */
  maxRows?: number
  /** Enter sends, Shift+Enter adds a line. Ctrl/⌘+Enter always sends. */
  submitOnEnter?: boolean
  /** Left slot of the action row: attach, model picker, mode toggles. */
  toolbar?: React.ReactNode
  /** Small text under the composer (disclaimer, shortcut hint). */
  hint?: React.ReactNode
  sendLabel?: string
  stopLabel?: string
  autoFocus?: boolean
  textareaProps?: Omit<
    React.ComponentProps<"textarea">,
    "value" | "defaultValue" | "onChange" | "disabled" | "placeholder"
  >
}

const ChatComposer = React.forwardRef<HTMLTextAreaElement, ChatComposerProps>(
  (
    {
      className,
      value: valueProp,
      defaultValue = "",
      onValueChange,
      onSubmit,
      onStop,
      loading = false,
      disabled = false,
      placeholder = "Send a message…",
      maxRows,
      submitOnEnter = true,
      toolbar,
      hint,
      sendLabel = "Send",
      stopLabel = "Stop",
      autoFocus,
      textareaProps,
      ...props
    },
    ref
  ) => {
    const { variant, scrollToBottom } = useChat()
    const isConsole = variant === "console"
    const [inner, setInner] = React.useState(defaultValue)
    const controlled = valueProp !== undefined
    const value = controlled ? valueProp : inner
    const textareaRef = React.useRef<HTMLTextAreaElement>(null)
    const rows = maxRows ?? (isConsole ? 4 : 8)

    const setValue = React.useCallback(
      (next: string) => {
        if (!controlled) setInner(next)
        onValueChange?.(next)
      },
      [controlled, onValueChange]
    )

    // Grow with the content up to `rows` lines.
    React.useLayoutEffect(() => {
      const ta = textareaRef.current
      if (!ta) return
      ta.style.height = "auto"
      ta.style.height = `${ta.scrollHeight}px`
    }, [value])

    const canSend = !disabled && !loading && value.trim().length > 0

    const submit = () => {
      if (!canSend) return
      onSubmit?.(value.trim())
      setValue("")
      scrollToBottom()
    }

    const onKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
      textareaProps?.onKeyDown?.(e)
      if (e.defaultPrevented || e.nativeEvent.isComposing) return
      if (e.key === "Escape" && loading && onStop) {
        e.preventDefault()
        onStop()
        return
      }
      if (e.key !== "Enter") return
      if (e.metaKey || e.ctrlKey || (submitOnEnter && !e.shiftKey)) {
        e.preventDefault()
        submit()
      }
    }

    const showStop = loading && onStop
    const action = (
      <Button
        type={showStop ? "button" : "submit"}
        variant={isConsole ? "ghost" : "default"}
        size={isConsole ? "icon-sm" : "icon"}
        aria-label={showStop ? stopLabel : sendLabel}
        title={showStop ? stopLabel : sendLabel}
        disabled={showStop ? false : !canSend}
        onClick={showStop ? onStop : undefined}
        // default: 48x48 visible, not only a 48px touch area around a 40px button (WCAG 2.5.8, M3 target)
        className={cn("shrink-0", !isConsole && "size-12")}
      >
        {showStop ? <Square className="fill-current" /> : <ArrowUp />}
      </Button>
    )

    return (
      <form
        data-slot="chat-composer"
        data-loading={loading || undefined}
        onSubmit={(e) => {
          e.preventDefault()
          submit()
        }}
        className={cn(
          "shrink-0",
          isConsole
            ? "border-t border-outline-variant px-3 py-1.5"
            : "mx-auto w-full max-w-3xl px-4 pb-4",
          className
        )}
        {...props}
      >
        <div
          className={cn(
            "flex min-w-0",
            // The textarea draws no outline: the box shows the same 3px ring as focus-ring while it has keyboard
            // focus (WCAG 2.4.7, 2.4.13), outside the card, inside the console row (the Chat clips its edges).
            "has-[textarea:focus-visible]:outline-solid has-[textarea:focus-visible]:outline-[length:var(--sd-focus-indicator-thickness)] has-[textarea:focus-visible]:outline-[color:var(--ring)]",
            isConsole
              ? "items-start gap-2 rounded-corner-xs has-[textarea:focus-visible]:outline-offset-[calc(var(--sd-focus-indicator-thickness)*-1)]"
              : "flex-col gap-2 rounded-corner-xl border border-outline-variant bg-surface-container-high p-3 motion-m3 has-[textarea:focus-visible]:border-outline has-[textarea:focus-visible]:outline-offset-[var(--sd-focus-indicator-outer-offset)]",
            disabled && "opacity-60"
          )}
        >
          {isConsole && (
            <span aria-hidden="true" className="select-none leading-8 text-primary">
              ❯
            </span>
          )}
          <textarea
            rows={1}
            autoFocus={autoFocus}
            aria-label={textareaProps?.["aria-label"] ?? placeholder}
            {...textareaProps}
            ref={mergeRefs(textareaRef, ref)}
            value={value}
            disabled={disabled}
            placeholder={placeholder}
            onChange={(e) => setValue(e.target.value)}
            onKeyDown={onKeyDown}
            style={{ maxHeight: `${rows}lh`, ...textareaProps?.style }}
            className={cn(
              "min-w-0 resize-none overflow-y-auto bg-transparent text-on-surface outline-none placeholder:text-on-surface-variant disabled:cursor-not-allowed",
              isConsole
                ? "flex-1 py-1 font-mono text-[13px] leading-6"
                : "w-full px-1 sd-type-body-large",
              textareaProps?.className
            )}
          />
          {isConsole ? (
            action
          ) : (
            <div className="flex items-center gap-2">
              <div className="flex min-w-0 flex-1 items-center gap-1">
                {toolbar}
              </div>
              {action}
            </div>
          )}
        </div>
        {hint != null && (
          <p
            className={cn(
              "mt-2 text-center text-on-surface-variant",
              isConsole ? "text-xs" : "sd-type-body-small"
            )}
          >
            {hint}
          </p>
        )}
      </form>
    )
  }
)
ChatComposer.displayName = "ChatComposer"

export {
  Chat,
  ChatHeader,
  ChatLiveIndicator,
  ChatMessages,
  ChatMessage,
  ChatMessageHeader,
  ChatMessageContent,
  ChatMessageActions,
  ChatCopyButton,
  ChatThinking,
  ChatToolCall,
  ChatToolCallSection,
  ChatCodeBlock,
  ChatEvent,
  ChatEmpty,
  ChatSuggestions,
  ChatSuggestion,
  ChatComposer,
  chatVariants,
  useChat,
  useStickToBottom,
  useCopyToClipboard,
}
export type {
  ChatProps,
  ChatVariant,
  ChatRole,
  ChatMessageProps,
  ChatMessageStatus,
  ChatMessagesProps,
  ChatToolCallProps,
  ChatToolStatus,
  ChatEventProps,
  ChatEventLevel,
  ChatCodeBlockProps,
  ChatCopyButtonProps,
  ChatComposerProps,
}
