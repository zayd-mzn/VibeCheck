"""
FastAPI routes — scan submission, progress polling, result retrieval, WebSocket stream.
"""
from __future__ import annotations

import os
import tempfile
import uuid
from typing import Optional

import redis as redis_lib
import structlog
from fastapi import APIRouter, File, Form, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.models import ScanProgress, ScanResult, ScanStatus
from app.worker import scan_github_task, scan_zip_task

log = structlog.get_logger()
router = APIRouter()


def _get_redis():
    return redis_lib.from_url(settings.redis_url, decode_responses=True)


# ── Submit GitHub URL scan ────────────────────────────────────────────────────

@router.post("/api/scan/github")
async def submit_github_scan(url: str = Form(...)):
    """Accept a GitHub URL and enqueue a scan."""
    url = url.strip()
    if not url:
        raise HTTPException(400, "URL is required")

    # Basic URL validation
    if "github.com" not in url.lower() and not url.startswith("http"):
        raise HTTPException(400, "Please provide a valid GitHub URL")

    scan_id = str(uuid.uuid4())
    repo_name = url.split("github.com/")[-1].split("?")[0].strip("/")

    # Store initial progress
    r = _get_redis()
    progress = ScanProgress(
        scan_id=scan_id,
        status=ScanStatus.QUEUED,
        step=0,
        log_line="Queued...",
    )
    r.set(f"vibecheck:progress:{scan_id}", progress.model_dump_json(), ex=3600)

    # Enqueue Celery task
    scan_github_task.apply_async(
        args=[scan_id, url, repo_name],
        task_id=scan_id,
    )

    log.info("github_scan_queued", scan_id=scan_id, url=url)
    return {"scan_id": scan_id, "repo_name": repo_name}


# ── Submit ZIP scan ───────────────────────────────────────────────────────────

@router.post("/api/scan/zip")
async def submit_zip_scan(file: UploadFile = File(...)):
    """Accept a ZIP upload and enqueue a scan."""
    if not file.filename or not file.filename.endswith(".zip"):
        raise HTTPException(400, "Only .zip files are accepted")

    # Check file size
    contents = await file.read()
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > settings.max_repo_size_mb:
        raise HTTPException(413, f"File too large (max {settings.max_repo_size_mb}MB)")

    # Save to temp dir
    os.makedirs(settings.temp_dir, exist_ok=True)
    scan_id = str(uuid.uuid4())
    zip_path = os.path.join(settings.temp_dir, f"{scan_id}.zip")

    with open(zip_path, "wb") as f:
        f.write(contents)

    # Store initial progress
    r = _get_redis()
    progress = ScanProgress(
        scan_id=scan_id,
        status=ScanStatus.QUEUED,
        step=0,
        log_line="Queued...",
    )
    r.set(f"vibecheck:progress:{scan_id}", progress.model_dump_json(), ex=3600)

    # Enqueue
    scan_zip_task.apply_async(
        args=[scan_id, zip_path, file.filename],
        task_id=scan_id,
    )

    log.info("zip_scan_queued", scan_id=scan_id, filename=file.filename)
    return {"scan_id": scan_id, "repo_name": file.filename.replace(".zip", "")}


# ── Poll progress ─────────────────────────────────────────────────────────────

@router.get("/api/scan/{scan_id}/progress")
async def get_progress(scan_id: str):
    """Poll the current scan progress."""
    r = _get_redis()
    raw = r.get(f"vibecheck:progress:{scan_id}")
    if not raw:
        raise HTTPException(404, "Scan not found")
    return JSONResponse(content=ScanProgress.model_validate_json(raw).model_dump())


# ── Get result ────────────────────────────────────────────────────────────────

@router.get("/api/scan/{scan_id}/result")
async def get_result(scan_id: str):
    """Retrieve the final scan result."""
    r = _get_redis()
    raw = r.get(f"vibecheck:result:{scan_id}")
    if not raw:
        # Check if scan is still running
        progress_raw = r.get(f"vibecheck:progress:{scan_id}")
        if progress_raw:
            progress = ScanProgress.model_validate_json(progress_raw)
            if progress.status != ScanStatus.DONE:
                raise HTTPException(202, "Scan still in progress")
        raise HTTPException(404, "Result not found")
    return JSONResponse(content=ScanResult.model_validate_json(raw).model_dump())


# ── WebSocket progress stream ─────────────────────────────────────────────────

@router.websocket("/ws/scan/{scan_id}")
async def websocket_progress(websocket: WebSocket, scan_id: str):
    """Stream scan progress in real-time via WebSocket."""
    await websocket.accept()

    r = _get_redis()
    pubsub = r.pubsub()
    pubsub.subscribe(f"vibecheck:stream:{scan_id}")

    try:
        # Send current state immediately
        current = r.get(f"vibecheck:progress:{scan_id}")
        if current:
            await websocket.send_text(current)

        for message in pubsub.listen():
            if message["type"] == "message":
                data = message["data"]
                await websocket.send_text(data)

                # Check if done or error
                try:
                    import json
                    parsed = json.loads(data)
                    if parsed.get("status") in ("done", "error"):
                        break
                except Exception:
                    pass

    except WebSocketDisconnect:
        pass
    finally:
        pubsub.unsubscribe()
        pubsub.close()
