import { FileArchive, Upload } from "lucide-react";
import { type DragEvent, type FormEvent, useRef, useState } from "react";
import { api } from "../lib/api";
import type { Meta } from "../lib/types";
import { Button, Notice } from "./ui";

const field =
  "h-12 w-full min-w-0 rounded-md border border-line bg-sunken px-4 text-base placeholder:text-quiet focus:border-ink focus:bg-surface";

export function ScanForm({ meta, onStarted }: { meta: Meta | null; onStarted: (id: string) => void }) {
  const [mode, setMode] = useState<"github" | "zip">("github");
  const [url, setUrl] = useState("");
  const [token, setToken] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const picker = useRef<HTMLInputElement>(null);
  const maxMb = meta?.limits.max_size_mb;

  async function run(start: () => Promise<{ scan_id: string }>) {
    setBusy(true);
    setError(null);
    try {
      onStarted((await start()).scan_id);
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  }

  function submit(e: FormEvent) {
    e.preventDefault();
    if (mode === "github") {
      if (!url.trim()) return setError("Paste the link to your GitHub repository.");
      void run(() => api.scanGithub(url.trim(), token.trim()));
    } else {
      if (!file) return setError("Choose a ZIP of your project.");
      void run(() => api.scanZip(file));
    }
  }

  function choose(next: File | undefined) {
    if (!next) return;
    if (!next.name.toLowerCase().endsWith(".zip")) return setError("Please choose a .zip file.");
    if (maxMb && next.size > maxMb * 1024 * 1024) return setError(`This file is over the ${maxMb} MB limit.`);
    setError(null);
    setFile(next);
  }

  function drop(e: DragEvent) {
    e.preventDefault();
    setDragging(false);
    choose(e.dataTransfer.files[0]);
  }

  const submitButton = (
    <Button type="submit" variant="primary" disabled={busy} className={`h-12 px-6 text-base ${mode === "zip" ? "w-full" : ""}`}>
      {busy ? "Starting…" : "Scan my code"}
    </Button>
  );

  return (
    <div>
      <form onSubmit={submit} className="rounded-[10px] border border-ink bg-surface dark:border-line">
        <div className="flex border-b border-line px-2" role="group" aria-label="Where is your code?">
          {(["github", "zip"] as const).map((m) => (
            <button
              key={m}
              type="button"
              aria-pressed={mode === m}
              onClick={() => {
                setMode(m);
                setError(null);
              }}
              className={`-mb-px min-h-12 border-b-2 px-4 text-sm font-semibold transition ${mode === m ? "border-brand" : "border-transparent text-quiet hover:text-ink"}`}
            >
              {m === "github" ? "GitHub link" : "ZIP file"}
            </button>
          ))}
        </div>

        <div className="space-y-3 p-4">
          {mode === "github" ? (
            <>
              <div className="flex flex-col gap-3 sm:flex-row">
                <label htmlFor="repo" className="sr-only">
                  Repository link
                </label>
                <input id="repo" type="text" inputMode="url" autoComplete="url" spellCheck={false} value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://github.com/you/your-app" className={field} />
                {submitButton}
              </div>
              <details className="text-sm">
                <summary className="inline-flex min-h-8 items-center text-quiet underline underline-offset-4 hover:text-ink">My repository is private</summary>
                <label htmlFor="token" className="mt-3 mb-2 block font-semibold">
                  GitHub access token
                </label>
                <input id="token" type="password" autoComplete="off" value={token} onChange={(e) => setToken(e.target.value)} className={field} />
                <p className="mt-2 text-quiet">
                  <a className="underline underline-offset-4 hover:text-ink" href="https://github.com/settings/personal-access-tokens/new" target="_blank" rel="noreferrer">
                    Create one on GitHub
                  </a>{" "}
                  with read-only access to Contents. We use it once to download, then forget it.
                </p>
              </details>
            </>
          ) : (
            <>
              <button
                type="button"
                onClick={() => picker.current?.click()}
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragging(true);
                }}
                onDragLeave={() => setDragging(false)}
                onDrop={drop}
                className={`flex min-h-32 w-full flex-col items-center justify-center gap-2 rounded-md border border-dashed px-4 text-sm transition ${dragging ? "border-brand bg-tint" : "border-quiet bg-sunken hover:border-ink"}`}
              >
                {file ? <FileArchive size={22} aria-hidden /> : <Upload size={22} aria-hidden />}
                <span className="max-w-full font-semibold break-all">{file ? file.name : "Drop your ZIP here, or click to choose"}</span>
                {maxMb && !file && <span className="text-quiet">Up to {maxMb} MB</span>}
              </button>
              <input ref={picker} type="file" accept=".zip" aria-label="ZIP file" className="hidden" onChange={(e) => choose(e.target.files?.[0])} />
            </>
          )}

          {mode === "zip" && submitButton}
          {error && <Notice>{error}</Notice>}
        </div>
      </form>

      {mode === "github" && !!meta?.example_repos.length && (
        <p className="mt-4 text-center text-sm text-quiet">
          No repository handy? Try a deliberately unsafe{" "}
          {meta.example_repos.map((r, i) => (
            <span key={r.url}>
              {i > 0 && (i === meta.example_repos.length - 1 ? " or " : ", ")}
              <button type="button" onClick={() => setUrl(r.url)} className="font-semibold text-ink underline underline-offset-4 hover:text-brand">
                {r.label}
              </button>
            </span>
          ))}
          .
        </p>
      )}
    </div>
  );
}
