from __future__ import annotations
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, model_validator


class ScanRequest(BaseModel):
    target_url: Optional[str] = None
    spec_text: Optional[str] = None

    @model_validator(mode="after")
    def at_least_one(self):
        if not self.target_url and not self.spec_text:
            raise ValueError("Provide at least one of target_url or spec_text")
        return self


class FindingOut(BaseModel):
    id: int
    job_id: str
    endpoint: str
    method: str
    vulnerability_type: str
    severity: str
    cvss_score: float
    title: str
    description: str
    evidence: Optional[str] = None
    remediation: str
    discovered_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ScanJobOut(BaseModel):
    id: int
    job_id: str
    target_url: Optional[str] = None
    spec_source: Optional[str] = None
    status: str
    total_endpoints: int = 0
    scanned_endpoints: int = 0
    overall_risk_score: Optional[float] = None
    risk_label: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    findings: List[FindingOut] = []
    progress_percent: int = 0

    model_config = ConfigDict(from_attributes=True)


class ScanSubmitResponse(BaseModel):
    job_id: str
    status: str
    message: str


class ReportSummary(BaseModel):
    job_id: str
    target_url: str
    overall_risk_score: float
    risk_label: str
    total_findings: int
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    info_count: int
    scanned_at: str
    findings: List[FindingOut]
