from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, ForeignKey, Index
)
from database import Base


class ScanJob(Base):
    __tablename__ = "scan_jobs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(String(36), unique=True, nullable=False, index=True)
    target_url = Column(String(500), nullable=True)
    spec_source = Column(String(20))  # "url", "file", "text", "demo"
    status = Column(String(20), default="queued")  # queued/running/complete/failed
    total_endpoints = Column(Integer, default=0)
    scanned_endpoints = Column(Integer, default=0)
    overall_risk_score = Column(Float, nullable=True)
    risk_label = Column(String(20), nullable=True)  # CRITICAL/HIGH/MEDIUM/LOW/SAFE
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    error_message = Column(String(1000), nullable=True)


class Finding(Base):
    __tablename__ = "findings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(
        String(36),
        ForeignKey("scan_jobs.job_id"),
        index=True,
    )
    endpoint = Column(String(500))
    method = Column(String(10))
    vulnerability_type = Column(String(100))
    severity = Column(String(20))  # CRITICAL/HIGH/MEDIUM/LOW/INFO
    cvss_score = Column(Float)
    title = Column(String(200))
    description = Column(String(2000))
    evidence = Column(String(2000), nullable=True)
    remediation = Column(String(1000))
    discovered_at = Column(DateTime, default=datetime.utcnow)
