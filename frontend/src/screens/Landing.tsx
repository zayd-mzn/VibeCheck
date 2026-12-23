import { ArrowRight } from "lucide-react";
import { CodeBlock } from "../components/FindingCard";
import { HeroScanner } from "../components/HeroScanner";
import { ScanForm } from "../components/ScanForm";
import { Grade, Header, Notice } from "../components/ui";
import { duration, location, plural } from "../lib/format";
import { SAMPLE, SAMPLE_REPO } from "../lib/sample";
import { loadRecent } from "../lib/storage";
import type { Meta } from "../lib/types";

function SampleReport() {
  return (
    <section aria-label="Example report" className="rounded-[10px] border border-line bg-surface">
      <div className="flex items-center gap-4 border-b border-line p-5">
        <Grade value="D" className="size-16 text-4xl" />
        <div className="min-w-0">
          <p className="text-sm text-quiet">Example report for {SAMPLE_REPO}</p>
          <p className="text-lg font-bold">Fix one problem first</p>
        </div>
      </div>
      <div className="p-5">
        <p className="flex items-center gap-2 text-sm font-semibold text-critical">
          <span className="size-2 rounded-full bg-critical" aria-hidden /> Critical
        </p>
        <h2 className="mt-1.5 text-lg leading-snug font-semibold">{SAMPLE.title}</h2>
        <p className="mt-1.5 font-mono text-[13px] text-quiet">{location(SAMPLE)}</p>
        <p className="mt-3 leading-relaxed text-quiet">{SAMPLE.description}</p>
        <div className="mt-4 space-y-3">
          <CodeBlock label="Problem" code={SAMPLE.vuln_code} />
          <CodeBlock label="Fix" code={SAMPLE.fix_code} good />
        </div>
      </div>
    </section>
  );
}

export function Landing({ meta, offline, onOpen }: { meta: Meta | null; offline: boolean; onOpen: (id: string) => void }) {
  const recent = loadRecent();
  return (
    <div className="flex min-h-dvh flex-col">
      <Header name={meta?.name ?? "VibeCheck"} />
      <main className="flex-1">
        <section className="mx-auto max-w-3xl px-4 pt-8 sm:px-6 sm:pt-9">
          <h1 className="text-center text-[2.6rem] leading-[1.05] font-extrabold tracking-tight sm:text-6xl lg:text-7xl">
            <span className="hero-line">
              <span>Your app is live.</span>
            </span>
            <span className="hero-line">
              <span>Is it safe?</span>
            </span>
          </h1>
          <p className="hero-enter mx-auto mt-5 max-w-[50ch] text-center text-lg leading-relaxed text-balance text-quiet [animation-delay:.25s]">
            Built it with AI? Find the security holes before someone else does. Each one is explained in plain English, with a fix you can copy.
          </p>
          <div className="hero-enter mx-auto mt-7 max-w-2xl space-y-4 [animation-delay:.35s]">
            {offline && <Notice>We can't reach the scan server. Check that it is running, then reload this page.</Notice>}
            <ScanForm meta={meta} onStarted={onOpen} />
          </div>
        </section>

        <div className="hero-enter [animation-delay:.5s]">
          <HeroScanner />
        </div>

        {recent.length > 0 && (
          <section className="mx-auto w-full max-w-2xl px-4 pb-12 sm:px-6">
            <h2 className="font-semibold">Your recent scans</h2>
            <ul className="mt-3 divide-y divide-line border-y border-line">
              {recent.map((s) => (
                <li key={s.scan_id}>
                  <button type="button" onClick={() => onOpen(s.scan_id)} className="group flex min-h-14 w-full items-center gap-3 text-left text-sm">
                    <Grade value={s.grade} className="size-8 rounded-md text-base" />
                    <span className="min-w-0 flex-1 truncate font-mono text-[13px] group-hover:underline">{s.repo_name}</span>
                    <span className="text-quiet">{plural(s.findings, "problem")}</span>
                    <ArrowRight size={16} aria-hidden className="text-quiet transition group-hover:translate-x-0.5" />
                  </button>
                </li>
              ))}
            </ul>
          </section>
        )}
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <div className="grid grid-cols-[minmax(0,1fr)] items-center gap-12 border-t border-line py-14 lg:grid-cols-[minmax(0,1fr)_minmax(0,27rem)] lg:gap-16 lg:py-20">
            {meta && (
              <section>
                <h2 className="text-2xl font-bold tracking-tight">What happens in a scan</h2>
                <ol className="mt-5 space-y-3">
                  {meta.steps.map((s, i) => (
                    <li key={s.id} className="flex gap-4">
                      <span className="w-5 shrink-0 text-right font-semibold text-brand tabular-nums">{i + 1}</span>
                      {s.label}
                    </li>
                  ))}
                </ol>
              </section>
            )}
            <SampleReport />
          </div>
          {meta && (
            <div className="grid gap-12 border-t border-line py-14 lg:grid-cols-2 lg:gap-16 lg:py-20">
              <section>
                <h2 className="text-2xl font-bold tracking-tight">{meta.languages.length} languages</h2>
                <ul className="mt-5 flex flex-wrap gap-2">
                  {meta.languages.map((l) => (
                    <li key={l.id} title={l.extensions.join(" ")} className="rounded-md bg-sunken px-3 py-1.5 text-sm font-medium">
                      {l.label}
                    </li>
                  ))}
                </ul>
              </section>
              <section>
                <h2 className="text-2xl font-bold tracking-tight">Your code</h2>
                <p className="mt-3 max-w-[60ch] leading-relaxed text-quiet">
                  We delete it as soon as the scan ends. An AI service reads it during the scan, and we hide the passwords and keys we recognise first. Reports disappear after {duration(meta.retention.result_seconds)}, or {duration(meta.retention.share_seconds)} if you share them.
                </p>
              </section>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
