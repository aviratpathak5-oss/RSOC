from abc import ABC, abstractmethod
from datetime import datetime

import httpx

from config import settings
from models import Finding


class ScanModule(ABC):
    def __init__(self, http_client: httpx.AsyncClient, base_url: str):
        self.client = http_client
        self.base_url = base_url
        self.timeout = settings.REQUEST_TIMEOUT

    @abstractmethod
    async def run(self, endpoint: dict) -> list:
        pass

    def _make_finding(
        self,
        endpoint: dict,
        vuln_type: str,
        severity: str,
        title: str,
        description: str,
        evidence: str,
        remediation: str,
        cvss_score: float,
    ) -> Finding:
        return Finding(
            job_id="",  # will be set by engine
            endpoint=endpoint.get("full_url", endpoint.get("path", "")),
            method=endpoint.get("method", "GET"),
            vulnerability_type=vuln_type,
            severity=severity,
            cvss_score=cvss_score,
            title=title,
            description=description,
            evidence=evidence[:2000] if evidence else None,
            remediation=remediation,
            discovered_at=datetime.utcnow(),
        )

    async def _safe_request(self, method: str, url: str, **kwargs):
        try:
            kwargs.setdefault("timeout", self.timeout)
            resp = await self.client.request(method, url, **kwargs)
            return resp
        except Exception:
            return None
