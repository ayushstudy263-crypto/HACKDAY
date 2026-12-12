from __future__ import annotations

ALLOWED_TABLES = {"vw_portal_projects", "project_document_chunks", "playbook_chunks", "projects", "milestones", "financials", "clearances"}

class SQLValidationError(Exception):
    pass

FORBIDDEN = ["insert", "update", "delete", "drop", "alter", "create", "truncate", "grant", "revoke", "--", "/*", "*/"]

def validate_sql(sql: str) -> str:
    s = sql.strip()
    if ";" in s.rstrip(";"):
        raise SQLValidationError("Multiple statements are not allowed")
    s = s.rstrip(";").strip()
    low = s.lower()
    if not low.startswith("select"):
        raise SQLValidationError("Only SELECT statements are allowed")
    for kw in FORBIDDEN:
        if kw in low:
            raise SQLValidationError(f"Forbidden token: {kw}")
    return s

def wrap_scoped(sql: str) -> str:
    return f"SELECT * FROM ({sql}) q WHERE q.project_id = ANY(:authorized_project_ids)"
