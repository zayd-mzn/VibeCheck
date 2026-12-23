import type { ScanResult } from "./types";

export interface RecentScan {
  scan_id: string;
  repo_name: string;
  grade: string | null;
  findings: number;
}

const KEY = "vibecheck_recent";
const LIMIT = 5;

export function loadRecent(): RecentScan[] {
  try {
    const value = JSON.parse(localStorage.getItem(KEY) ?? "[]");
    return Array.isArray(value) ? value : [];
  } catch {
    return [];
  }
}

function save(scans: RecentScan[]) {
  try {
    localStorage.setItem(KEY, JSON.stringify(scans.slice(0, LIMIT)));
  } catch {
    // Private browsing or full storage: recent scans are a convenience only.
  }
}

export function rememberScan({ scan_id, repo_name, grade, findings }: ScanResult) {
  save([{ scan_id, repo_name, grade, findings: findings.length }, ...loadRecent().filter((s) => s.scan_id !== scan_id)]);
}

export function forgetScan(id: string) {
  save(loadRecent().filter((s) => s.scan_id !== id));
}
