import json
import logging
import re
import csv
import io
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from careerpilot.config import settings
from careerpilot.database import Base, engine, get_db
from careerpilot.models import DiscoveredJob, ResumeFile, SearchProfile
from careerpilot.schemas import JobCreate, JobRead, JobReview, ProfileCreate, ProfileRead, ProfileUpdate, ResumeRead
from careerpilot.services.job_scorer import encoded_score, score_job

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("careerpilot.api")
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc", ".txt"}


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    (settings.storage_dir / "resumes").mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="CareerPilot AI API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "careerpilot-api"}


@app.get("/api/profiles", response_model=list[ProfileRead])
def list_profiles(db: Session = Depends(get_db)):
    result = db.scalars(select(SearchProfile).order_by(SearchProfile.created_at.desc())).all()
    return [_profile_payload(profile) for profile in result]


@app.post("/api/profiles", response_model=ProfileRead, status_code=201)
def create_profile(payload: ProfileCreate, db: Session = Depends(get_db)):
    if payload.active:
        db.query(SearchProfile).update({SearchProfile.active: False})
    profile = SearchProfile(name=payload.name.strip(), criteria_json=json.dumps(payload.criteria), active=payload.active)
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return _profile_payload(profile)


@app.patch("/api/profiles/{profile_id}", response_model=ProfileRead)
def update_profile(profile_id: str, payload: ProfileUpdate, db: Session = Depends(get_db)):
    profile = db.get(SearchProfile, profile_id)
    if not profile:
        raise HTTPException(404, "Search profile not found")
    changes = payload.model_dump(exclude_unset=True)
    if changes.get("active"):
        db.query(SearchProfile).update({SearchProfile.active: False})
    if "name" in changes:
        clean_name = changes["name"].strip()
        if not clean_name:
            raise HTTPException(422, "Profile name cannot be empty")
        profile.name = clean_name
    if "criteria" in changes:
        profile.criteria_json = json.dumps(changes["criteria"])
    if "active" in changes:
        profile.active = changes["active"]
    db.commit()
    db.refresh(profile)
    return _profile_payload(profile)


@app.delete("/api/profiles/{profile_id}", status_code=204)
def delete_profile(profile_id: str, db: Session = Depends(get_db)):
    profile = db.get(SearchProfile, profile_id)
    if not profile:
        raise HTTPException(404, "Search profile not found")
    db.delete(profile)
    db.commit()


def _profile_payload(profile: SearchProfile) -> dict:
    return {"id": profile.id, "name": profile.name, "criteria": json.loads(profile.criteria_json),
            "active": profile.active, "created_at": profile.created_at, "updated_at": profile.updated_at}


def _job_payload(job: DiscoveredJob) -> dict:
    return {"id": job.id, "title": job.title, "company": job.company, "location": job.location,
            "description": job.description, "source_url": job.source_url, "status": job.status,
            "match_score": job.match_score, "score_breakdown": json.loads(job.score_breakdown_json),
            "notes": job.notes, "created_at": job.created_at}


@app.get("/api/jobs", response_model=list[JobRead])
def list_jobs(status: str | None = None, db: Session = Depends(get_db)):
    query = select(DiscoveredJob).order_by(DiscoveredJob.created_at.desc())
    if status:
        query = query.where(DiscoveredJob.status == status)
    return [_job_payload(job) for job in db.scalars(query).all()]


@app.post("/api/jobs", response_model=JobRead, status_code=201)
def create_job(payload: JobCreate, db: Session = Depends(get_db)):
    if payload.source_url:
        from urllib.parse import urlparse, urlunparse
        parsed = urlparse(payload.source_url.strip())
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise HTTPException(422, "Job URL must use HTTP or HTTPS")
        normalized_url = urlunparse((parsed.scheme.lower(), parsed.netloc.lower(), parsed.path.rstrip("/"),
                                     parsed.params, parsed.query, ""))
        duplicate = db.scalar(select(DiscoveredJob).where(DiscoveredJob.source_url == normalized_url))
        if duplicate:
            raise HTTPException(409, "This job URL is already in your job list")
    else:
        normalized_url = ""
    duplicate = db.scalar(select(DiscoveredJob).where(
        DiscoveredJob.title.ilike(payload.title.strip()), DiscoveredJob.company.ilike(payload.company.strip()),
        DiscoveredJob.location.ilike(payload.location.strip())))
    if duplicate:
        raise HTTPException(409, "A job with this title, company, and location already exists")
    active = db.scalar(select(SearchProfile).where(SearchProfile.active.is_(True)))
    job_data = {"title": payload.title.strip(), "company": payload.company.strip(),
                "location": payload.location.strip(), "description": payload.description.strip()}
    score = score_job(job_data, json.loads(active.criteria_json) if active else {})
    record = DiscoveredJob(**job_data, source_url=normalized_url, match_score=score["overall"],
                           score_breakdown_json=encoded_score(score))
    db.add(record)
    db.commit()
    db.refresh(record)
    return _job_payload(record)


@app.post("/api/jobs/import-csv")
async def import_jobs_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if Path(file.filename or "").suffix.lower() != ".csv":
        raise HTTPException(415, "Upload a CSV file")
    raw = await file.read(5 * 1024 * 1024 + 1)
    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(413, "CSV exceeds the 5 MB limit")
    try:
        text = raw.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
    except (UnicodeDecodeError, csv.Error) as exc:
        raise HTTPException(400, "CSV must be UTF-8 encoded and valid") from exc
    if not reader.fieldnames:
        raise HTTPException(422, "CSV needs a header row")

    def column(row: dict, *names: str) -> str:
        normalized = {re.sub(r"[^a-z0-9]", "", (key or "").lower()): value or "" for key, value in row.items()}
        return next((normalized.get(re.sub(r"[^a-z0-9]", "", name.lower()), "").strip()
                     for name in names if normalized.get(re.sub(r"[^a-z0-9]", "", name.lower()), "").strip()), "")

    profile = db.scalar(select(SearchProfile).where(SearchProfile.active.is_(True)))
    criteria = json.loads(profile.criteria_json) if profile else {}
    report = {"imported": 0, "duplicates": 0, "invalid": 0, "errors": []}
    for line, row in enumerate(reader, start=2):
        if not any((value or "").strip() for value in row.values() if value is not None):
            continue
        title = column(row, "Job Title", "Title")
        company = column(row, "Company", "Company Name", "Hiring Organization")
        location = column(row, "Location", "City")
        description = column(row, "Description", "Job Description")
        source_url = column(row, "Job URL", "URL", "Source URL", "Application URL")
        if not title or not company or len(description) < 20:
            report["invalid"] += 1
            report["errors"].append({"row": line, "reason": "Job Title, Company, and Description (20+ characters) are required"})
            continue
        normalized_url = ""
        if source_url:
            from urllib.parse import urlparse, urlunparse
            parsed = urlparse(source_url)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                report["invalid"] += 1
                report["errors"].append({"row": line, "reason": "Job URL must use HTTP or HTTPS"})
                continue
            normalized_url = urlunparse((parsed.scheme.lower(), parsed.netloc.lower(), parsed.path.rstrip("/"),
                                         parsed.params, parsed.query, ""))
        identity_checks = [and_(DiscoveredJob.title.ilike(title), DiscoveredJob.company.ilike(company),
                                DiscoveredJob.location.ilike(location))]
        if normalized_url:
            identity_checks.append(DiscoveredJob.source_url == normalized_url)
        duplicate_query = select(DiscoveredJob).where(or_(*identity_checks))
        if db.scalar(duplicate_query):
            report["duplicates"] += 1
            continue
        details = {"title": title, "company": company, "location": location, "description": description}
        score = score_job(details, criteria)
        db.add(DiscoveredJob(**details, source_url=normalized_url, match_score=score["overall"],
                             score_breakdown_json=encoded_score(score)))
        report["imported"] += 1
    db.commit()
    return report


@app.patch("/api/jobs/{job_id}", response_model=JobRead)
def review_job(job_id: str, payload: JobReview, db: Session = Depends(get_db)):
    job = db.get(DiscoveredJob, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    job.status = payload.status
    if payload.notes is not None:
        job.notes = payload.notes
    db.commit()
    db.refresh(job)
    return _job_payload(job)


@app.get("/api/resumes", response_model=list[ResumeRead])
def list_resumes(include_archived: bool = False, db: Session = Depends(get_db)):
    query = select(ResumeFile).order_by(ResumeFile.created_at.desc())
    if not include_archived:
        query = query.where(ResumeFile.archived.is_(False))
    return db.scalars(query).all()


@app.post("/api/resumes", response_model=ResumeRead, status_code=201)
async def upload_resume(file: UploadFile = File(...), db: Session = Depends(get_db)):
    original_name = Path(file.filename or "resume").name
    extension = Path(original_name).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(415, "Supported resume formats are PDF, DOC, DOCX, and TXT")
    content = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if not content:
        raise HTTPException(400, "The uploaded file is empty")
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"File exceeds the {settings.max_upload_mb} MB upload limit")
    stored_name = f"{uuid4().hex}{extension}"
    destination = settings.storage_dir / "resumes" / stored_name
    destination.write_bytes(content)
    record = ResumeFile(name=original_name, stored_name=stored_name,
                        content_type=file.content_type or "application/octet-stream", size_bytes=len(content))
    db.add(record)
    db.commit()
    db.refresh(record)
    logger.info("resume_uploaded id=%s bytes=%s", record.id, len(content))
    return record


@app.patch("/api/resumes/{resume_id}", response_model=ResumeRead)
def update_resume(resume_id: str, name: str | None = None, archived: bool | None = None,
                  db: Session = Depends(get_db)):
    record = db.get(ResumeFile, resume_id)
    if not record:
        raise HTTPException(404, "Resume not found")
    if name is not None:
        clean = re.sub(r"[\\/\x00-\x1f]", "", name).strip()
        if not clean:
            raise HTTPException(422, "Resume name cannot be empty")
        record.name = clean[:255]
    if archived is not None:
        record.archived = archived
    db.commit()
    db.refresh(record)
    return record


@app.delete("/api/resumes/{resume_id}", status_code=204)
def delete_resume(resume_id: str, db: Session = Depends(get_db)):
    record = db.get(ResumeFile, resume_id)
    if not record:
        raise HTTPException(404, "Resume not found")
    path = settings.storage_dir / "resumes" / record.stored_name
    if path.exists():
        path.unlink()
    db.delete(record)
    db.commit()

