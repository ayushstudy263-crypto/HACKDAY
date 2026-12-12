from __future__ import annotations
from fastapi import APIRouter
router = APIRouter()
@router.post("/query")
def query(payload: dict):
    return {"intent": "SQL_METRICS", "answer": "ok"}
