import type { Finding, ScanResult, Severity } from "./types";

export const SEVERITY: Record<Severity, { label: string; text: string; bg: string }> = {
  CRITICAL: { label: "Critical", text: "text-critical", bg: "bg-critical" },
  HIGH: { label: "High", text: "text-high", bg: "bg-high" },
  MEDIUM: { label: "Medium", text: "text-medium", bg: "bg-medium" },
  LOW: { label: "Low", text: "text-low", bg: "bg-low" },
};

export const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

export function duration(seconds: number): string {
  if (seconds >= 86400) return plural(Math.round(seconds / 86400), "day");
  if (seconds >= 3600) return plural(Math.round(seconds / 3600), "hour");
  if (seconds >= 60) return `${Math.floor(seconds / 60)} min ${Math.round(seconds % 60)} s`;
  return `${Math.round(seconds)} s`;
}

/** File name for an exported report, without its extension. */
export function reportName(repo: string): string {
  const name = repo.split("/").pop() ?? repo;
  return `Vibecheck_checked_${name.replace(/[^\p{L}\p{N}_.-]+/gu, "-")}`;
}

/** Only GitHub scans have an owner/repo name; ZIP names never contain a slash. */
export function sourceUrl(repo: string, f: Pick<Finding, "file" | "line">): string | null {
  if (!repo.includes("/")) return null;
  const path = f.file.split("/").map(encodeURIComponent).join("/");
  return `https://github.com/${repo}/blob/HEAD/${path}${f.line > 0 ? `#L${f.line}` : ""}`;
}

export const location = (f: Pick<Finding, "file" | "line">) => (f.line > 0 ? `${f.file}:${f.line}` : f.file);

export function verdict(r: ScanResult): { title: string; text: string } {
  const urgent = r.summary.CRITICAL + r.summary.HIGH;
  if (r.grade === null)
    return {
      title: "This scan is incomplete",
      text: "Some checks failed, so we can't give a fair grade. Treat this as a partial list and scan again.",
    };
  if (!r.findings.length)
    return { title: "We found no problems", text: "Good sign. No scanner catches everything, so scan again after big changes." };
  if (urgent)
    return {
      title: `Fix ${urgent === 1 ? "one problem" : `${urgent} problems`} first`,
      text: "The critical and high findings can do real damage. Start at the top of the list.",
    };
  return { title: "Nothing urgent", text: "There are smaller problems worth fixing when you have time." };
}

/** Longest run of backticks decides the fence, so code containing fences stays intact. */
function fence(code: string): string {
  const longest = Math.max(2, ...(code.match(/`+/g) ?? []).map((m) => m.length));
  const ticks = "`".repeat(longest + 1);
  return `${ticks}\n${code}\n${ticks}`;
}

/** Instructions someone can paste into Cursor, Claude Code, Copilot and similar tools. */
export function fixPrompt(findings: Finding[]): string {
  const items = findings.map((f, i) =>
    [
      `${i + 1}. ${f.title} (${f.vuln_type}${f.cwe ? `, ${f.cwe}` : ""})`,
      `File: ${location(f)}`,
      `Problem: ${f.description}`,
      f.vuln_code && `Current code:\n${fence(f.vuln_code)}`,
      f.fix_code && `Suggested fix:\n${fence(f.fix_code)}`,
    ]
      .filter(Boolean)
      .join("\n"),
  );
  return [
    `Fix ${findings.length === 1 ? "this security problem" : "these security problems"} in my project.`,
    "Check each one against the current code first. Keep existing behaviour, change as little as possible, and look for the same mistake in other places. Tell me if a secret must be replaced.",
    ...items,
  ].join("\n\n");
}

export function toMarkdown(r: ScanResult): string {
  const facts = [
    `Grade: ${r.grade ?? "not given (incomplete scan)"}`,
    `Files scanned: ${r.files_scanned}`,
    `Languages: ${r.languages.join(", ")}`,
    r.framework && `Framework: ${r.framework}`,
  ].filter(Boolean);
  const findings = r.findings.map((f) =>
    [
      `## ${SEVERITY[f.severity].label}: ${f.title}`,
      `\`${location(f)}\` · ${[f.vuln_type, f.cwe, f.owasp && `OWASP ${f.owasp}`, f.confidence].filter(Boolean).join(" · ")}`,
      f.description,
      f.attacker_scenario && `**How it could be used against you:** ${f.attacker_scenario}`,
      f.vuln_code && `**Problem code**\n\n${fence(f.vuln_code)}`,
      f.fix_code && `**Suggested fix**\n\n${fence(f.fix_code)}`,
    ]
      .filter(Boolean)
      .join("\n\n"),
  );
  return [
    `# Security report: ${r.repo_name}`,
    facts.map((f) => `- ${f}`).join("\n"),
    ...r.warnings.map((w) => `> ${w}`),
    ...(findings.length ? findings : ["No problems found."]),
  ].join("\n\n") + "\n";
}
