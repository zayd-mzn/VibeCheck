"""Celery worker: runs scans in the background."""
from __future__ import annotations

import os
import shutil
import tempfile
import time
from collections.abc import Callable

import structlog
from celery import Celery
from celery.exceptions import SoftTimeLimitExceeded

from app.agents.pipeline import run_pipeline
from app.core.config import settings
from app.core.errors import ScanError, ScanTimeout, public_message
from app.core.ingestion import build_manifest, clone_github, extract_zip
from app.core.languages import get_registry
from app.core.models import ScanStatus
from app.core.store import ScanStore
from app.scanners.static import run_static_analysis

log = structlog.get_logger()

celery_app = Celery("vibecheck", broker=settings.redis_url)
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    task_ignore_result=True,          # results live in ScanStore
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_soft_time_limit=settings.scan_timeout,
    task_time_limit=settings.scan_timeout + 30,
    broker_connection_retry_on_startup=True,
)


def _scan(scan_id: str, repo_name: str, first_line: str, fetch: Callable[[str], str]) -> None:
    """Fetch a project into a temporary folder, scan it, and always clean up."""
    store = ScanStore()
    started_at = time.time()

    def publish(status: ScanStatus, line: str = "", error: str | None = None) -> None:
        store.publish(scan_id, status, repo_name, line, error)

    os.makedirs(settings.temp_dir, exist_ok=True)
    work_dir = tempfile.mkdtemp(prefix="scan_", dir=settings.temp_dir)
    try:
        publish(ScanStatus.FETCHING, first_line)
        manifest = build_manifest(fetch(work_dir))
        if not manifest.files:
            labels = ", ".join(lang.label for lang in get_registry().languages.values())
            raise ScanError(f"We found no code we can read. Supported languages: {labels}.")

        publish(ScanStatus.STATIC,
                f"Scanning {len(manifest.files)} files ({', '.join(manifest.language_labels)})")
        static_findings, warnings = run_static_analysis(manifest)
        if manifest.skipped_files:
            warnings.append(f"The project has more than {settings.max_files} source files. "
                            f"We skipped {manifest.skipped_files} lower-priority ones.")

        result = run_pipeline(scan_id, manifest, static_findings, repo_name, publish,
                              warnings, started_at)
        store.save_result(result)
        publish(ScanStatus.DONE, "Report ready")
    except (Exception, ScanTimeout) as exc:
        if isinstance(exc, SoftTimeLimitExceeded):
            exc = ScanTimeout()
        log.error("scan_failed", scan_id=scan_id, error=str(exc)[:500], kind=type(exc).__name__)
        publish(ScanStatus.ERROR, error=public_message(exc))
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


@celery_app.task(name="vibecheck.scan_github")
def scan_github_task(scan_id: str, url: str, repo_name: str) -> None:
    token = ScanStore().take_token(scan_id)
    _scan(scan_id, repo_name, "Downloading from GitHub",
          lambda dest: clone_github(url, dest, token=token))


@celery_app.task(name="vibecheck.scan_zip")
def scan_zip_task(scan_id: str, zip_path: str, repo_name: str) -> None:
    try:
        _scan(scan_id, repo_name, "Unpacking your ZIP", lambda dest: extract_zip(zip_path, dest))
    finally:
        if os.path.exists(zip_path):
            os.remove(zip_path)
