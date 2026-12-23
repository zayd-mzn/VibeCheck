import type { Finding } from "./types";

/** The example shown on the landing page. */
export const SAMPLE_REPO = "you/your-app";
export const SAMPLE: Finding = {
  id: "sample",
  severity: "CRITICAL",
  confidence: "Confirmed",
  title: "Anyone can read every customer's email",
  file: "app/routes/users.py",
  line: 47,
  description:
    "The search box puts what people type straight into a database command. Someone can type a command instead of a name, and the database will run it.",
  attacker_scenario: "",
  vuln_code: `sql = f"... WHERE name = '{query}'"\ndb.execute(sql)`,
  fix_code: `sql = "... WHERE name = ?"\ndb.execute(sql, (query,))`,
  vuln_type: "SQL Injection",
  chain_components: [],
  cwe: "CWE-89",
  owasp: "A03:2021",
};
