"""
Celery worker — runs scans asynchronously.
"""
from __future__ import annotations

import os
import shutil
import tempfile
import time
import uuid

import redis as redis_lib
import structlog
from celery import Celery

from app.core.config import settings
from app.core.ingestion import build_manifest, clone_github, extract_zip
from app.core.models import ScanStatus, ScanProgress
from app.scanners.static import run_static_analysis
from app.agents.pipeline import run_pipeline

log = structlog.get_logger()

celery_app = Celery("vibecheck", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)


def _get_redis():
    return redis_lib.from_url(settings.redis_url, decode_responses=True)


def _publish_progress(redis_client, scan_id: str, status: ScanStatus,
                      step: int, log_line: str, error: str = None):
    progress = ScanProgress(
        scan_id=scan_id,
        status=status,
        step=step,
        log_line=log_line,
        error=error,
    )
    redis_client.set(
        f"vibecheck:progress:{scan_id}",
        progress.model_dump_json(),
        ex=3600,
    )
    redis_client.publish(f"vibecheck:stream:{scan_id}", progress.model_dump_json())


@celery_app.task(bind=True, name="vibecheck.scan_github")
def scan_github_task(self, scan_id: str, url: str, repo_name: str):
    """Clone a GitHub repo and run the full scan pipeline."""
    r = _get_redis()
    work_dir = tempfile.mkdtemp(prefix=f"vibecheck_{scan_id}_", dir=settings.temp_dir)

    try:
        os.makedirs(settings.temp_dir, exist_ok=True)

        _publish_progress(r, scan_id, ScanStatus.MAPPING, 0, "Cloning repository...")

        project_dir = clone_github(url, work_dir)

        _run_scan(scan_id, project_dir, repo_name, r)

    except Exception as exc:
        log.error("scan_github_task_error", scan_id=scan_id, error=str(exc))
        _publish_progress(r, scan_id, ScanStatus.ERROR, 0, "", error=str(exc))
        raise
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


@celery_app.task(bind=True, name="vibecheck.scan_zip")
def scan_zip_task(self, scan_id: str, zip_path: str, original_filename: str):
    """Extract a ZIP and run the full scan pipeline."""
    r = _get_redis()
    work_dir = tempfile.mkdtemp(prefix=f"vibecheck_{scan_id}_", dir=settings.temp_dir)

    try:
        os.makedirs(settings.temp_dir, exist_ok=True)

        _publish_progress(r, scan_id, ScanStatus.MAPPING, 0, "Extracting ZIP...")

        project_dir = extract_zip(zip_path, work_dir)
        repo_name = original_filename.replace(".zip", "")

        _run_scan(scan_id, project_dir, repo_name, r)

    except Exception as exc:
        log.error("scan_zip_task_error", scan_id=scan_id, error=str(exc))
        _publish_progress(r, scan_id, ScanStatus.ERROR, 0, "", error=str(exc))
        raise
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)
        # Clean up uploaded ZIP
        if os.path.exists(zip_path):
            os.remove(zip_path)


def _run_scan(scan_id: str, project_dir: str, repo_name: str, redis_client):
    """Core scan logic shared by both task types."""
    # Step 0: Build manifest
    _publish_progress(redis_client, scan_id, ScanStatus.MAPPING, 0,
                      "Discovering source files...")
    manifest = build_manifest(project_dir)

    if not manifest.files:
        raise ValueError(
            "No supported source files found. "
            "VibeCheck supports Python, JavaScript, and TypeScript."
        )

    # Step 1: Static analysis
    _publish_progress(redis_client, scan_id, ScanStatus.STATIC, 1,
                      f"Running static analysis on {len(manifest.files)} files...")
    static_findings = run_static_analysis(manifest)

    # Steps 2-4: Agent pipeline
    run_pipeline(
        scan_id=scan_id,
        manifest=manifest,
        static_findings=static_findings,
        redis_client=redis_client,
        repo_name=repo_name,
    )
