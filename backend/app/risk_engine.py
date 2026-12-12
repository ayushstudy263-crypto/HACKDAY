from __future__ import annotations
from dataclasses import dataclass
from typing import Optional

SPI_THRESHOLD = 0.85
SLIP_DAYS_THRESHOLD = 15
CPI_THRESHOLD = 0.90
UTIL_OF_RELEASED_THRESHOLD = 0.95
PROGRESS_FLOOR = 80
CLEARANCE_REVIEW_DAYS = 45
UC_PENDING_DAYS = 30

@dataclass
class EVMMetrics:
    sanctioned: float
    planned_pct: float
    progress_pct: float
    utilized: float
    released: float
    slip_days: int
    uc_submitted: bool
    uc_pending_days: int
    clearance_max_review_days: int
    has_clearance_objection: bool

def compute_pv(m: EVMMetrics) -> float:
    return m.sanctioned * (m.planned_pct / 100.0)

def compute_ev(m: EVMMetrics) -> float:
    return m.sanctioned * (m.progress_pct / 100.0)

def compute_ac(m: EVMMetrics) -> float:
    return m.utilized

def compute_spi(m: EVMMetrics) -> Optional[float]:
    pv = compute_pv(m)
    if pv == 0:
        return None
    return compute_ev(m) / pv

def compute_cpi(m: EVMMetrics) -> Optional[float]:
    ac = compute_ac(m)
    if ac == 0:
        return None
    return compute_ev(m) / ac

def risk_schedule(m: EVMMetrics) -> bool:
    spi = compute_spi(m)
    if spi is not None and spi < SPI_THRESHOLD:
        return True
    if m.slip_days > SLIP_DAYS_THRESHOLD:
        return True
    return False

def risk_cost(m: EVMMetrics) -> bool:
    cpi = compute_cpi(m)
    if cpi is not None and cpi < CPI_THRESHOLD:
        return True
    if m.released > 0 and (m.utilized / m.released) > UTIL_OF_RELEASED_THRESHOLD and m.progress_pct < PROGRESS_FLOOR:
        return True
    return False

def risk_governance(m: EVMMetrics) -> bool:
    if m.clearance_max_review_days > CLEARANCE_REVIEW_DAYS:
        return True
    if m.has_clearance_objection:
        return True
    if (not m.uc_submitted) and m.uc_pending_days > UC_PENDING_DAYS:
        return True
    return False

def composite_severity(flags: dict) -> str:
    n = sum(1 for v in flags.values() if v)
    return {0: "Low", 1: "Medium", 2: "High", 3: "Critical"}.get(n, "Critical")

def evaluate(m: EVMMetrics) -> dict:
    flags = {
        "schedule": risk_schedule(m),
        "cost": risk_cost(m),
        "governance": risk_governance(m),
    }
    return {"flags": flags, "severity": composite_severity(flags), "spi": compute_spi(m), "cpi": compute_cpi(m), "pv": compute_pv(m), "ev": compute_ev(m), "ac": compute_ac(m)}
