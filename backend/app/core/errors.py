"""Errors whose message is safe and useful to show to the person scanning."""
from __future__ import annotations


class ScanError(Exception):
    """A scan failed for a reason we can explain in plain English."""


class ScanTimeout(BaseException):
    """The scan ran out of time. A BaseException so per-step error handling can't swallow it."""


TIMEOUT_MESSAGE = "This scan took too long, so we stopped it. Try a smaller project."
GENERIC_MESSAGE = "Something went wrong during the scan. Please try again."


def public_message(exc: BaseException) -> str:
    """Never leak internals (paths, stack details, keys) to the browser."""
    if isinstance(exc, ScanTimeout):
        return TIMEOUT_MESSAGE
    return str(exc) if isinstance(exc, ScanError) else GENERIC_MESSAGE
