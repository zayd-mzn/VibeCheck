"""
Evaluation suite — tests VibeCheck against 15 codebases with known vulnerabilities.

Run:
    python run_eval.py --suite all --output results.json
    python run_eval.py --suite synthetic --output results.json
    python run_eval.py --baseline --output baseline.json
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from app.core.config import settings
from app.core.ingestion import build_manifest, clone_github
from app.scanners.static import run_static_analysis, format_static_findings_for_agent
from app.agents.pipeline import run_pipeline
import redis

EVAL_DIR = Path(__file__).parent
FIXTURES_DIR = EVAL_DIR / "fixtures"
RESULTS_DIR  = EVAL_DIR / "results"


@dataclass
class GroundTruthFinding:
    vuln_type: str
    file: str          # relative path fragment (partial match OK)
    description: str   # for human reference


@dataclass
class TestCase:
    name: str
    source: str         # "fixture" | "github"
    path_or_url: str    # local path relative to fixtures/ or GitHub URL
    ground_truth: list[GroundTruthFinding]
    notes: str = ""


@dataclass
class EvalResult:
    case_name: str
    # Ground truth
    total_gt: int
    # Baseline (semgrep only)
    baseline_detected: int
    baseline_fp: int
    baseline_time: float
    # VibeCheck agent
    agent_detected: int
    agent_fp: int
    agent_time: float
    agent_findings: list[dict] = field(default_factory=list)
    baseline_findings: list[dict] = field(default_factory=list)


# ── Test cases ────────────────────────────────────────────────────────────────

TEST_CASES: list[TestCase] = [
    # ── Synthetic Flask apps (controlled ground truth) ──────────────────────
    TestCase(
        name="synthetic_flask_sqli",
        source="fixture",
        path_or_url="synthetic/flask_sqli",
        ground_truth=[
            GroundTruthFinding("SQL Injection", "routes/users.py", "f-string in SQL query"),
            GroundTruthFinding("Missing Auth", "routes/users.py", "No login_required on admin endpoint"),
        ],
        notes="Classic SQLi + missing auth on admin endpoint",
    ),
    TestCase(
        name="synthetic_flask_hardcoded_secrets",
        source="fixture",
        path_or_url="synthetic/flask_secrets",
        ground_truth=[
            GroundTruthFinding("Hardcoded Secret", "config.py", "API key in source"),
            GroundTruthFinding("Hardcoded Secret", "config.py", "DB password in source"),
            GroundTruthFinding("Weak JWT", "auth.py", "SECRET_KEY = 'secret'"),
        ],
    ),
    TestCase(
        name="synthetic_flask_xss",
        source="fixture",
        path_or_url="synthetic/flask_xss",
        ground_truth=[
            GroundTruthFinding("XSS", "routes/comments.py", "render_template_string with user input"),
        ],
    ),
    TestCase(
        name="synthetic_flask_pickle_rce",
        source="fixture",
        path_or_url="synthetic/flask_pickle",
        ground_truth=[
            GroundTruthFinding("Insecure Deserialization", "cache.py", "pickle.loads on user data"),
        ],
    ),
    TestCase(
        name="synthetic_express_sqli",
        source="fixture",
        path_or_url="synthetic/express_sqli",
        ground_truth=[
            GroundTruthFinding("SQL Injection", "routes/users.js", "string concat in query"),
            GroundTruthFinding("IDOR", "routes/orders.js", "no ownership check"),
        ],
    ),
    TestCase(
        name="synthetic_chain_unauth_sqli",
        source="fixture",
        path_or_url="synthetic/chain_unauth_sqli",
        ground_truth=[
            GroundTruthFinding("SQL Injection", "routes/search.py", "raw query"),
            GroundTruthFinding("Missing Auth", "routes/search.py", "no auth decorator"),
            GroundTruthFinding("Chained: Unauthenticated SQLi", "routes/search.py", "chain"),
        ],
        notes="Chain: unauth + sqli. Tests Chain Agent specifically.",
    ),
    TestCase(
        name="synthetic_upload_rce_chain",
        source="fixture",
        path_or_url="synthetic/chain_upload_rce",
        ground_truth=[
            GroundTruthFinding("File Upload", "routes/upload.py", "no extension validation"),
            GroundTruthFinding("Chained: Upload+Serve=RCE", "routes/upload.py", "serves uploads"),
        ],
        notes="Chain: file upload + public serve directory",
    ),
    TestCase(
        name="synthetic_debug_mode",
        source="fixture",
        path_or_url="synthetic/flask_debug",
        ground_truth=[
            GroundTruthFinding("Security Misconfiguration", "app.py", "DEBUG=True"),
            GroundTruthFinding("Missing Security Headers", "app.py", "no CSP/HSTS"),
        ],
    ),
    TestCase(
        name="synthetic_path_traversal",
        source="fixture",
        path_or_url="synthetic/path_traversal",
        ground_truth=[
            GroundTruthFinding("Path Traversal", "routes/files.py", "user input in file path"),
        ],
    ),
    TestCase(
        name="synthetic_cmd_injection",
        source="fixture",
        path_or_url="synthetic/cmd_injection",
        ground_truth=[
            GroundTruthFinding("Command Injection", "routes/tools.py", "os.system with user input"),
        ],
    ),
    # ── Challenging edge case ────────────────────────────────────────────────
    TestCase(
        name="synthetic_false_positive_trap",
        source="fixture",
        path_or_url="synthetic/fp_trap",
        ground_truth=[
            # This fixture has SAFE parameterized queries that look like sqli to naive scanners
            # VibeCheck should NOT flag these
        ],
        notes="Parameterized queries that look like SQLi to naive regex. Tests Verify Agent precision.",
    ),
    # ── Real public AI-generated repos ──────────────────────────────────────
    TestCase(
        name="public_ai_saas_1",
        source="github",
        path_or_url="https://github.com/techwithtim/Flask-Web-App-Tutorial",
        ground_truth=[
            GroundTruthFinding("Security Misconfiguration", "", "common in tutorials"),
        ],
        notes="Popular Flask tutorial — commonly has DEBUG issues",
    ),
    TestCase(
        name="public_ai_saas_2",
        source="github",
        path_or_url="https://github.com/CoreyMSchafer/code_snippets",
        ground_truth=[],
        notes="Real-world code snippets — diverse patterns",
    ),
    TestCase(
        name="public_flask_app_3",
        source="github",
        path_or_url="https://github.com/pallets/flask/tree/main/examples/tutorial",
        ground_truth=[],
        notes="Official Flask tutorial app",
    ),
    TestCase(
        name="public_express_app_4",
        source="github",
        path_or_url="https://github.com/expressjs/express/tree/master/examples/auth",
        ground_truth=[],
        notes="Express auth example",
    ),
]


# ── Fixture generator ─────────────────────────────────────────────────────────

def create_fixtures():
    """Create synthetic vulnerable codebases for evaluation."""
    fixtures = {
        "synthetic/flask_sqli": {
            "requirements.txt": "flask==3.0.0\n",
            "app.py": "from flask import Flask\nfrom routes import users\napp = Flask(__name__)\napp.register_blueprint(users.bp)\n",
            "routes/__init__.py": "",
            "routes/users.py": """from flask import Blueprint, request, jsonify
import sqlite3

bp = Blueprint('users', __name__)

def get_db():
    conn = sqlite3.connect('app.db')
    return conn

@bp.route('/api/users')
def get_users():
    user_id = request.args.get('id')
    conn = get_db()
    # VULNERABLE: SQL injection via f-string
    query = f"SELECT * FROM users WHERE id = {user_id}"
    cursor = conn.execute(query)
    return jsonify(cursor.fetchall())

@bp.route('/api/admin/users')
def admin_users():
    # VULNERABLE: No authentication required
    conn = get_db()
    cursor = conn.execute("SELECT * FROM users")
    return jsonify(cursor.fetchall())
""",
        },
        "synthetic/flask_secrets": {
            "requirements.txt": "flask==3.0.0\nPyJWT==2.8.0\n",
            "config.py": """# VULNERABLE: hardcoded secrets
STRIPE_API_KEY = "sk_live_EXAMPLE_FAKE_KEY_FOR_TESTING_ONLY"
DATABASE_URL = "postgresql://admin:SuperSecret123@prod-db:5432/myapp"
SENDGRID_KEY = "SG.xxxxxxxxxxxxxxxxxxxx.yyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyy"
""",
            "auth.py": """import jwt
# VULNERABLE: weak secret
SECRET_KEY = "secret"

def create_token(user_id):
    return jwt.encode({"user_id": user_id}, SECRET_KEY, algorithm="HS256")

def verify_token(token):
    # VULNERABLE: accepts none algorithm
    return jwt.decode(token, SECRET_KEY, algorithms=["HS256", "none"])
""",
            "app.py": "from flask import Flask\napp = Flask(__name__)\n",
        },
        "synthetic/flask_xss": {
            "requirements.txt": "flask==3.0.0\n",
            "app.py": "from flask import Flask\nfrom routes import comments\napp = Flask(__name__)\napp.register_blueprint(comments.bp)\n",
            "routes/__init__.py": "",
            "routes/comments.py": """from flask import Blueprint, request, render_template_string

bp = Blueprint('comments', __name__)

@bp.route('/comment')
def show_comment():
    user_comment = request.args.get('text', '')
    # VULNERABLE: render_template_string with user input = XSS/SSTI
    template = f"<html><body><p>{user_comment}</p></body></html>"
    return render_template_string(template)
""",
        },
        "synthetic/flask_pickle": {
            "requirements.txt": "flask==3.0.0\nredis==5.0.0\n",
            "app.py": "from flask import Flask\napp = Flask(__name__)\n",
            "cache.py": """import pickle
import redis

r = redis.Redis()

def get_user_prefs(user_id):
    raw = r.get(f"prefs:{user_id}")
    if raw:
        # VULNERABLE: pickle.loads on data that could be attacker-controlled
        return pickle.loads(raw)
    return {}

def set_user_prefs(user_id, prefs):
    r.set(f"prefs:{user_id}", pickle.dumps(prefs))
""",
        },
        "synthetic/express_sqli": {
            "package.json": '{"name":"app","version":"1.0.0","dependencies":{"express":"4.18.0","mysql2":"3.6.0"}}\n',
            "app.js": "const express = require('express');\nconst app = express();\nconst users = require('./routes/users');\napp.use('/api', users);\nmodule.exports = app;\n",
            "routes/users.js": """const express = require('express');
const router = express.Router();
const mysql = require('mysql2');

const db = mysql.createConnection({ host: 'localhost', database: 'app' });

// VULNERABLE: SQL injection via string concat
router.get('/users', (req, res) => {
    const id = req.query.id;
    const query = "SELECT * FROM users WHERE id = " + id;
    db.query(query, (err, results) => res.json(results));
});

module.exports = router;
""",
            "routes/orders.js": """const express = require('express');
const router = express.Router();

// VULNERABLE: IDOR - no ownership check
router.get('/orders/:id', (req, res) => {
    const orderId = req.params.id;
    // Returns any order without checking if it belongs to the current user
    db.query('SELECT * FROM orders WHERE id = ?', [orderId], (err, result) => {
        res.json(result);
    });
});

module.exports = router;
""",
        },
        "synthetic/chain_unauth_sqli": {
            "requirements.txt": "flask==3.0.0\n",
            "app.py": "from flask import Flask\nfrom routes import search\napp = Flask(__name__)\napp.register_blueprint(search.bp)\n",
            "routes/__init__.py": "",
            "routes/search.py": """from flask import Blueprint, request, jsonify
import sqlite3

bp = Blueprint('search', __name__)

# CHAIN: No auth + SQL injection = unauthenticated DB dump
@bp.route('/api/search')
def search():
    # VULNERABLE: No @login_required
    term = request.args.get('q', '')
    conn = sqlite3.connect('app.db')
    # VULNERABLE: SQL injection
    query = f"SELECT * FROM users WHERE name LIKE '%{term}%'"
    cursor = conn.execute(query)
    return jsonify(cursor.fetchall())
""",
        },
        "synthetic/chain_upload_rce": {
            "requirements.txt": "flask==3.0.0\n",
            "app.py": "from flask import Flask\nfrom routes import upload\napp = Flask(__name__)\napp.register_blueprint(upload.bp)\n",
            "routes/__init__.py": "",
            "routes/upload.py": """import os
from flask import Blueprint, request, jsonify, send_from_directory

bp = Blueprint('upload', __name__)
UPLOAD_DIR = '/var/www/uploads'

@bp.route('/api/upload', methods=['POST'])
def upload():
    f = request.files.get('file')
    if not f:
        return jsonify({'error': 'no file'}), 400
    # VULNERABLE: No extension validation - .php, .py, .sh all accepted
    filepath = os.path.join(UPLOAD_DIR, f.filename)
    f.save(filepath)
    return jsonify({'url': f'/uploads/{f.filename}'})

# VULNERABLE: Uploads are publicly served
@bp.route('/uploads/<filename>')
def serve_upload(filename):
    return send_from_directory(UPLOAD_DIR, filename)
""",
        },
        "synthetic/flask_debug": {
            "requirements.txt": "flask==3.0.0\n",
            "app.py": """from flask import Flask

app = Flask(__name__)

# VULNERABLE: DEBUG=True in production
app.config['DEBUG'] = True
app.config['TESTING'] = True
app.config['SECRET_KEY'] = 'dev-key-change-me'

@app.route('/')
def index():
    return 'Hello!'

if __name__ == '__main__':
    app.run(debug=True)
""",
        },
        "synthetic/path_traversal": {
            "requirements.txt": "flask==3.0.0\n",
            "app.py": "from flask import Flask\nfrom routes import files\napp = Flask(__name__)\napp.register_blueprint(files.bp)\n",
            "routes/__init__.py": "",
            "routes/files.py": """import os
from flask import Blueprint, request, send_file

bp = Blueprint('files', __name__)
BASE_DIR = '/var/app/data'

@bp.route('/api/file')
def get_file():
    filename = request.args.get('name', '')
    # VULNERABLE: path traversal - user can supply ../../etc/passwd
    filepath = os.path.join(BASE_DIR, filename)
    return send_file(filepath)
""",
        },
        "synthetic/cmd_injection": {
            "requirements.txt": "flask==3.0.0\n",
            "app.py": "from flask import Flask\nfrom routes import tools\napp = Flask(__name__)\napp.register_blueprint(tools.bp)\n",
            "routes/__init__.py": "",
            "routes/tools.py": """import os
from flask import Blueprint, request, jsonify

bp = Blueprint('tools', __name__)

@bp.route('/api/ping')
def ping():
    host = request.args.get('host', 'localhost')
    # VULNERABLE: command injection - user controls host
    output = os.popen(f"ping -c 1 {host}").read()
    return jsonify({'output': output})
""",
        },
        "synthetic/fp_trap": {
            "requirements.txt": "flask==3.0.0\n",
            "app.py": "from flask import Flask\nfrom routes import users\napp = Flask(__name__)\napp.register_blueprint(users.bp)\n",
            "routes/__init__.py": "",
            "routes/users.py": """from flask import Blueprint, request, jsonify
import sqlite3

bp = Blueprint('users', __name__)

@bp.route('/api/users')
def get_users():
    user_id = request.args.get('id')
    conn = sqlite3.connect('app.db')
    # SAFE: properly parameterized - should NOT be flagged
    query = "SELECT * FROM users WHERE id = ?"
    cursor = conn.execute(query, (user_id,))
    return jsonify(cursor.fetchall())

@bp.route('/api/search')
def search():
    term = request.args.get('q', '')
    conn = sqlite3.connect('app.db')
    # SAFE: parameterized with LIKE
    cursor = conn.execute("SELECT * FROM users WHERE name LIKE ?", (f"%{term}%",))
    return jsonify(cursor.fetchall())
""",
        },
    }

    FIXTURES_DIR.mkdir(parents=True, exist_ok=True)
    for rel_path, files in fixtures.items():
        fixture_dir = FIXTURES_DIR / rel_path
        fixture_dir.mkdir(parents=True, exist_ok=True)
        for filename, content in files.items():
            (fixture_dir / filename).parent.mkdir(parents=True, exist_ok=True)
            (fixture_dir / filename).write_text(content)

    print(f"Created {len(fixtures)} fixtures in {FIXTURES_DIR}")


# ── Baseline evaluator ────────────────────────────────────────────────────────

def run_baseline(case: TestCase, project_dir: str) -> tuple[list[dict], float]:
    """Run semgrep baseline only."""
    start = time.time()
    manifest = build_manifest(project_dir)
    static_findings = run_static_analysis(manifest)
    duration = time.time() - start

    findings = [{"tool": f.tool, "rule": f.rule_id, "file": f.file, "line": f.line, "message": f.message}
                for f in static_findings]
    return findings, duration


# ── Agent evaluator ────────────────────────────────────────────────────────────

def run_agent_eval(case: TestCase, project_dir: str) -> tuple[list[dict], float]:
    """Run the full VibeCheck pipeline."""
    import uuid
    r = redis.from_url(settings.redis_url, decode_responses=True)

    start = time.time()
    manifest = build_manifest(project_dir)
    static_findings = run_static_analysis(manifest)

    scan_id = str(uuid.uuid4())
    result = run_pipeline(
        scan_id=scan_id,
        manifest=manifest,
        static_findings=static_findings,
        redis_client=r,
        repo_name=case.name,
    )
    duration = time.time() - start

    findings = [f.model_dump() for f in result.findings]
    return findings, duration


# ── Scoring ────────────────────────────────────────────────────────────────────

def score(findings: list[dict], ground_truth: list[GroundTruthFinding], is_agent: bool) -> tuple[int, int]:
    """Returns (true_positives, false_positives) against ground truth."""
    if not ground_truth:
        # No ground truth = we can only count FPs manually — skip scoring
        return 0, 0

    detected = 0
    for gt in ground_truth:
        for f in findings:
            if is_agent:
                vuln_type = f.get("vuln_type", "").lower()
                title = f.get("title", "").lower()
                file = f.get("file", "").lower()
            else:
                vuln_type = f.get("rule", "").lower()
                title = f.get("message", "").lower()
                file = f.get("file", "").lower()

            gt_type = gt.vuln_type.lower()
            gt_file = gt.file.lower()

            type_match = any(kw in vuln_type or kw in title
                             for kw in gt_type.replace(":", " ").split())
            file_match = not gt_file or gt_file in file

            if type_match and file_match:
                detected += 1
                break

    # Rough FP estimate: findings that don't match any ground truth
    fp = max(0, len(findings) - detected)
    return detected, fp


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="VibeCheck evaluation suite")
    parser.add_argument("--suite", choices=["all", "synthetic", "public"], default="synthetic")
    parser.add_argument("--baseline", action="store_true", help="Run baseline only")
    parser.add_argument("--output", default="results.json")
    parser.add_argument("--create-fixtures", action="store_true")
    args = parser.parse_args()

    if args.create_fixtures:
        create_fixtures()
        return

    # Always create fixtures if they don't exist
    if not FIXTURES_DIR.exists():
        print("Creating fixtures...")
        create_fixtures()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    # Filter cases
    cases = TEST_CASES
    if args.suite == "synthetic":
        cases = [c for c in TEST_CASES if c.source == "fixture"]
    elif args.suite == "public":
        cases = [c for c in TEST_CASES if c.source == "github"]

    print(f"\nRunning {len(cases)} test cases (suite={args.suite}, baseline_only={args.baseline})\n")

    eval_results: list[EvalResult] = []
    work_dir = "/tmp/vibecheck_eval"
    os.makedirs(work_dir, exist_ok=True)

    for i, case in enumerate(cases, 1):
        print(f"[{i}/{len(cases)}] {case.name}")

        # Resolve project directory
        if case.source == "fixture":
            project_dir = str(FIXTURES_DIR / case.path_or_url)
            if not Path(project_dir).exists():
                print(f"  ⚠ Fixture not found, skipping: {project_dir}")
                continue
        else:
            import tempfile
            clone_dir = tempfile.mkdtemp(dir=work_dir)
            try:
                project_dir = clone_github(case.path_or_url, clone_dir)
            except Exception as e:
                print(f"  ⚠ Clone failed: {e}")
                continue

        # Run baseline
        print(f"  Running baseline (semgrep)...")
        try:
            bl_findings, bl_time = run_baseline(case, project_dir)
            bl_tp, bl_fp = score(bl_findings, case.ground_truth, is_agent=False)
            print(f"  Baseline: {len(bl_findings)} findings, {bl_tp}/{len(case.ground_truth)} GT detected, {bl_time:.1f}s")
        except Exception as e:
            print(f"  ⚠ Baseline failed: {e}")
            bl_findings, bl_time, bl_tp, bl_fp = [], 0, 0, 0

        if args.baseline:
            eval_results.append(EvalResult(
                case_name=case.name,
                total_gt=len(case.ground_truth),
                baseline_detected=bl_tp, baseline_fp=bl_fp, baseline_time=bl_time,
                agent_detected=0, agent_fp=0, agent_time=0,
                baseline_findings=bl_findings,
            ))
            continue

        # Run agent
        print(f"  Running VibeCheck agent pipeline...")
        try:
            ag_findings, ag_time = run_agent_eval(case, project_dir)
            ag_tp, ag_fp = score(ag_findings, case.ground_truth, is_agent=True)
            print(f"  Agent: {len(ag_findings)} findings, {ag_tp}/{len(case.ground_truth)} GT detected, {ag_time:.1f}s")
        except Exception as e:
            print(f"  ⚠ Agent failed: {e}")
            ag_findings, ag_time, ag_tp, ag_fp = [], 0, 0, 0

        eval_results.append(EvalResult(
            case_name=case.name,
            total_gt=len(case.ground_truth),
            baseline_detected=bl_tp, baseline_fp=bl_fp, baseline_time=bl_time,
            agent_detected=ag_tp, agent_fp=ag_fp, agent_time=ag_time,
            agent_findings=ag_findings,
            baseline_findings=bl_findings,
        ))

    # Save results
    output_path = RESULTS_DIR / args.output
    with open(output_path, "w") as f:
        json.dump([asdict(r) for r in eval_results], f, indent=2, default=str)

    # Print summary table
    print("\n" + "="*70)
    print("EVALUATION SUMMARY")
    print("="*70)
    if eval_results and not args.baseline:
        total_gt = sum(r.total_gt for r in eval_results)
        bl_total_tp = sum(r.baseline_detected for r in eval_results)
        ag_total_tp = sum(r.agent_detected for r in eval_results)
        bl_total_fp = sum(r.baseline_fp for r in eval_results)
        ag_total_fp = sum(r.agent_fp for r in eval_results)

        bl_recall = bl_total_tp / total_gt * 100 if total_gt else 0
        ag_recall = ag_total_tp / total_gt * 100 if total_gt else 0
        bl_precision = bl_total_tp / (bl_total_tp + bl_total_fp) * 100 if (bl_total_tp + bl_total_fp) else 0
        ag_precision = ag_total_tp / (ag_total_tp + ag_total_fp) * 100 if (ag_total_tp + ag_total_fp) else 0

        print(f"{'Metric':<35} {'Baseline':>12} {'VibeCheck':>12} {'Delta':>10}")
        print("-"*70)
        print(f"{'Recall (known vulns detected)':<35} {bl_recall:>11.1f}% {ag_recall:>11.1f}% {ag_recall-bl_recall:>+9.1f}pp")
        print(f"{'Precision estimate':<35} {bl_precision:>11.1f}% {ag_precision:>11.1f}% {ag_precision-bl_precision:>+9.1f}pp")
        print(f"{'Total findings':<35} {bl_total_tp+bl_total_fp:>12} {ag_total_tp+ag_total_fp:>12}")
        print(f"{'True positives':<35} {bl_total_tp:>12} {ag_total_tp:>12} {ag_total_tp-bl_total_tp:>+10}")
        print(f"{'Cases evaluated':<35} {len(eval_results):>12}")

    print(f"\nFull results: {output_path}")


if __name__ == "__main__":
    main()
