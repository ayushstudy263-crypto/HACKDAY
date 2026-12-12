from __future__ import annotations
from typing import List, Set

ROLE_HIERARCHY = {"SITE_ENGINEER": 1, "DISTRICT_OFFICER": 2, "CIRCUIT_LEAD": 3, "STATE_ADMIN": 4}

def authorized_project_ids(user: dict, all_projects: List[dict]) -> Set[str]:
    scope = user.get("scope", {})
    if scope.get("all"):
        return {p["id"] for p in all_projects}
    ids = set()
    if "states" in scope:
        ids |= {p["id"] for p in all_projects if p["state"] in scope["states"]}
    if "districts" in scope:
        ids |= {p["id"] for p in all_projects if p["district"] in scope["districts"]}
    if "projectIds" in scope:
        ids |= set(scope["projectIds"])
    return ids
