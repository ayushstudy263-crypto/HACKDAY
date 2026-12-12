from __future__ import annotations
from fastapi import APIRouter
router = APIRouter()
@router.get("/")
def reports():
    return {"reports": []}
