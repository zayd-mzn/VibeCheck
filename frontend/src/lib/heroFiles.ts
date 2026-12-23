import type { Severity } from "./types";

/** Files that travel through the scanner on the landing page. */
export interface HeroFile {
  name: string;
  grade: string;
  code: string[];
  /** Index in `code` of the unsafe line. The line after it is blank and receives the fix. */
  bad?: number;
  fix?: string;
  severity?: Severity;
  verdict: string;
}

export const HERO_FILES: HeroFile[] = [
  {
    name: "routes/users.py",
    grade: "F",
    code: ['@app.get("/search")', "def search():", '  q = request.args["q"]', "  return db.execute(", "    f\"... WHERE name='{q}'\"", "", "  ).fetchall()"],
    bad: 4,
    fix: '    "... WHERE name=?", (q,)',
    severity: "CRITICAL",
    verdict: "Anyone can read your database",
  },
  {
    name: "src/server.cpp",
    grade: "D",
    code: ["void greet(int client) {", "  char name[32];", "  char* in = receive(client);", "  strcpy(name, in);", "", "  reply(client, name);", "}"],
    bad: 3,
    fix: '  snprintf(name, 32, "%s", in);',
    severity: "CRITICAL",
    verdict: "A long name can crash the server",
  },
  {
    name: "lib/session.ts",
    grade: "A",
    code: ["export function session(id) {", "  return cookies.set(", '    "sid", sign(id), {', "      httpOnly: true,", "      secure: true,", "    });", "}"],
    verdict: "Nothing to fix here",
  },
  {
    name: "api/orders.js",
    grade: "D",
    code: ['app.get("/orders/:id",', "  async (req, res) => {", "    const id = req.params.id;", "    const o = await find({ id });", "", "    res.json(o);", "});"],
    bad: 3,
    fix: "    // + owner: req.user.id",
    severity: "HIGH",
    verdict: "Customers can open others' orders",
  },
  {
    name: "config/payments.go",
    grade: "D",
    code: ["package config", "", "func Stripe() *Client {", '  key := "sk_live_9f2c…"', "", "  return stripe.New(key)", "}"],
    bad: 3,
    fix: '  key := os.Getenv("STRIPE_KEY")',
    severity: "HIGH",
    verdict: "Your payment key is in the code",
  },
  {
    name: "upload.php",
    grade: "F",
    code: ["<?php", "$f = $_FILES['photo'];", "$to = 'public/' . $f['name'];", "", "move_uploaded_file(", "  $f['tmp_name'], $to);", "echo 'Saved';"],
    bad: 2,
    fix: "$to = 'private/' . uniqid();",
    severity: "CRITICAL",
    verdict: "Strangers can run code on your server",
  },
];
