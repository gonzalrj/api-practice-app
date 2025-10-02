import time
from fastapi import Header, HTTPException, status, Depends, Request
from .config import settings
from .db import get_session
from sqlmodel import Session


# simple API key dependency
def require_api_key(x_api_key: str = Header(...)):
    if x_api_key != settings.API_KEY:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API Key")
    return x_api_key


# header-based versioning dependency
def api_version(accept_version: str = Header("v1")):
    return accept_version


# very simple in-memory rate limiter (educational only)
RATE_STORE = {}


def rate_limiter(request: Request, x_api_key: str = Depends(require_api_key)):
    key = x_api_key
    now = int(time.time() // 60)  # minutes
    store_key = f"{key}:{now}"
    count = RATE_STORE.get(store_key, 0) + 1
    RATE_STORE[store_key] = count
    if count > settings.RATE_LIMIT_PER_MIN:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
