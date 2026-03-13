import asyncio
from datetime import datetime

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from models import ScanJob, Finding
from scanner.scoring import calculate_overall_risk, deduplicate_findings
from scanner.modules.auth_tester import AuthTester
from scanner.modules.authz_checker import AuthZChecker
from scanner.modules.rate_limit_checker import RateLimitChecker
from scanner.modules.data_exposure import DataExposureChecker
from scanner.modules.injection_tester import InjectionTester


class ScannerEngine:
    def __init__(self, job_id: str, db: AsyncSession):
        self.job_id = job_id
        self.db = db
        self.client = httpx.AsyncClient(
            timeout=settings.REQUEST_TIMEOUT,
            follow_redirects=True,
            verify=False,
            headers={
                "User-Agent": "APISecurityScanner/1.0",
                "Accept": "application/json",
            },
        )
        base_url = ""
        self.modules = [
            AuthTester(self.client, base_url),
            AuthZChecker(self.client, base_url),
            RateLimitChecker(self.client, base_url),
            DataExposureChecker(self.client, base_url),
            InjectionTester(self.client, base_url),
        ]

    async def run(self, endpoints: list) -> None:
        try:
            # Update job status to running
            result = await self.db.execute(
                select(ScanJob).where(ScanJob.job_id == self.job_id)
            )
            job = result.scalars().first()
            if not job:
                return

            job.status = "running"
            job.total_endpoints = len(endpoints)
            await self.db.commit()

            all_findings = []

            for endpoint in endpoints:
                # Run all modules concurrently
                results = await asyncio.gather(
                    *[module.run(endpoint) for module in self.modules],
                    return_exceptions=True,
                )

                endpoint_findings = []
                for r in results:
                    if isinstance(r, list):
                        endpoint_findings.extend(r)
                    # Silently skip exceptions from individual modules

                # Deduplicate
                endpoint_findings = deduplicate_findings(endpoint_findings)

                # Set job_id and save to DB
                for f in endpoint_findings:
                    f.job_id = self.job_id
                    self.db.add(f)
                    all_findings.append(f)

                # Update progress
                job.scanned_endpoints += 1
                await self.db.commit()

                # Delay between endpoints
                await asyncio.sleep(settings.SCAN_DELAY)

            # Calculate overall risk
            score, label = calculate_overall_risk(all_findings)
            job.status = "complete"
            job.overall_risk_score = score
            job.risk_label = label
            job.completed_at = datetime.utcnow()
            await self.db.commit()

        except Exception as e:
            try:
                result = await self.db.execute(
                    select(ScanJob).where(ScanJob.job_id == self.job_id)
                )
                job = result.scalars().first()
                if job:
                    job.status = "failed"
                    job.error_message = str(e)[:1000]
                    await self.db.commit()
            except Exception:
                pass

        finally:
            await self.client.aclose()
