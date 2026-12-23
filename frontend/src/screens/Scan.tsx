import { Check } from "lucide-react";
import { useEffect, useState } from "react";
import { Button, Header } from "../components/ui";
import { ApiError, api, followScan } from "../lib/api";
import { duration } from "../lib/format";
import { forgetScan, rememberScan } from "../lib/storage";
import type { Meta, ScanProgress, ScanResult } from "../lib/types";
import { Report } from "./Report";

function Elapsed() {
  const [start] = useState(Date.now);
  const [now, setNow] = useState(start);
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);
  return <span className="tabular-nums">{duration((now - start) / 1000)}</span>;
}

function Progress({ progress, meta }: { progress: ScanProgress | null; meta: Meta | null }) {
  const steps = meta?.steps ?? [];
  const current = steps.findIndex((s) => s.id === progress?.status);
  return (
    <main className="mx-auto w-full max-w-xl px-4 py-12 sm:px-6 sm:py-20">
      <h1 className="text-3xl font-extrabold tracking-tight">Scanning your code</h1>
      <p className="mt-2 font-mono text-sm break-all text-quiet">{progress?.repo_name || "\u00a0"}</p>

      <ol className="mt-8 rounded-[10px] border border-line bg-surface p-5 sm:p-6">
        {steps.map((s, i) => {
          const done = i < current;
          const active = i === current;
          return (
            <li key={s.id} aria-current={active ? "step" : undefined} className="relative flex gap-4 pb-6 last:pb-0">
              {i < steps.length - 1 && <span aria-hidden className={`absolute top-6 bottom-0 left-[11px] w-0.5 ${done ? "bg-brand" : "bg-line"}`} />}
              <span aria-hidden className={`z-1 grid size-6 shrink-0 place-items-center rounded-full border-2 ${done ? "border-brand bg-brand text-white" : active ? "border-brand bg-surface" : "border-line bg-surface"}`}>
                {done && <Check size={14} strokeWidth={3} />}
                {active && <span className="size-2.5 animate-pulse rounded-full bg-brand" />}
              </span>
              <span className="min-w-0">
                <span className={active ? "font-semibold" : done ? "" : "text-quiet"}>{s.label}</span>
                {active && progress?.log_line && <span className="mt-0.5 block text-sm text-quiet">{progress.log_line}</span>}
              </span>
            </li>
          );
        })}
      </ol>
      <p className="sr-only" aria-live="polite">{steps[current]?.label}</p>
      <p className="mt-5 text-sm text-quiet">
        {current < 0 ? "Waiting for a free scanner. " : ""}You can leave this page open or come back to this link. <Elapsed />
      </p>
    </main>
  );
}

export function Scan({ id, meta, onHome }: { id: string; meta: Meta | null; onHome: () => void }) {
  const [progress, setProgress] = useState<ScanProgress | null>(null);
  const [result, setResult] = useState<ScanResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    let stop = () => {};

    const fail = (e: Error) => {
      if (!active) return;
      if (e instanceof ApiError && e.status === 404) forgetScan(id);
      setError(e.message);
    };
    const load = () =>
      api.result(id).then((r) => {
        if (!active) return;
        rememberScan(r);
        setResult(r);
      });

    // Finished reports load straight away; 202 means the scan is still running.
    load().catch((e: Error) => {
      if (!active) return;
      if (!(e instanceof ApiError) || e.status !== 202) return fail(e);
      stop = followScan(
        id,
        (p) => {
          setProgress(p);
          if (p.status === "done") load().catch(fail);
          if (p.status === "error") setError(p.error ?? "The scan failed. Please try again.");
        },
        fail,
      );
    });
    return () => {
      active = false;
      stop();
    };
  }, [id]);

  if (result) return <Report result={result} meta={meta} onHome={onHome} />;
  return (
    <>
      <Header name={meta?.name ?? "VibeCheck"} onHome={onHome} />
      {error ? (
        <main className="mx-auto w-full max-w-xl px-4 py-12 sm:px-6 sm:py-20" role="alert">
          <h1 className="text-3xl font-extrabold tracking-tight">We couldn't show this scan</h1>
          <p className="mt-4 leading-relaxed text-quiet">{error}</p>
          <Button variant="primary" className="mt-8" onClick={onHome}>
            Start a new scan
          </Button>
        </main>
      ) : (
        <Progress progress={progress} meta={meta} />
      )}
    </>
  );
}
