"""Everything VibeCheck keeps in Redis: progress, results, one-time tokens, rate limits."""
from __future__ import annotations

from functools import lru_cache

import redis

from app.core.config import settings
from app.core.models import ScanProgress, ScanResult, ScanStatus

_PREFIX = "vibecheck"


@lru_cache(maxsize=1)
def get_redis() -> redis.Redis:
    return redis.from_url(settings.redis_url, decode_responses=True)


def stream_channel(scan_id: str) -> str:
    return f"{_PREFIX}:stream:{scan_id}"


def progress_key(scan_id: str) -> str:
    return f"{_PREFIX}:progress:{scan_id}"


def _result_key(scan_id: str) -> str:
    return f"{_PREFIX}:result:{scan_id}"


def _token_key(scan_id: str) -> str:
    return f"{_PREFIX}:token:{scan_id}"


class ScanStore:
    def __init__(self, client: redis.Redis | None = None):
        self.redis = client or get_redis()

    # Progress
    def publish(self, scan_id: str, status: ScanStatus, repo_name: str = "",
                log_line: str = "", error: str | None = None) -> None:
        payload = ScanProgress(
            scan_id=scan_id, status=status, repo_name=repo_name, log_line=log_line, error=error,
        ).model_dump_json()
        self.redis.set(progress_key(scan_id), payload, ex=settings.result_ttl_seconds)
        self.redis.publish(stream_channel(scan_id), payload)

    def progress(self, scan_id: str) -> ScanProgress | None:
        raw = self.redis.get(progress_key(scan_id))
        return ScanProgress.model_validate_json(raw) if raw else None

    # Results
    def save_result(self, result: ScanResult) -> None:
        self.redis.set(_result_key(result.scan_id), result.model_dump_json(),
                       ex=settings.result_ttl_seconds)

    def result(self, scan_id: str) -> ScanResult | None:
        raw = self.redis.get(_result_key(scan_id))
        return ScanResult.model_validate_json(raw) if raw else None

    def extend(self, scan_id: str) -> bool:
        """Keep a result long enough to share. False when it is already gone."""
        if not self.redis.expire(_result_key(scan_id), settings.share_ttl_seconds):
            return False
        self.redis.expire(progress_key(scan_id), settings.share_ttl_seconds)
        return True

    # Private-repo tokens: kept out of the job queue and readable exactly once
    def put_token(self, scan_id: str, token: str) -> None:
        self.redis.set(_token_key(scan_id), token, ex=settings.result_ttl_seconds)

    def take_token(self, scan_id: str) -> str:
        return self.redis.getdel(_token_key(scan_id)) or ""

    # Rate limiting
    def allow_scan(self, client_ip: str) -> bool:
        limit = settings.scan_rate_limit_per_hour
        if limit <= 0:
            return True
        key = f"{_PREFIX}:rate:{client_ip}"
        with self.redis.pipeline() as pipe:
            pipe.set(key, 0, ex=3600, nx=True)
            pipe.incr(key)
            count = pipe.execute()[1]
        return count <= limit
