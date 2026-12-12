import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.rbac import authorized_project_ids
from app.risk_engine import evaluate, EVMMetrics

PROJECTS = [
    {"id": "P1", "state": "Uttar Pradesh", "district": "Varanasi"},
    {"id": "P2", "state": "Uttar Pradesh", "district": "Agra"},
    {"id": "P3", "state": "Rajasthan", "district": "Jaipur"},
]

def test_district_officer_isolation():
    user = {"role": "DISTRICT_OFFICER", "scope": {"districts": ["Varanasi"]}}
    ids = authorized_project_ids(user, PROJECTS)
    assert ids == {"P1"}
    assert "P2" not in ids and "P3" not in ids

def test_state_admin_all():
    user = {"role": "STATE_ADMIN", "scope": {"all": True}}
    ids = authorized_project_ids(user, PROJECTS)
    assert ids == {"P1", "P2", "P3"}

def test_site_engineer_project():
    user = {"role": "SITE_ENGINEER", "scope": {"projectIds": ["P3"]}}
    ids = authorized_project_ids(user, PROJECTS)
    assert ids == {"P3"}

def test_risk_boundary_spi_exact():
    m = EVMMetrics(sanctioned=100, planned_pct=50, progress_pct=42.5, utilized=40, released=50, slip_days=0, uc_submitted=True, uc_pending_days=0, clearance_max_review_days=0, has_clearance_objection=False)
    r = evaluate(m)
    assert r["spi"] == 0.85
    assert r["flags"]["schedule"] is False  # below 0.85 triggers; exactly 0.85 does not

def test_risk_schedule_triggered():
    m = EVMMetrics(sanctioned=100, planned_pct=50, progress_pct=40, utilized=40, released=50, slip_days=0, uc_submitted=True, uc_pending_days=0, clearance_max_review_days=0, has_clearance_objection=False)
    r = evaluate(m)
    assert r["flags"]["schedule"] is True

def test_sql_injection_rejected():
    from app.sql_validator import validate_sql, SQLValidationError
    for bad in ["SELECT 1; DROP TABLE projects", "INSERT INTO projects VALUES (1)", "SELECT * FROM projects WHERE 1=1; SELECT * FROM users", "DELETE FROM projects"]:
        try:
            validate_sql(bad)
            assert False, f"should reject: {bad}"
        except SQLValidationError:
            pass
