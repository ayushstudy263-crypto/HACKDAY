from __future__ import annotations
import hashlib, json, time
from typing import Optional

def log_query(user_id: str, prompt: str, intent: str, sql: Optional[str], chunks: list, latency_ms: int, response: str) -> dict:
    return {
        "user_id": user_id,
        "prompt": prompt,
        "intent": intent,
        "sql": sql,
        "chunks": chunks,
        "latency_ms": latency_ms,
        "response_hash": hashlib.sha256(response.encode()).hexdigest(),
        "ts": time.time(),
    }
