"""HTTP and WebSocket API: submit a scan, follow it, read and share the result."""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import uuid
import zipfile
from pathlib import Path

import redis.asyncio as aredis
import structlog
from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Request,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.errors import ScanError
from app.core.ingestion import parse_github_url
from app.core.languages import get_registry
from app.core.models import SCAN_STEPS, ScanProgress, ScanResult, ScanStatus, Severity
from app.core.store import ScanStore, progress_key, stream_channel
from app.worker import scan_github_task, scan_zip_task

log = structlog.get_logger()
router = APIRouter()

_FINISHED = {ScanStatus.DONE.value, ScanStatus.ERROR.value}
_MB = 1024 * 1024


def get_store() -> ScanStore:
    return ScanStore()


def rate_limit(request: Request, store: ScanStore = Depends(get_store)) -> None:
    if not store.allow_scan(request.client.host if request.client else "unknown"):
        raise HTTPException(429, "You've reached the hourly scan limit. Please try again later.")


@router.get("/api/meta")
def get_meta():
    """Everything the frontend needs to describe this server: nothing is duplicated there."""
    return {
        "name": settings.app_name,
        "languages": [{"id": lang.id, "label": lang.label, "extensions": lang.extensions}
                      for lang in get_registry().languages.values()],
        "steps": [{"id": status.value, "label": label} for status, label in SCAN_STEPS.items()],
        "severities": [s.value for s in Severity],
        "example_repos": [r.model_dump() for r in settings.example_repos],
        "limits": {
            "max_size_mb": settings.max_repo_size_mb,
            "max_files": settings.max_files,
            "scans_per_hour": settings.scan_rate_limit_per_hour,
        },
        "retention": {
            "result_seconds": settings.result_ttl_seconds,
            "share_seconds": settings.share_ttl_seconds,
        },
    }


@router.post("/api/scan/github", dependencies=[Depends(rate_limit)])
def submit_github_scan(
    url: str = Form(..., max_length=500),
    token: str = Form(default="", max_length=500),
    store: ScanStore = Depends(get_store),
):
    """Queue a scan of a GitHub repository. `token` is only needed for private ones."""
    try:
        owner, repo = parse_github_url(url)
    except ScanError as exc:
        raise HTTPException(400, str(exc))

    scan_id, repo_name = str(uuid.uuid4()), f"{owner}/{repo}"
    if token.strip():
        store.put_token(scan_id, token.strip())
    store.publish(scan_id, ScanStatus.QUEUED, repo_name, "Waiting for a free worker")
    scan_github_task.apply_async(args=[scan_id, f"https://github.com/{repo_name}", repo_name],
                                 task_id=scan_id)
    log.info("scan_queued", scan_id=scan_id, kind="github", private=bool(token))
    return {"scan_id": scan_id, "repo_name": repo_name}


@router.post("/api/scan/zip", dependencies=[Depends(rate_limit)])
def submit_zip_scan(file: UploadFile = File(...), store: ScanStore = Depends(get_store)):
    """Queue a scan of an uploaded ZIP."""
    name = Path(file.filename or "").name
    if not name.lower().endswith(".zip"):
        raise HTTPException(400, "Please upload a .zip file.")
    if (file.size or 0) > settings.max_repo_size_mb * _MB:
        raise HTTPException(413, f"This file is over the {settings.max_repo_size_mb} MB limit.")
    if not zipfile.is_zipfile(file.file):
        raise HTTPException(400, "This file is not a valid ZIP.")

    scan_id, repo_name = str(uuid.uuid4()), name[:-4]
    os.makedirs(settings.temp_dir, exist_ok=True)
    zip_path = os.path.join(settings.temp_dir, f"{scan_id}.zip")
    file.file.seek(0)
    with open(zip_path, "wb") as out:
        shutil.copyfileobj(file.file, out)

    store.publish(scan_id, ScanStatus.QUEUED, repo_name, "Waiting for a free worker")
    scan_zip_task.apply_async(args=[scan_id, zip_path, repo_name], task_id=scan_id)
    log.info("scan_queued", scan_id=scan_id, kind="zip")
    return {"scan_id": scan_id, "repo_name": repo_name}


@router.get("/api/scan/{scan_id}/progress", response_model=ScanProgress)
def get_progress(scan_id: uuid.UUID, store: ScanStore = Depends(get_store)):
    progress = store.progress(str(scan_id))
    if not progress:
        raise HTTPException(404, "This scan has expired or never existed.")
    return progress


@router.get("/api/scan/{scan_id}/result", response_model=ScanResult)
def get_result(scan_id: uuid.UUID, store: ScanStore = Depends(get_store)):
    if result := store.result(str(scan_id)):
        return result
    progress = store.progress(str(scan_id))
    if progress and progress.status == ScanStatus.ERROR:
        raise HTTPException(409, progress.error or "This scan failed.")
    if progress:
        return JSONResponse({"detail": "This scan is still running."}, status_code=202)
    raise HTTPException(404, "This report has expired or never existed.")


@router.post("/api/scan/{scan_id}/share")
def share_result(scan_id: uuid.UUID, store: ScanStore = Depends(get_store)):
    """Keep a report longer so its link can be shared."""
    if not store.extend(str(scan_id)):
        raise HTTPException(404, "This report has already expired.")
    return {"scan_id": str(scan_id), "expires_in": settings.share_ttl_seconds}


@router.websocket("/ws/scan/{scan_id}")
async def stream_progress(websocket: WebSocket, scan_id: uuid.UUID):
    """Push progress updates until the scan finishes."""
    await websocket.accept()
    client = aredis.from_url(settings.redis_url, decode_responses=True)
    pubsub = client.pubsub()
    try:
        # Subscribe before reading the current state, so no update falls in between
        await pubsub.subscribe(stream_channel(str(scan_id)))
        data = await client.get(progress_key(str(scan_id)))
        deadline = asyncio.get_running_loop().time() + settings.scan_timeout * 2
        while asyncio.get_running_loop().time() < deadline:
            if data:
                await websocket.send_text(data)
                if json.loads(data).get("status") in _FINISHED:
                    break
            message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
            data = message["data"] if message else None
        await websocket.close()
    except WebSocketDisconnect:
        pass
    finally:
        await pubsub.aclose()
        await client.aclose()
