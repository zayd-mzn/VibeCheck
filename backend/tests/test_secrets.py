import pytest

from app.core.ingestion import build_manifest
from app.scanners.secrets import redact, scan_secrets

# Assembled at runtime so secret scanners don't flag this file
AWS = "AKIA" + "Z7Q2M4N8P1R5T3V6"


@pytest.mark.parametrize("code,secret", [
    (f'key = "{AWS}"', AWS),
    ('SECRET_KEY = "hunter2hunter2"', "hunter2hunter2"),
    ('const jwtSecret = "s3cr3t-value";', "s3cr3t-value"),
    ('#define DB_PASSWORD "p4ssw0rd!"', "p4ssw0rd!"),
    ('{"api_key": "abcdef123456"}', "abcdef123456"),
    ('static const std::string apiKey = "zz9PluralZ";', "zz9PluralZ"),
    ('let token: String = "tok_998877";', "tok_998877"),
    ('url = "postgres://admin:sup3rpw@db.host/x"', "sup3rpw"),
])
def test_redacts(code, secret):
    assert secret not in redact(code)


@pytest.mark.parametrize("code", [
    'password = os.environ["DB_PASSWORD"]',
    'api_key = "your_api_key_here"',
    'token = "${GITHUB_TOKEN}"',
    'password = "password"',
    'x = compute_token(a, b)',
])
def test_leaves_harmless_code_alone(code):
    assert redact(code) == code


def test_redact_keeps_line_count():
    pem = "-----BEGIN RSA PRIVATE KEY-----\n" + "QUJD\n" * 20 + "-----END RSA PRIVATE KEY-----\nx = 1"
    out = redact(pem)
    assert "QUJDQ" not in out and out.count("\n") == pem.count("\n")


def test_scan_reports_masked_location(project):
    root = project({
        "app.py": 'import os\nSECRET_KEY = "hunter2hunter2"\n',
        ".env": "STRIPE_SECRET=abc123def456\n",
        ".env.example": "STRIPE_SECRET=abc123def456\n",
    })
    found = scan_secrets(build_manifest(root))
    assert {(f.file, f.line) for f in found} == {("app.py", 2), (".env", 1)}
    assert not any("hunter2hunter2" in f.code_snippet for f in found)
