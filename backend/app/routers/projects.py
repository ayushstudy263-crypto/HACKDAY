from __future__ import annotations
from fastapi import APIRouter, Depends
from app.auth import get_user_context
from app.rbac import authorized_project_ids

router = APIRouter()

@router.get("/")
def list_projects(user=Depends(get_user_context)):
    # Demo: return authorized ids only
    return {"user": user["id"], "role": user["role"]}
