import { Download, Link, Plus, Printer, Search } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { FindingCard } from "../components/FindingCard";
import { Button, CopyButton, Grade, Header } from "../components/ui";
import { api } from "../lib/api";
import { copyText, downloadText } from "../lib/browser";
import { duration, fixPrompt, plural, reportName, SEVERITY, toMarkdown, verdict } from "../lib/format";
import type { Meta, ScanResult, Severity } from "../lib/types";

const SEVERITIES = Object.keys(SEVERITY) as Severity[];

function ShareButton({ id, days }: { id: string; days: string | null }) {
  const [label, setLabel] = useState("Share");
  async function share() {
    try {
      await api.share(id);
      const url = `${window.location.origin}${window.location.pathname}?scan=${id}`;
      setLabel((await copyText(url)) ? `Link copied${days ? `, works for ${days}` : ""}` : "Copy the address bar");
    } catch (e) {
      setLabel((e as Error).message);
    }
    setTimeout(() => setLabel("Share"), 4000);
  }
  return (
    <Button onClick={share} className="max-sm:px-3">
      <Link size={16} aria-hidden />
      <span aria-live="polite">{label}</span>
    </Button>
  );
}

export function Report({ result: r, meta, onHome }: { result: ScanResult; meta: Meta | null; onHome: () => void }) {
  const [only, setOnly] = useState<Severity | null>(null);
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(() => new Set(r.findings.slice(0, 1).map((f) => f.id)));
  const { title, text } = verdict(r);

  // Browsers name a saved PDF after the page title, so swap it while printing.
  useEffect(() => {
    const pageTitle = document.title;
    const before = () => { document.title = reportName(r.repo_name); };
    const after = () => { document.title = pageTitle; };
    window.addEventListener("beforeprint", before);
    window.addEventListener("afterprint", after);
    return () => {
      after();
      window.removeEventListener("beforeprint", before);
      window.removeEventListener("afterprint", after);
    };
  }, [r.repo_name]);

  const shown = useMemo(() => {
    const q = query.trim().toLowerCase();
    return r.findings.filter(
      (f) => (!only || f.severity === only) && (!q || [f.title, f.vuln_type, f.file, f.description, f.cwe].join(" ").toLowerCase().includes(q)),
    );
  }, [r.findings, only, query]);

  const toggle = (id: string) =>
    setOpen((prev) => {
      const next = new Set(prev);
      if (!next.delete(id)) next.add(id);
      return next;
    });

  const facts: [string, string][] = [
    ["Files", String(r.files_scanned)],
    ["Languages", r.languages.join(", ")],
    ...(r.framework ? [["Framework", r.framework] as [string, string]] : []),
    ["Scan time", duration(r.duration_seconds)],
  ];

  return (
    <>
      <Header name={meta?.name ?? "VibeCheck"} onHome={onHome}>
        <ShareButton id={r.scan_id} days={meta && duration(meta.retention.share_seconds)} />
        <Button onClick={onHome} className="max-sm:px-3">
          <Plus size={16} aria-hidden />
          New scan
        </Button>
      </Header>

      <main className="mx-auto grid max-w-6xl grid-cols-[minmax(0,1fr)] gap-8 px-4 py-8 sm:px-6 lg:grid-cols-[17rem_minmax(0,1fr)] lg:gap-12 lg:py-12 print:block">
        <aside className="self-start lg:sticky lg:top-28 print:mb-8">
          <Grade value={r.grade} className="size-24 text-6xl lg:size-32 lg:text-8xl" />
          <h1 className="mt-5 text-2xl leading-tight font-extrabold tracking-tight">{title}</h1>
          <p className="mt-2 leading-relaxed text-quiet">{text}</p>
          <p className="mt-4 font-mono text-[13px] break-all">{r.repo_name}</p>
          <dl className="mt-4 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 border-t border-line pt-4 text-sm">
            {facts.map(([k, v]) => (
              <div key={k} className="contents">
                <dt className="text-quiet">{k}</dt>
                <dd>{v}</dd>
              </div>
            ))}
          </dl>
          <div className="mt-5 flex flex-wrap gap-2 print:hidden">
            <Button onClick={() => window.print()}>
              <Printer size={16} aria-hidden />
              PDF
            </Button>
            <Button onClick={() => downloadText(`${reportName(r.repo_name)}.md`, toMarkdown(r))}>
              <Download size={16} aria-hidden />
              Markdown
            </Button>
          </div>
        </aside>

        <section aria-label="Findings" className="min-w-0">
          {r.warnings.length > 0 && (
            <div className="mb-6 rounded-[10px] border border-line bg-sunken p-4 text-sm sm:p-5">
              <h2 className="font-semibold">About this scan</h2>
              <ul className="mt-2 list-disc space-y-1 pl-5 text-quiet">
                {r.warnings.map((w) => (
                  <li key={w}>{w}</li>
                ))}
              </ul>
            </div>
          )}

          {r.findings.length > 0 && (
            <>
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-4" role="group" aria-label="Filter by severity">
                {SEVERITIES.map((s) => {
                  const count = r.summary[s];
                  return (
                    <button
                      key={s}
                      type="button"
                      disabled={!count}
                      aria-pressed={only === s}
                      onClick={() => setOnly(only === s ? null : s)}
                      className={`rounded-[10px] border bg-surface px-4 py-3 text-left transition enabled:hover:border-ink disabled:opacity-50 ${only === s ? "border-ink ring-1 ring-ink" : "border-line"}`}
                    >
                      <span className={`block text-3xl leading-none font-extrabold tabular-nums ${count ? SEVERITY[s].text : "text-quiet"}`}>{count}</span>
                      <span className="mt-1.5 block text-sm font-medium">{SEVERITY[s].label}</span>
                    </button>
                  );
                })}
              </div>

              <div className="mt-4 flex flex-wrap items-center gap-2 print:hidden">
                <label className="relative min-w-0 flex-1 basis-52">
                  <span className="sr-only">Search findings</span>
                  <Search size={16} aria-hidden className="absolute top-1/2 left-3 -translate-y-1/2 text-quiet" />
                  <input type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search findings" className="h-11 w-full rounded-md border border-line bg-surface pr-3 pl-9 text-base sm:h-10 sm:text-sm" />
                </label>
                {shown.length > 0 && (
                  <CopyButton variant="primary" text={() => fixPrompt(shown)}>
                    {`Copy AI prompt to fix ${shown.length === 1 ? "it" : `all ${shown.length}`}`}
                  </CopyButton>
                )}
              </div>

              <h2 className="mt-8 mb-3 font-semibold">
                {shown.length === r.findings.length ? plural(shown.length, "finding") : `${shown.length} of ${plural(r.findings.length, "finding")}`}
              </h2>
              <ul className="space-y-3">
                {shown.map((f) => (
                  <FindingCard key={f.id} finding={f} repo={r.repo_name} open={open.has(f.id)} onToggle={() => toggle(f.id)} />
                ))}
              </ul>
              {!shown.length && (
                <p className="rounded-[10px] border border-line p-8 text-center text-quiet">
                  Nothing matches.{" "}
                  <button type="button" className="font-semibold text-ink underline underline-offset-4" onClick={() => { setOnly(null); setQuery(""); }}>
                    Show all findings
                  </button>
                </p>
              )}
            </>
          )}

          {!r.findings.length && (
            <p className="rounded-[10px] border border-line p-8 leading-relaxed text-quiet">
              {r.grade ? "Nothing to fix from this scan." : "The checks that finished found nothing, but others failed. Scan again for a full answer."}
            </p>
          )}
        </section>
      </main>
    </>
  );
}
