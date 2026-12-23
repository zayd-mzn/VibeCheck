import { Check, Copy, Moon, Sun } from "lucide-react";
import { type ComponentProps, type ReactNode, useEffect, useRef, useState } from "react";
import { copyText } from "../lib/browser";

const VARIANTS = {
  primary: "bg-brand text-white hover:bg-brand-press",
  outline: "border border-line bg-surface hover:border-ink",
};

export function Button({
  variant = "outline",
  className = "",
  ...props
}: ComponentProps<"button"> & { variant?: keyof typeof VARIANTS }) {
  return (
    <button
      type="button"
      className={`inline-flex min-h-11 items-center justify-center gap-2 rounded-md px-4 text-sm font-semibold whitespace-nowrap transition active:translate-y-px disabled:opacity-60 sm:min-h-10 ${VARIANTS[variant]} ${className}`}
      {...props}
    />
  );
}

export function CopyButton({ text, children, ...props }: { text: () => string; children: ReactNode } & Omit<ComponentProps<typeof Button>, "onClick">) {
  const [state, setState] = useState<"idle" | "done" | "failed">("idle");
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  useEffect(() => () => clearTimeout(timer.current), []);

  async function copy() {
    setState((await copyText(text())) ? "done" : "failed");
    clearTimeout(timer.current);
    timer.current = setTimeout(() => setState("idle"), 2000);
  }
  return (
    <Button onClick={copy} {...props}>
      {state === "done" ? <Check size={16} aria-hidden /> : <Copy size={16} aria-hidden />}
      <span aria-live="polite">{state === "idle" ? children : state === "done" ? "Copied" : "Couldn't copy"}</span>
    </Button>
  );
}

function ThemeToggle() {
  const [dark, setDark] = useState(() => document.documentElement.classList.contains("dark"));
  function toggle() {
    const next = !dark;
    document.documentElement.classList.toggle("dark", next);
    try {
      localStorage.setItem("vibecheck_theme", next ? "dark" : "light");
    } catch {
      // The choice just won't be remembered.
    }
    setDark(next);
  }
  return (
    <button
      type="button"
      onClick={toggle}
      aria-label={dark ? "Use light theme" : "Use dark theme"}
      className="grid size-11 place-items-center rounded-md text-quiet transition hover:bg-sunken hover:text-ink"
    >
      {dark ? <Sun size={18} /> : <Moon size={18} />}
    </button>
  );
}

export function Header({ name, onHome, children }: { name: string; onHome?: () => void; children?: ReactNode }) {
  return (
    <header className="sticky top-0 z-10 border-b border-line bg-page print:static">
      <div className="mx-auto flex h-16 max-w-6xl items-center gap-2 px-4 sm:px-6">
        <button type="button" onClick={onHome} disabled={!onHome} className="mr-auto flex min-h-11 items-center gap-2.5 rounded-md">
          <img src="/favicon.svg" alt="" className="size-7" />
          <span className="text-lg font-extrabold tracking-tight">{name}</span>
        </button>
        <div className="flex items-center gap-2 print:hidden">
          {children}
          <ThemeToggle />
        </div>
      </div>
    </header>
  );
}

const GRADE_COLOR: Record<string, string> = { A: "text-good", B: "text-good", C: "text-medium", D: "text-high", F: "text-critical" };

export function Grade({ value, className = "" }: { value: string | null; className?: string }) {
  return (
    <span
      role="img"
      aria-label={value ? `Grade ${value}` : "No grade"}
      className={`grid shrink-0 place-items-center rounded-[10px] border-2 border-current font-black leading-none ${GRADE_COLOR[value ?? ""] ?? "text-quiet"} ${className}`}
    >
      {value ?? "?"}
    </span>
  );
}

export function Notice({ children }: { children: ReactNode }) {
  return (
    <div role="alert" className="rounded-md border border-brand bg-tint px-4 py-3 text-sm">
      {children}
    </div>
  );
}
