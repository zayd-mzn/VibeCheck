import type { Meta, ScanProgress, ScanResult } from "./types";

// Empty means same origin, which is how the Docker setup serves it.
const BASE = (import.meta.env.VITE_API_URL ?? "").replace(/\/$/, "");
const POLL_MS = 1500;

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(BASE + path, init);
  } catch {
    throw new ApiError("We can't reach the server. Check that it is running.", 0);
  }
  const body = await res.json().catch(() => null);
  if (!res.ok || res.status === 202) {
    const detail = typeof body?.detail === "string" ? body.detail : null;
    const fallback = res.status === 413 ? "This file is too large." : "Something went wrong. Please try again.";
    throw new ApiError(detail ?? fallback, res.status);
  }
  return body as T;
}

function form(fields: Record<string, string | File>) {
  const body = new FormData();
  for (const [key, value] of Object.entries(fields)) body.append(key, value);
  return { method: "POST", body };
}

type Submitted = { scan_id: string; repo_name: string };
const scan = (id: string) => `/api/scan/${encodeURIComponent(id)}`;

export const api = {
  meta: () => request<Meta>("/api/meta"),
  scanGithub: (url: string, token: string) => request<Submitted>("/api/scan/github", form({ url, token })),
  scanZip: (file: File) => request<Submitted>("/api/scan/zip", form({ file })),
  progress: (id: string) => request<ScanProgress>(`${scan(id)}/progress`),
  result: (id: string) => request<ScanResult>(`${scan(id)}/result`),
  share: (id: string) => request<unknown>(`${scan(id)}/share`, { method: "POST" }),
};

export const isFinished = (p: ScanProgress) => p.status === "done" || p.status === "error";

/** Follow a scan over WebSocket, switching to polling if the socket closes early. */
export function followScan(
  id: string,
  onProgress: (p: ScanProgress) => void,
  onError: (e: ApiError) => void,
): () => void {
  let stopped = false;
  let timer: ReturnType<typeof setTimeout> | undefined;

  const handle = (p: ScanProgress) => {
    if (stopped) return;
    if (isFinished(p)) stop();
    onProgress(p);
  };

  async function poll() {
    if (stopped) return;
    try {
      handle(await api.progress(id));
    } catch (e) {
      // A dropped connection can recover; an expired scan cannot.
      if (!stopped && e instanceof ApiError && e.status >= 400 && e.status < 500) {
        stop();
        onError(e);
      }
    }
    if (!stopped) timer = setTimeout(poll, POLL_MS);
  }

  const socket = new WebSocket(`${(BASE || location.origin).replace(/^http/, "ws")}/ws${scan(id).slice(4)}`);
  socket.onmessage = (e) => handle(JSON.parse(e.data));
  socket.onclose = () => void poll();

  function stop() {
    stopped = true;
    clearTimeout(timer);
    socket.close();
  }
  return stop;
}
