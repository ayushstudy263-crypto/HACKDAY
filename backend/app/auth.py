from __future__ import annotations
import os, jwt
from fastapi import HTTPException, Header

def get_user_context(authorization: str = Header(None)) -> dict:
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing authorization")
    token = authorization.replace("Bearer ", "")
    secret = os.getenv("SUPABASE_JWT_SECRET", "dev-secret")
    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"], options={"verify_aud": False})
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")
    meta = payload.get("app_metadata", {})
    return {"id": payload.get("sub"), "role": meta.get("role", "SITE_ENGINEER"), "scope": meta.get("scope", {})}
