import { ChevronDown } from "lucide-react";
import { useId } from "react";
import { fixPrompt, location, SEVERITY, sourceUrl } from "../lib/format";
import type { Finding } from "../lib/types";
import { CopyButton } from "./ui";

export function CodeBlock({ label, code, good = false }: { label: string; code: string; good?: boolean }) {
  return (
    <figure className={`min-w-0 overflow-hidden rounded-md ${good ? "bg-good-tint" : "bg-tint"}`}>
      <figcaption className={`px-4 pt-3 text-sm font-semibold ${good ? "text-good" : "text-critical"}`}>{label}</figcaption>
      <pre tabIndex={0} className="overflow-x-auto px-4 pt-2 pb-4 font-mono text-[13px] leading-relaxed">
        <code>{code}</code>
      </pre>
    </figure>
  );
}

interface Props {
  finding: Finding;
  repo: string;
  open: boolean;
  onToggle: () => void;
}

export function FindingCard({ finding: f, repo, open, onToggle }: Props) {
  const bodyId = useId();
  const severity = SEVERITY[f.severity];
  const url = sourceUrl(repo, f);
  const tags = [f.vuln_type, f.cwe, f.owasp && `OWASP ${f.owasp}`].filter(Boolean).join(", ");

  return (
    <li className="overflow-hidden rounded-[10px] border border-line bg-surface print:break-inside-avoid">
      <h3>
        <button
          type="button"
          onClick={onToggle}
          aria-expanded={open}
          aria-controls={bodyId}
          className="flex w-full items-start gap-4 p-4 text-left transition hover:bg-sunken sm:p-5"
        >
          <span className="min-w-0 flex-1">
            <span className={`flex items-center gap-2 text-sm font-semibold ${severity.text}`}>
              <span className={`size-2 rounded-full ${severity.bg}`} aria-hidden />
              {severity.label}
              {f.confidence !== "Confirmed" && <span className="font-normal text-quiet">{f.confidence}, not certain</span>}
            </span>
            <span className="mt-1.5 block text-base leading-snug font-semibold sm:text-lg">{f.title}</span>
            <span className="mt-1.5 block font-mono text-[13px] break-all text-quiet">{location(f)}</span>
          </span>
          <ChevronDown size={20} aria-hidden className={`mt-1 shrink-0 text-quiet transition-transform print:hidden ${open ? "rotate-180" : ""}`} />
        </button>
      </h3>

      <div id={bodyId} className={`border-t border-line p-4 sm:p-5 print:block ${open ? "" : "hidden"}`}>
        <div className="max-w-[68ch] space-y-4 leading-relaxed">
          <p>{f.description}</p>
          {f.attacker_scenario && (
            <div>
              <h4 className="font-semibold">How someone could use this</h4>
              <p className="mt-1 text-quiet">{f.attacker_scenario}</p>
            </div>
          )}
          {f.chain_components.length > 0 && (
            <div>
              <h4 className="font-semibold">Problems that combine here</h4>
              <ul className="mt-1 list-disc pl-5 text-quiet">
                {f.chain_components.map((c) => (
                  <li key={c}>{c}</li>
                ))}
              </ul>
            </div>
          )}
        </div>

        <div className="mt-5 grid gap-3 xl:grid-cols-2">
          {f.vuln_code && <CodeBlock label="Problem" code={f.vuln_code} />}
          {f.fix_code && <CodeBlock label="Fix" code={f.fix_code} good />}
        </div>

        <div className="mt-5 flex flex-wrap items-center gap-2 print:hidden">
          {f.fix_code && <CopyButton text={() => f.fix_code}>Copy fix</CopyButton>}
          <CopyButton text={() => fixPrompt([f])}>Copy prompt for your AI tool</CopyButton>
          {url && (
            <a href={url} target="_blank" rel="noreferrer" className="inline-flex min-h-11 items-center px-2 text-sm font-semibold underline underline-offset-4 hover:text-brand">
              Open on GitHub
            </a>
          )}
        </div>
        <p className="mt-4 text-sm text-quiet">{tags}</p>
      </div>
    </li>
  );
}
