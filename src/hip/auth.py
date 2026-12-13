from __future__ import annotations

import os
import secrets

from fastapi import Header, HTTPException, status


def api_key_required() -> bool:
    return bool(os.getenv("HIP_API_KEY"))


def verify_api_key(x_api_key: str | None = Header(default=None, alias="X-API-Key")) -> None:
    """
    If HIP_API_KEY is set, require a matching X-API-Key header.
    If unset, auth is disabled (local teaching default).
    """
    expected = os.getenv("HIP_API_KEY")
    if not expected:
        return
    if not x_api_key or not secrets.compare_digest(x_api_key, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-API-Key",
        )
