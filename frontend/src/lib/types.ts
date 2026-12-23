// Mirrors backend/app/core/models.py and GET /api/meta.

export type Severity = "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";
export type Confidence = "Confirmed" | "Likely" | "Possible";

export interface Finding {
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
  cwe: string | null;
  owasp: string | null;
}

export interface ScanProgress {
  scan_id: string;
  status: string;
  repo_name: string;
  log_line: string;
  error: string | null;
}

export interface ScanResult {
  scan_id: string;
  repo_name: string;
  findings: Finding[];
  summary: Record<Severity, number>;
  languages: string[];
  files_scanned: number;
  duration_seconds: number;
  framework: string | null;
  grade: string | null;
  risk_score: number;
  warnings: string[];
}

export interface Meta {
  name: string;
  languages: { id: string; label: string; extensions: string[] }[];
  steps: { id: string; label: string }[];
  severities: Severity[];
  example_repos: { label: string; url: string }[];
  limits: { max_size_mb: number; max_files: number; scans_per_hour: number };
  retention: { result_seconds: number; share_seconds: number };
}
