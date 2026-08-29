import { useState, useEffect, useRef, useCallback } from "react";
import {
  Moon, Sun, Shield, Github, Upload, Check, CheckCircle,
  ChevronDown, ChevronUp, Copy, Download, Clock, AlertTriangle,
} from "lucide-react";

// ─── API Config ───────────────────────────────────────────────────────────────
const API_BASE = (import.meta.env.VITE_API_URL as string) ?? "http://localhost:8000";
const WS_BASE  = API_BASE.replace(/^http/, "ws");

// ─── Types ────────────────────────────────────────────────────────────────────

type Screen = "landing" | "scanning" | "results";
type Tab = "github" | "zip";
type Severity = "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";
type Confidence = "Confirmed" | "Likely" | "Possible";

type Finding = {
  id: string;
  severity: Severity;
  confidence: Confidence;
  title: string;
  file: string;
  line: number;
  description: string;
  attacker_scenario: string;
  vuln_code: string;
  fix_code: string;
  vuln_type: string;
  chain_components: string[];
};

type ScanProgress = {
  scan_id: string;
  status: string;
  step: number;
  total_steps: number;
  log_line: string;
  error?: string;
};

type ScanResult = {
  scan_id: string;
  repo_name: string;
  findings: Finding[];
  summary: Record<Severity, number>;
  languages: string[];
  files_scanned: number;
  duration_seconds: number;
};

// ─── Constants ────────────────────────────────────────────────────────────────

const FONT_MONO = "'JetBrains Mono', monospace";
const FONT_SANS = "'Inter', sans-serif";

const SEV: Record<Severity, { color: string; badgeBg: string; bar: string; underline: string }> = {
  CRITICAL: { color: "#E8163A", badgeBg: "#FFF0F2", bar: "#E8163A",  underline: "#E8163A" },
  HIGH:     { color: "#D95000", badgeBg: "#FFF5F0", bar: "#D95000",  underline: "#D95000" },
  MEDIUM:   { color: "#B87800", badgeBg: "#FFFBF0", bar: "#B87800",  underline: "#B87800" },
  LOW:      { color: "#6B6B6B", badgeBg: "#F5F5F5", bar: "#6B6B6B",  underline: "#6B6B6B" },
};

const SCAN_STEPS = [
  "Mapping your codebase",
  "Running static analysis",
  "Tracing data flows",
  "Checking vulnerability chains",
  "Writing your report",
];

// ─── Sub-components ───────────────────────────────────────────────────────────

function NavLogo() {
  return (
    <div className="flex items-center gap-2">
      <div
        className="w-7 h-7 rounded-[4px] flex items-center justify-center flex-shrink-0"
        style={{ background: "#E8163A" }}
      >
        <Shield size={15} className="text-white" />
      </div>
      <span className="font-extrabold text-[17px] tracking-tight text-foreground">
        VibeCheck
      </span>
    </div>
  );
}

function DarkToggle({ dark, onToggle }: { dark: boolean; onToggle: () => void }) {
  return (
    <button
      onClick={onToggle}
      className="w-8 h-8 flex items-center justify-center rounded-[6px] text-muted-foreground hover:text-foreground hover:bg-secondary transition-colors"
      aria-label="Toggle dark mode"
    >
      {dark ? <Sun size={16} /> : <Moon size={16} />}
    </button>
  );
}

function CopyButton({ code }: { code: string }) {
  const [copied, setCopied] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const handleCopy = () => {
    navigator.clipboard.writeText(code).catch(() => {});
    setCopied(true);
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => setCopied(false), 2000);
  };

  return (
    <button
      onClick={handleCopy}
      className="flex items-center gap-1 px-2.5 py-1 text-[11px] font-medium rounded-[4px] border border-border text-muted-foreground hover:text-foreground hover:bg-secondary transition-colors"
      style={{ fontFamily: FONT_SANS }}
    >
      {copied ? <Check size={11} /> : <Copy size={11} />}
      {copied ? "Copied!" : "Copy Fix"}
    </button>
  );
}

// ─── Screen 1: Landing ────────────────────────────────────────────────────────

function LandingScreen({
  dark, onToggle, onScanGithub, onScanZip,
}: {
  dark: boolean;
  onToggle: () => void;
  onScanGithub: (url: string) => void;
  onScanZip: (file: File) => void;
}) {
  const [tab, setTab] = useState<Tab>("github");
  const [url, setUrl] = useState("");
  const [dragOver, setDragOver] = useState(false);
  const [fileName, setFileName] = useState<string | null>(null);
  const [fileObj, setFileObj] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  function handleScan() {
    setError(null);
    if (tab === "github") {
      if (!url.trim()) { setError("Please enter a GitHub URL"); return; }
      onScanGithub(url.trim());
    } else {
      if (fileObj) {
        onScanZip(fileObj);
      } else {
        setError("Please select a ZIP file");
      }
    }
  }

  function handleDrop(e: React.DragEvent) {
    e.preventDefault();
    setDragOver(false);
    const f = e.dataTransfer.files[0];
    if (f && f.name.endsWith(".zip")) { setFileName(f.name); setFileObj(f); }
    else setError("Only .zip files are accepted");
  }

  return (
    <div className="min-h-screen bg-background flex flex-col" style={{ fontFamily: FONT_SANS }}>
      <nav className="flex items-center justify-between px-6 py-4 border-b border-border/30">
        <NavLogo />
        <DarkToggle dark={dark} onToggle={onToggle} />
      </nav>

      <main className="flex-1 flex flex-col items-center justify-center px-4 py-16">
        <div className="w-full max-w-[520px] flex flex-col items-center text-center">
          <span className="text-[11px] font-semibold tracking-[0.14em] uppercase mb-5" style={{ color: "#E8163A" }}>
            Security Audit
          </span>
          <h1 className="text-[42px] sm:text-[48px] font-extrabold leading-[1.08] tracking-tight text-foreground mb-4">
            Your app is live.<br />Is it safe?
          </h1>
          <p className="text-[16px] text-muted-foreground leading-relaxed mb-10 max-w-[400px]">
            Paste your GitHub URL or drop your project ZIP. Get a plain-English security report in under 2 minutes. No login. No setup.
          </p>

          <div className="w-full bg-card rounded-[10px] border shadow-[0_2px_16px_rgba(0,0,0,0.07)] overflow-hidden" style={{ borderColor: "var(--border)" }}>
            <div className="flex border-b" style={{ borderColor: "var(--border)" }}>
              {(["github", "zip"] as Tab[]).map((t) => (
                <button key={t} onClick={() => { setTab(t); setError(null); }}
                  className="relative flex items-center gap-2 px-5 py-3.5 text-[13px] font-medium transition-colors"
                  style={{ color: tab === t ? "var(--foreground)" : "var(--muted-foreground)", fontWeight: tab === t ? 600 : 400 }}>
                  {t === "github" ? <Github size={14} /> : <Upload size={14} />}
                  {t === "github" ? "GitHub URL" : "Upload ZIP"}
                  {tab === t && <span className="absolute bottom-0 left-0 right-0 h-[2px]" style={{ background: "#E8163A" }} />}
                </button>
              ))}
            </div>

            <div className="p-5">
              {tab === "github" ? (
                <div className="flex gap-2">
                  <input type="text" value={url} onChange={(e) => setUrl(e.target.value)}
                    onKeyDown={(e) => e.key === "Enter" && handleScan()}
                    placeholder="https://github.com/you/your-app"
                    className="flex-1 h-10 px-3.5 text-[13px] rounded-[6px] border bg-input-background text-foreground placeholder:text-muted-foreground outline-none focus:ring-2 transition"
                    style={{ borderColor: "var(--border)", fontFamily: FONT_SANS }} />
                  <button onClick={handleScan}
                    className="h-10 px-5 text-[13px] font-bold text-white rounded-[6px] transition-opacity hover:opacity-90 active:opacity-80 flex-shrink-0"
                    style={{ background: "#E8163A" }}>
                    Scan Now
                  </button>
                </div>
              ) : (
                <div className="flex flex-col gap-3">
                  <button type="button" onClick={() => fileRef.current?.click()}
                    onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
                    onDragLeave={() => setDragOver(false)}
                    onDrop={handleDrop}
                    className="w-full border-2 border-dashed rounded-[10px] py-10 flex flex-col items-center gap-2 transition-colors cursor-pointer"
                    style={{ borderColor: dragOver ? "#E8163A" : "var(--border)", background: dragOver ? "var(--accent)" : "var(--muted)" }}>
                    <Upload size={22} className="text-muted-foreground" />
                    <span className="text-[13px] text-muted-foreground">
                      {fileName ? <span className="font-medium text-foreground">{fileName}</span> : "Drop your ZIP here or click to browse"}
                    </span>
                  </button>
                  <input ref={fileRef} type="file" accept=".zip" className="hidden"
                    onChange={(e) => { const f = e.target.files?.[0]; if (f) { setFileName(f.name); setFileObj(f); } }} />
                  <button onClick={handleScan}
                    className="w-full h-10 text-[13px] font-bold text-white rounded-[6px] transition-opacity hover:opacity-90 active:opacity-80"
                    style={{ background: "#E8163A" }}>
                    Scan Now
                  </button>
                </div>
              )}

              {error && (
                <div className="mt-3 flex items-center gap-2 text-[12px]" style={{ color: "#E8163A" }}>
                  <AlertTriangle size={12} /> {error}
                </div>
              )}
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-center gap-x-6 gap-y-2 mt-6">
            {["No login required", "Files deleted after scan", "Static analysis only"].map((label) => (
              <div key={label} className="flex items-center gap-1.5">
                <CheckCircle size={13} style={{ color: "#6b6b6b" }} />
                <span className="text-[12px] text-muted-foreground">{label}</span>
              </div>
            ))}
          </div>
        </div>
      </main>

      <footer className="px-6 py-4 border-t border-border/30 flex items-center justify-center">
        <span className="text-[12px] text-muted-foreground">© 2026 VibeCheck — Static analysis, no code is stored</span>
      </footer>
    </div>
  );
}

// ─── Screen 2: Scanning ───────────────────────────────────────────────────────

function ScanningScreen({
  scanId, repoName, onComplete, onError,
}: {
  scanId: string;
  repoName: string;
  onComplete: (result: ScanResult) => void;
  onError: (msg: string) => void;
}) {
  const [step, setStep] = useState(0);
  const [logLine, setLogLine] = useState("Starting scan...");

  useEffect(() => {
    let ws: WebSocket | null = null;
    let pollInterval: ReturnType<typeof setInterval> | null = null;
    let done = false;

    const fetchResult = async () => {
      try {
        const res = await fetch(`${API_BASE}/api/scan/${scanId}/result`);
        if (res.ok) {
          const data: ScanResult = await res.json();
          done = true;
          onComplete(data);
        }
      } catch {}
    };

    // Try WebSocket first
    try {
      ws = new WebSocket(`${WS_BASE}/ws/scan/${scanId}`);

      ws.onmessage = (e) => {
        try {
          const progress: ScanProgress = JSON.parse(e.data);
          setStep(Math.min(progress.step ?? 0, SCAN_STEPS.length - 1));
          if (progress.log_line) setLogLine(progress.log_line);

          if (progress.status === "done") {
            fetchResult();
          } else if (progress.status === "error") {
            done = true;
            onError(progress.error ?? "Scan failed");
          }
        } catch {}
      };

      ws.onerror = () => {
        ws = null;
        startPolling();
      };
    } catch {
      startPolling();
    }

    function startPolling() {
      pollInterval = setInterval(async () => {
        if (done) { clearInterval(pollInterval!); return; }
        try {
          const res = await fetch(`${API_BASE}/api/scan/${scanId}/progress`);
          if (!res.ok) return;
          const progress: ScanProgress = await res.json();
          setStep(Math.min(progress.step ?? 0, SCAN_STEPS.length - 1));
          if (progress.log_line) setLogLine(progress.log_line);

          if (progress.status === "done") {
            clearInterval(pollInterval!);
            fetchResult();
          } else if (progress.status === "error") {
            clearInterval(pollInterval!);
            done = true;
            onError(progress.error ?? "Scan failed");
          }
        } catch {}
      }, 1500);
    }

    return () => {
      ws?.close();
      if (pollInterval) clearInterval(pollInterval);
    };
  }, [scanId, onComplete, onError]);

  return (
    <div className="min-h-screen bg-background flex flex-col items-center justify-center px-4" style={{ fontFamily: FONT_SANS }}>
      <div className="w-full max-w-[440px] bg-card border rounded-[10px] shadow-[0_2px_24px_rgba(0,0,0,0.08)] px-8 py-10" style={{ borderColor: "var(--border)" }}>
        <p className="text-[12px] text-muted-foreground mb-8 truncate" style={{ fontFamily: FONT_MONO }}>
          {repoName}
        </p>

        <div className="flex flex-col gap-5 mb-8">
          {SCAN_STEPS.map((label, i) => {
            const done   = i < step;
            const active = i === step;
            const pending = i > step;
            return (
              <div key={i} className="flex items-center gap-3">
                <div className="w-5 h-5 flex-shrink-0 flex items-center justify-center">
                  {done && <Check size={14} style={{ color: "#E8163A" }} strokeWidth={2.5} />}
                  {active && <span className="w-2.5 h-2.5 rounded-full animate-pulse block" style={{ background: "#E8163A" }} />}
                  {pending && <span className="w-2 h-2 rounded-full block" style={{ background: "var(--muted-foreground)", opacity: 0.3 }} />}
                </div>
                <span className="text-[14px]" style={{
                  color: done ? "var(--foreground)" : active ? "#E8163A" : "var(--muted-foreground)",
                  fontWeight: done || active ? 500 : 400,
                  opacity: pending ? 0.45 : 1,
                }}>
                  {label}
                </span>
              </div>
            );
          })}
        </div>

        <p className="text-[12px] text-muted-foreground mb-6 h-4 truncate" style={{ fontFamily: FONT_MONO }}>
          &gt; {logLine}
        </p>

        <div className="flex items-center gap-1.5 text-muted-foreground">
          <Clock size={12} />
          <span className="text-[12px]">Usually under 90 seconds</span>
        </div>
      </div>
    </div>
  );
}

// ─── Screen 3: Results ────────────────────────────────────────────────────────

function ResultsScreen({
  dark, onToggle, result,
}: {
  dark: boolean;
  onToggle: () => void;
  result: ScanResult;
}) {
  const [expanded, setExpanded] = useState<Set<string>>(new Set(result.findings[0] ? [result.findings[0].id] : []));

  function toggle(id: string) {
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id); else next.add(id);
      return next;
    });
  }

  const counts = result.summary ?? { CRITICAL: 0, HIGH: 0, MEDIUM: 0, LOW: 0 };

  return (
    <div className="min-h-screen bg-background pb-20 sm:pb-0" style={{ fontFamily: FONT_SANS }}>
      <nav className="sticky top-0 z-30 bg-background/95 backdrop-blur-sm border-b" style={{ borderColor: "var(--border)" }}>
        <div className="max-w-4xl mx-auto px-4 sm:px-6 h-14 flex items-center justify-between gap-4">
          <NavLogo />
          <span className="text-[12px] text-muted-foreground truncate flex-1 text-center hidden sm:block" style={{ fontFamily: FONT_MONO }}>
            {result.repo_name}
          </span>
          <div className="flex items-center gap-2 flex-shrink-0">
            <button onClick={() => window.print()}
              className="hidden sm:flex items-center gap-1.5 h-8 px-3.5 text-[12px] font-semibold rounded-[6px] border transition-colors hover:bg-accent"
              style={{ borderColor: "#E8163A", color: "#E8163A" }}>
              <Download size={13} /> Download PDF
            </button>
            <DarkToggle dark={dark} onToggle={onToggle} />
          </div>
        </div>
      </nav>

      <div className="max-w-4xl mx-auto px-4 sm:px-6 py-6">
        {/* Summary bar */}
        <div className="bg-card border rounded-[10px] px-6 py-5 mb-6 grid grid-cols-2 sm:grid-cols-4 gap-4" style={{ borderColor: "var(--border)" }}>
          {(["CRITICAL", "HIGH", "MEDIUM", "LOW"] as Severity[]).map((sev) => (
            <div key={sev} className="flex flex-col gap-1">
              <span className="text-[28px] font-extrabold leading-none" style={{ color: SEV[sev].color }}>
                {counts[sev] ?? 0}
              </span>
              <span className="text-[12px] font-medium pb-1 border-b-2" style={{ color: SEV[sev].color, borderColor: SEV[sev].underline }}>
                {sev.charAt(0) + sev.slice(1).toLowerCase()}
              </span>
            </div>
          ))}
        </div>

        {/* Meta line */}
        {result.files_scanned > 0 && (
          <p className="text-[12px] text-muted-foreground mb-4" style={{ fontFamily: FONT_MONO }}>
            Scanned {result.files_scanned} files · {result.languages.join(", ")} · {result.duration_seconds.toFixed(1)}s
          </p>
        )}

        {/* Empty state */}
        {result.findings.length === 0 && (
          <div className="bg-card border rounded-[10px] px-6 py-12 flex flex-col items-center gap-3 text-center" style={{ borderColor: "var(--border)" }}>
            <CheckCircle size={32} style={{ color: "#15803d" }} />
            <h3 className="text-[16px] font-semibold text-foreground">No issues found</h3>
            <p className="text-[13px] text-muted-foreground max-w-[320px]">
              VibeCheck didn't detect any vulnerabilities in this codebase. That's great — but remember, no tool catches everything.
            </p>
          </div>
        )}

        {/* Finding cards */}
        <div className="flex flex-col gap-3">
          {result.findings.map((finding) => {
            const sev = SEV[finding.severity];
            const isOpen = expanded.has(finding.id);

            return (
              <div key={finding.id} className="bg-card border rounded-[10px] overflow-hidden transition-shadow hover:shadow-sm" style={{ borderColor: "var(--border)" }}>
                <div className="flex">
                  <div className="w-1 flex-shrink-0" style={{ background: sev.bar }} />
                  <div className="flex-1 min-w-0 p-5">
                    <div className="flex items-start justify-between gap-3 mb-2">
                      <div className="flex-1 min-w-0">
                        <h3 className="text-[14px] font-semibold text-foreground leading-snug mb-1">{finding.title}</h3>
                        <span className="text-[11px] text-muted-foreground" style={{ fontFamily: FONT_MONO }}>
                          {finding.file}:{finding.line}
                        </span>
                      </div>
                      <div className="flex flex-col items-end gap-1 flex-shrink-0">
                        <span className="text-[10px] font-bold px-2 py-0.5 rounded-[4px] tracking-wide uppercase" style={{ color: sev.color, background: sev.badgeBg }}>
                          {finding.severity}
                        </span>
                        {finding.confidence !== "Confirmed" && (
                          <span className="text-[9px] px-1.5 py-0.5 rounded-[3px] border" style={{ color: "var(--muted-foreground)", borderColor: "var(--border)" }}>
                            {finding.confidence}
                          </span>
                        )}
                      </div>
                    </div>

                    <p className="text-[13px] text-muted-foreground leading-relaxed mb-3 line-clamp-2">
                      {finding.description}
                    </p>

                    {finding.chain_components.length > 0 && (
                      <div className="flex flex-wrap gap-1 mb-3">
                        {finding.chain_components.map((c, i) => (
                          <span key={i} className="text-[10px] px-2 py-0.5 rounded-full border" style={{ color: sev.color, borderColor: sev.color + "40", background: sev.badgeBg }}>
                            {c}
                          </span>
                        ))}
                      </div>
                    )}

                    <button onClick={() => toggle(finding.id)}
                      className="flex items-center gap-1.5 text-[12px] font-medium text-muted-foreground hover:text-foreground transition-colors">
                      {isOpen ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
                      {isOpen ? "Hide code" : "Show vulnerable code + fix"}
                    </button>

                    {isOpen && (
                      <div className="mt-4">
                        {finding.attacker_scenario && (
                          <div className="mb-3 p-3 rounded-[6px] text-[12px] leading-relaxed" style={{ background: dark ? "rgba(232,22,58,0.05)" : "#FFF8F9", border: "1px solid", borderColor: dark ? "rgba(232,22,58,0.2)" : "#FECDD3" }}>
                            <span className="font-semibold" style={{ color: "#E8163A" }}>How an attacker would use this: </span>
                            <span className="text-muted-foreground">{finding.attacker_scenario}</span>
                          </div>
                        )}
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                          <div className="rounded-[6px] overflow-hidden border-t-2" style={{ borderColor: "#E8163A", background: dark ? "rgba(232,22,58,0.07)" : "#FFF0F2" }}>
                            <div className="px-3 py-1.5 text-[11px] font-semibold" style={{ color: "#E8163A" }}>Vulnerable</div>
                            <pre className="px-3 pb-3 text-[11.5px] leading-[1.65] overflow-x-auto text-foreground" style={{ fontFamily: FONT_MONO }}>
                              <code>{finding.vuln_code}</code>
                            </pre>
                          </div>
                          <div className="rounded-[6px] overflow-hidden border-t-2" style={{ borderColor: "#15803d", background: dark ? "rgba(21,128,61,0.07)" : "#F0FFF4" }}>
                            <div className="px-3 py-1.5 flex items-center justify-between">
                              <span className="text-[11px] font-semibold" style={{ color: "#15803d" }}>Fixed</span>
                              <CopyButton code={finding.fix_code} />
                            </div>
                            <pre className="px-3 pb-3 text-[11.5px] leading-[1.65] overflow-x-auto text-foreground" style={{ fontFamily: FONT_MONO }}>
                              <code>{finding.fix_code}</code>
                            </pre>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      <div className="fixed bottom-0 left-0 right-0 sm:hidden bg-background border-t px-4 py-3" style={{ borderColor: "var(--border)" }}>
        <button onClick={() => window.print()}
          className="w-full h-11 flex items-center justify-center gap-2 text-[14px] font-bold text-white rounded-[6px] transition-opacity hover:opacity-90"
          style={{ background: "#E8163A" }}>
          <Download size={16} /> Download PDF
        </button>
      </div>
    </div>
  );
}

// ─── Root App ─────────────────────────────────────────────────────────────────

export default function App() {
  const [dark, setDark] = useState(false);
  const [screen, setScreen] = useState<Screen>("landing");
  const [scanId, setScanId] = useState<string | null>(null);
  const [repoName, setRepoName] = useState("github.com/acme/web-app");
  const [result, setResult] = useState<ScanResult | null>(null);
  const [scanError, setScanError] = useState<string | null>(null);

  const handleScanGithub = useCallback(async (url: string) => {
    setScanError(null);
    const match = url.match(/github\.com\/([^/]+\/[^/?#]+)/);
    const name = match ? match[1] : url;
    setRepoName(name);
    setScreen("scanning");

    try {
      const form = new FormData();
      form.append("url", url);
      const res = await fetch(`${API_BASE}/api/scan/github`, { method: "POST", body: form });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail ?? "Failed to start scan");
      }
      const data = await res.json();
      setScanId(data.scan_id);
      setRepoName(data.repo_name ?? name);
    } catch (e: any) {
      setScanError(e.message);
      setScreen("landing");
    }
  }, []);

  const handleScanZip = useCallback(async (file: File) => {
    setScanError(null);
    setRepoName(file.name.replace(".zip", ""));
    setScreen("scanning");

    try {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch(`${API_BASE}/api/scan/zip`, { method: "POST", body: form });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail ?? "Failed to start scan");
      }
      const data = await res.json();
      setScanId(data.scan_id);
      setRepoName(data.repo_name ?? file.name);
    } catch (e: any) {
      setScanError(e.message);
      setScreen("landing");
    }
  }, []);

  const handleComplete = useCallback((scanResult: ScanResult) => {
    setResult(scanResult);
    setScreen("results");
  }, []);

  const handleScanError = useCallback((msg: string) => {
    setScanError(msg);
    setScreen("landing");
  }, []);

  return (
    <div className={dark ? "dark" : ""}>
      <div className="min-h-screen bg-background text-foreground transition-colors duration-200" style={{ fontFamily: FONT_SANS }}>
        {scanError && screen === "landing" && (
          <div className="fixed top-4 left-1/2 -translate-x-1/2 z-50 flex items-center gap-2 px-4 py-2.5 rounded-[8px] text-[13px] font-medium text-white shadow-lg" style={{ background: "#E8163A" }}>
            <AlertTriangle size={14} />
            {scanError}
            <button onClick={() => setScanError(null)} className="ml-2 opacity-70 hover:opacity-100">✕</button>
          </div>
        )}

        {screen === "landing" && (
          <LandingScreen
            dark={dark}
            onToggle={() => setDark(!dark)}
            onScanGithub={handleScanGithub}
            onScanZip={handleScanZip}
          />
        )}
        {screen === "scanning" && scanId && (
          <ScanningScreen
            scanId={scanId}
            repoName={repoName}
            onComplete={handleComplete}
            onError={handleScanError}
          />
        )}
        {screen === "results" && result && (
          <ResultsScreen
            dark={dark}
            onToggle={() => setDark(!dark)}
            result={result}
          />
        )}
      </div>
    </div>
  );
}
