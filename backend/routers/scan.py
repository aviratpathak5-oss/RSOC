import uuid
from typing import List
from urllib.parse import urlparse

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile, File
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db, AsyncSessionLocal
from models import ScanJob, Finding
from schemas import ScanRequest, ScanJobOut, ScanSubmitResponse, FindingOut
from scanner.endpoint_parser import EndpointParser
from scanner.scanner_engine import ScannerEngine
from demo_data import seed_demo_scan

router = APIRouter()


def validate_scan_target(target_url: str) -> tuple:
    """Validate scan target URL. Returns (is_valid, error_message)."""
    if not target_url:
        return False, "Target URL is required"

    if not target_url.startswith(('http://', 'https://')):
        return False, "URL must start with https:// or http://"

    try:
        parsed = urlparse(target_url)
        hostname = parsed.hostname or ""

        if '.' not in hostname and hostname != 'localhost':
            return False, f"Invalid domain '{hostname}'. Provide a real API URL like https://api.example.com"

        return True, ""

    except Exception as e:
        return False, f"Invalid URL: {str(e)}"


async def _run_scan_background(job_id: str, target_url: str, spec_text: str = None):
    """Run scan in background with its own DB session."""
    async with AsyncSessionLocal() as db:
        try:
            # Immediately set status to 'running' so frontend shows progress
            result = await db.execute(
                select(ScanJob).where(ScanJob.job_id == job_id)
            )
            job = result.scalars().first()
            if job:
                job.status = "running"
                await db.commit()

            parser = EndpointParser()
            endpoints = await parser.parse(target_url or "", spec_text)

            if not endpoints:
                result = await db.execute(
                    select(ScanJob).where(ScanJob.job_id == job_id)
                )
                job = result.scalars().first()
                if job:
                    job.status = "complete"
                    job.overall_risk_score = 0.0
                    job.risk_label = "SAFE"
                    job.total_endpoints = 0
                    job.scanned_endpoints = 0
                    from datetime import datetime
                    job.completed_at = datetime.utcnow()
                    await db.commit()
                return

            engine = ScannerEngine(job_id, db)
            await engine.run(endpoints)
        except (ValueError, ConnectionError) as e:
            # Catch endpoint parser validation errors
            try:
                result = await db.execute(
                    select(ScanJob).where(ScanJob.job_id == job_id)
                )
                job = result.scalars().first()
                if job:
                    error_str = str(e)
                    
                    if error_str.startswith('WEBSITE_ERROR:'):
                        url = error_str.replace('WEBSITE_ERROR:', '')
                        error_msg = (
                            f"The URL you entered appears to be a "
                            f"regular website, not an API.\n\n"
                            f"This scanner only works with REST APIs "
                            f"that return JSON responses.\n\n"
                            f"What went wrong:\n"
                            f"'{url}' returned an HTML webpage — "
                            f"APIs return JSON data, not HTML.\n\n"
                            f"Please try one of these real APIs instead:\n"
                            f"• https://petstore3.swagger.io/api/v3/openapi.json\n"
                            f"• https://jsonplaceholder.typicode.com\n"
                            f"• https://api.github.com\n"
                            f"• https://reqres.in/api\n"
                            f"• https://fakerestapi.azurewebsites.net"
                            f"/swagger/v1/swagger.json"
                        )
                    else:
                        error_msg = error_str[:1000]
                    
                    job.status = 'failed'
                    job.error_message = error_msg
                    await db.commit()
            except Exception:
                pass
        except Exception as e:
            try:
                result = await db.execute(
                    select(ScanJob).where(ScanJob.job_id == job_id)
                )
                job = result.scalars().first()
                if job:
                    job.status = "failed"
                    job.error_message = str(e)[:1000]
                    await db.commit()
            except Exception:
                pass


@router.post("/scan", response_model=ScanSubmitResponse, status_code=202)
async def submit_scan(
    req: ScanRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    # Server-side URL validation (Fix 2)
    if req.target_url and not req.spec_text:
        is_valid, error_msg = validate_scan_target(req.target_url)
        if not is_valid:
            raise HTTPException(
                status_code=422,
                detail={"error": "Invalid target", "message": error_msg},
            )

    job_id = str(uuid.uuid4())
    job = ScanJob(
        job_id=job_id,
        target_url=req.target_url or "",
        spec_source="text" if req.spec_text else "url",
        status="queued",
    )
    db.add(job)
    await db.commit()

    background_tasks.add_task(
        _run_scan_background, job_id, req.target_url, req.spec_text
    )

    return ScanSubmitResponse(
        job_id=job_id,
        status="queued",
        message="Scan started. Poll /api/scan/{job_id} for results.",
    )


@router.post("/scan/upload", response_model=ScanSubmitResponse, status_code=202)
async def upload_spec(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    content = await file.read()
    spec_text = content.decode("utf-8")

    job_id = str(uuid.uuid4())
    job = ScanJob(
        job_id=job_id,
        target_url=file.filename or "",
        spec_source="file",
        status="queued",
    )
    db.add(job)
    await db.commit()

    background_tasks.add_task(
        _run_scan_background, job_id, None, spec_text
    )

    return ScanSubmitResponse(
        job_id=job_id,
        status="queued",
        message="Scan started. Poll /api/scan/{job_id} for results.",
    )


@router.get("/scan/{job_id}", response_model=ScanJobOut, status_code=200)
async def get_scan(job_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ScanJob).where(ScanJob.job_id == job_id)
    )
    job = result.scalars().first()
    if not job:
        raise HTTPException(status_code=404, detail="Scan job not found")

    # Load findings
    findings_result = await db.execute(
        select(Finding).where(Finding.job_id == job_id)
    )
    findings = findings_result.scalars().all()

    total = max(job.total_endpoints, 1)
    progress = int((job.scanned_endpoints / total) * 100)

    return ScanJobOut(
        id=job.id,
        job_id=job.job_id,
        target_url=job.target_url,
        spec_source=job.spec_source,
        status=job.status,
        total_endpoints=job.total_endpoints,
        scanned_endpoints=job.scanned_endpoints,
        overall_risk_score=job.overall_risk_score,
        risk_label=job.risk_label,
        created_at=job.created_at,
        completed_at=job.completed_at,
        error_message=job.error_message,
        findings=[FindingOut.model_validate(f) for f in findings],
        progress_percent=progress,
    )


@router.get("/scans", response_model=List[ScanJobOut], status_code=200)
async def list_scans(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ScanJob).order_by(desc(ScanJob.created_at)).limit(20)
    )
    jobs = result.scalars().all()

    return [
        ScanJobOut(
            id=j.id,
            job_id=j.job_id,
            target_url=j.target_url,
            spec_source=j.spec_source,
            status=j.status,
            total_endpoints=j.total_endpoints,
            scanned_endpoints=j.scanned_endpoints,
            overall_risk_score=j.overall_risk_score,
            risk_label=j.risk_label,
            created_at=j.created_at,
            completed_at=j.completed_at,
            error_message=j.error_message,
            findings=[],
            progress_percent=int(
                (j.scanned_endpoints / max(j.total_endpoints, 1)) * 100
            ),
        )
        for j in jobs
    ]


@router.delete("/scan/{job_id}", status_code=200)
async def delete_scan(job_id: str, db: AsyncSession = Depends(get_db)):
    # Delete findings first
    findings_result = await db.execute(
        select(Finding).where(Finding.job_id == job_id)
    )
    for f in findings_result.scalars().all():
        await db.delete(f)

    result = await db.execute(
        select(ScanJob).where(ScanJob.job_id == job_id)
    )
    job = result.scalars().first()
    if not job:
        raise HTTPException(status_code=404, detail="Scan job not found")
    await db.delete(job)
    await db.commit()

    return {"deleted": True}


@router.get("/demo", status_code=200)
async def run_demo(db: AsyncSession = Depends(get_db)):
    job_id = await seed_demo_scan(db)
    return {"job_id": job_id, "status": "complete", "message": "Demo scan created."}
