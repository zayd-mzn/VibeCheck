import { describe, expect, it } from "vitest";
import { duration, fixPrompt, reportName, sourceUrl, toMarkdown, verdict } from "./format";
import { SAMPLE } from "./sample";
import type { ScanResult } from "./types";

const result = (over: Partial<ScanResult> = {}): ScanResult => ({
  scan_id: "1", repo_name: "a/b", findings: [SAMPLE], languages: ["C"], files_scanned: 3, duration_seconds: 5,
  summary: { CRITICAL: 1, HIGH: 0, MEDIUM: 0, LOW: 0 }, framework: null, grade: "D", risk_score: 40, warnings: [],
  ...over,
});

describe("format", () => {
  it("links to GitHub only for GitHub scans", () => {
    expect(sourceUrl("a/b", { file: "src/my file.c", line: 4 })).toBe("https://github.com/a/b/blob/HEAD/src/my%20file.c#L4");
    expect(sourceUrl("upload", { file: "a.c", line: 4 })).toBeNull();
  });

  it("names exports after the repo, without its owner", () => {
    expect(reportName("we5ter/Vulnerable-Flask-App")).toBe("Vibecheck_checked_Vulnerable-Flask-App");
    expect(reportName("my app (1)")).toBe("Vibecheck_checked_my-app-1-");
  });

  it("never calls an incomplete scan clean", () => {
    const none = { CRITICAL: 0, HIGH: 0, MEDIUM: 0, LOW: 0 };
    expect(verdict(result({ grade: null, findings: [], summary: none })).title).toMatch(/incomplete/);
    expect(verdict(result({ grade: "A", findings: [], summary: none })).title).toMatch(/no problems/);
  });

  it("keeps code with backticks intact", () => {
    const f = { ...SAMPLE, fix_code: "a\n```js\nb\n```" };
    expect(fixPrompt([f])).toContain("````\na\n```js\nb\n```\n````");
  });

  it("writes markdown and durations", () => {
    expect(toMarkdown(result({ warnings: ["Partial"] }))).toContain("> Partial");
    expect(duration(3600)).toBe("1 hour");
    expect(duration(75)).toBe("1 min 15 s");
  });
});
