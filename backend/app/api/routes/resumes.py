from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from fastapi.responses import Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.deps import get_current_user
from app.core.rate_limit import get_user_or_ip_key, limiter
from app.db.session import get_db
from app.models.career import Career, CareerSkill
from app.models.resume import Resume
from app.models.user import User
from app.schemas.auth import MessageResponse
from app.schemas.resume import (
    CareerListItem,
    ResumeDetailResponse,
    ResumeMatchRequest,
    ResumeSkillsConfirmRequest,
    ResumeSummaryItem,
)
from app.services.career_matcher import compute_career_match
from app.services.pdf_report import generate_resume_report_pdf
from app.services.resume_analyzer import analyze_resume_quality
from app.services.resume_extractor import ResumeExtractionError, extract_resume_text
from app.services.resume_parser import parse_resume_information
from app.services.skill_dictionary import normalize_skill_name
from app.services.storage import StorageError, get_storage_backend

router = APIRouter(tags=["Resumes & Careers"])
_settings = get_settings()

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/x-pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/octet-stream",  # some browsers/clients send generic octet-stream for .docx/.pdf
}


def _safe_filename(name: str) -> str:
    base = Path(name).name
    return re.sub(r"[^A-Za-z0-9._\-]+", "_", base)[:120] or "resume"


def _to_summary(resume: Resume) -> ResumeSummaryItem:
    cm = resume.career_match or {}
    return ResumeSummaryItem(
        id=resume.id,
        title=resume.title,
        original_filename=resume.original_filename,
        content_type=resume.content_type,
        file_size_bytes=resume.file_size_bytes,
        parse_status=resume.parse_status,
        extraction_method=resume.extraction_method,
        is_scanned=resume.is_scanned,
        page_count=resume.page_count,
        word_count=resume.word_count,
        quality_score=resume.quality_score,
        target_career_id=resume.target_career_id,
        target_career_title=cm.get("career_title") or (resume.target_career.title if resume.target_career else None),
        match_score=cm.get("match_score"),
        is_primary=resume.is_primary,
        analyzed_at=resume.analyzed_at,
        created_at=resume.created_at,
    )


def _to_detail(resume: Resume) -> ResumeDetailResponse:
    return ResumeDetailResponse(
        id=resume.id,
        user_id=resume.user_id,
        title=resume.title,
        original_filename=resume.original_filename,
        content_type=resume.content_type,
        file_size_bytes=resume.file_size_bytes,
        parse_status=resume.parse_status,
        extraction_method=resume.extraction_method,
        is_scanned=resume.is_scanned,
        page_count=resume.page_count,
        word_count=resume.word_count,
        quality_score=resume.quality_score,
        target_career_id=resume.target_career_id,
        is_primary=resume.is_primary,
        error_message=resume.error_message,
        raw_text=resume.raw_text,
        parsed_data=resume.parsed_data,
        confirmed_skills=resume.confirmed_skills,
        analysis_results=resume.analysis_results,
        career_match=resume.career_match,
        analyzed_at=resume.analyzed_at,
        created_at=resume.created_at,
        updated_at=resume.updated_at,
    )


def _get_owned_resume(resume_id: UUID, user: User, db: Session) -> Resume:
    resume = db.execute(
        select(Resume)
        .options(selectinload(Resume.target_career))
        .where(Resume.id == resume_id, Resume.user_id == user.id)
    ).scalar_one_or_none()
    if resume is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found.",
        )
    return resume


@router.get("/careers", response_model=list[CareerListItem])
def list_careers(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CareerListItem]:
    _ = current_user
    rows = db.execute(
        select(Career, func.count(CareerSkill.id).label("skill_count"))
        .outerjoin(CareerSkill, CareerSkill.career_id == Career.id)
        .group_by(Career.id)
        .order_by(Career.domain.asc(), Career.title.asc())
    ).all()
    return [
        CareerListItem(
            id=career.id,
            slug=career.slug,
            title=career.title,
            domain=career.domain,
            experience_level=career.experience_level,
            growth_outlook=career.growth_outlook,
            description=career.description,
            required_skill_count=skill_count,
        )
        for career, skill_count in rows
    ]


@router.get("/resumes", response_model=list[ResumeSummaryItem])
def list_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ResumeSummaryItem]:
    rows = (
        db.execute(
            select(Resume)
            .options(selectinload(Resume.target_career))
            .where(Resume.user_id == current_user.id)
            .order_by(Resume.is_primary.desc(), Resume.created_at.desc())
        )
        .scalars()
        .all()
    )
    return [_to_summary(row) for row in rows]


@router.post(
    "/resumes/upload",
    response_model=ResumeDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit(_settings.rate_limit_resume_upload, key_func=get_user_or_ip_key)
async def upload_and_analyze_resume(
    request: Request,
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    target_career_id: UUID | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeDetailResponse:
    _ = request
    settings = get_settings()
    max_bytes = settings.max_resume_size_mb * 1024 * 1024

    original_filename = Path(file.filename or "resume").name
    ext = Path(original_filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Only PDF (.pdf) and Word (.docx) files are accepted.",
        )

    if file.content_type and file.content_type.lower() not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported content type ({file.content_type}). Upload a valid PDF or DOCX file.",
        )

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is empty.",
        )
    if len(file_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the {settings.max_resume_size_mb} MB size limit.",
        )

    # Validate magic bytes so spoofed extensions are caught cleanly
    if ext == ".pdf" and not file_bytes.lstrip().startswith(b"%PDF"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF file header.",
        )
    if ext == ".docx" and not file_bytes.startswith(b"PK"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid DOCX archive header.",
        )

    if target_career_id is not None:
        career_exists = db.execute(
            select(Career.id).where(Career.id == target_career_id)
        ).scalar_one_or_none()
        if career_exists is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Selected target career not found.",
            )

    # Extract real text before storing permanently
    try:
        extraction = extract_resume_text(file_bytes, ext)
    except ResumeExtractionError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=exc.message,
        )

    # Persist file via configured storage backend (local disk or S3/R2 object storage)
    object_key = f"{current_user.id}/{uuid4().hex}_{_safe_filename(original_filename)}"
    try:
        storage = get_storage_backend()
        stored_key = storage.put_bytes(
            object_key,
            file_bytes,
            content_type=file.content_type or "application/octet-stream",
        )
    except StorageError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=exc.message,
        )

    parsed_data = parse_resume_information(extraction.text)
    parsed_data["extraction_warnings"] = extraction.warnings
    parsed_data["layout_metrics"] = extraction.layout_metrics

    confirmed_skills: list[dict[str, str]] = [
        {"name": s["name"], "category": s["category"]}
        for s in parsed_data.get("technical_skills", [])
    ]

    analysis_results = analyze_resume_quality(
        parsed_data=parsed_data,
        confirmed_skills=confirmed_skills,
        raw_text=extraction.text,
        layout_metrics=extraction.layout_metrics,
    )

    career_match: dict[str, Any] | None = None
    if target_career_id is not None:
        career_match = compute_career_match(
            career_id=target_career_id,
            confirmed_skills=confirmed_skills,
            parsed_data=parsed_data,
            db=db,
        )

    existing_count = db.execute(
        select(func.count(Resume.id)).where(Resume.user_id == current_user.id)
    ).scalar_one()

    cleaned_title = (title or "").strip() or Path(original_filename).stem[:180] or "Uploaded Resume"
    now = datetime.now(timezone.utc)

    resume = Resume(
        user_id=current_user.id,
        target_career_id=target_career_id,
        title=cleaned_title[:200],
        original_filename=original_filename[:255],
        storage_path=stored_key,
        content_type=file.content_type,
        file_size_bytes=len(file_bytes),
        file_sha256=hashlib.sha256(file_bytes).hexdigest(),
        raw_text=extraction.text,
        parsed_data=parsed_data,
        confirmed_skills=confirmed_skills,
        analysis_results=analysis_results,
        career_match=career_match,
        extraction_method=extraction.method,
        is_scanned=extraction.is_scanned,
        page_count=extraction.page_count,
        word_count=extraction.word_count,
        quality_score=Decimal(str(analysis_results["overall_score"])),
        parse_status="analyzed",
        is_primary=(existing_count == 0),
        analyzed_at=now,
    )
    db.add(resume)
    try:
        db.commit()
    except Exception:
        db.rollback()
        # Prevent orphaned objects if DB write fails
        storage.delete(stored_key)
        raise
    db.refresh(resume)
    return _to_detail(resume)


@router.get("/resumes/{resume_id}", response_model=ResumeDetailResponse)
def get_resume_detail(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeDetailResponse:
    resume = _get_owned_resume(resume_id, current_user, db)
    return _to_detail(resume)


@router.patch("/resumes/{resume_id}/skills", response_model=ResumeDetailResponse)
def confirm_resume_skills(
    resume_id: UUID,
    payload: ResumeSkillsConfirmRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeDetailResponse:
    resume = _get_owned_resume(resume_id, current_user, db)

    deduped: dict[str, dict[str, str]] = {}
    for item in payload.skills:
        canonical, default_cat = normalize_skill_name(item.name)
        category = (item.category or "").strip() or default_cat
        key = canonical.lower()
        if key not in deduped:
            deduped[key] = {"name": canonical, "category": category}

    confirmed_skills = sorted(deduped.values(), key=lambda s: (s["category"], s["name"]))
    resume.confirmed_skills = confirmed_skills

    parsed_data = dict(resume.parsed_data or {})
    layout_metrics = parsed_data.get("layout_metrics", {
        "page_count": resume.page_count or 1,
        "word_count": resume.word_count or 0,
        "bullet_lines": 0,
    })
    analysis_results = analyze_resume_quality(
        parsed_data=parsed_data,
        confirmed_skills=confirmed_skills,
        raw_text=resume.raw_text or "",
        layout_metrics=layout_metrics,
    )
    resume.analysis_results = analysis_results
    resume.quality_score = Decimal(str(analysis_results["overall_score"]))
    resume.analyzed_at = datetime.now(timezone.utc)

    if resume.target_career_id is not None:
        resume.career_match = compute_career_match(
            career_id=resume.target_career_id,
            confirmed_skills=confirmed_skills,
            parsed_data=parsed_data,
            db=db,
        )

    db.add(resume)
    db.commit()
    db.refresh(resume)
    return _to_detail(resume)


@router.post("/resumes/{resume_id}/match", response_model=ResumeDetailResponse)
def match_resume_to_career(
    resume_id: UUID,
    payload: ResumeMatchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeDetailResponse:
    resume = _get_owned_resume(resume_id, current_user, db)
    try:
        career_match = compute_career_match(
            career_id=payload.career_id,
            confirmed_skills=list(resume.confirmed_skills or []),
            parsed_data=dict(resume.parsed_data or {}),
            db=db,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    resume.target_career_id = payload.career_id
    resume.career_match = career_match
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return _to_detail(resume)


@router.patch("/resumes/{resume_id}/primary", response_model=ResumeDetailResponse)
def set_primary_resume(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeDetailResponse:
    resume = _get_owned_resume(resume_id, current_user, db)
    all_user_resumes = (
        db.execute(select(Resume).where(Resume.user_id == current_user.id))
        .scalars()
        .all()
    )
    for item in all_user_resumes:
        item.is_primary = item.id == resume.id
        db.add(item)
    db.commit()
    db.refresh(resume)
    return _to_detail(resume)


@router.get("/resumes/{resume_id}/file")
def download_original_resume(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    resume = _get_owned_resume(resume_id, current_user, db)
    if not resume.storage_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Stored resume file not found.",
        )
    try:
        storage = get_storage_backend()
        file_bytes = storage.get_bytes(resume.storage_path)
    except StorageError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=exc.message,
        )

    safe_name = _safe_filename(resume.original_filename)
    media_type = resume.content_type or "application/octet-stream"
    return Response(
        content=file_bytes,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{safe_name}"'},
    )


@router.get("/resumes/{resume_id}/report")
def download_resume_report(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    resume = _get_owned_resume(resume_id, current_user, db)
    if not resume.analysis_results:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This resume has not been analyzed yet.",
        )

    pdf_bytes = generate_resume_report_pdf(
        user_name=current_user.full_name,
        user_email=current_user.email,
        resume_title=resume.title,
        original_filename=resume.original_filename,
        analyzed_at=resume.analyzed_at,
        parsed_data=dict(resume.parsed_data or {}),
        confirmed_skills=list(resume.confirmed_skills or []),
        analysis_results=dict(resume.analysis_results or {}),
        career_match=resume.career_match,
    )
    safe_slug = re.sub(r"[^A-Za-z0-9._\-]+", "_", resume.title)[:60] or "resume"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="NEUROPATH_Report_{safe_slug}.pdf"'
        },
    )


@router.delete("/resumes/{resume_id}", response_model=MessageResponse)
def delete_resume(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    resume = _get_owned_resume(resume_id, current_user, db)
    storage_path = resume.storage_path
    was_primary = resume.is_primary

    db.delete(resume)
    db.commit()

    if storage_path:
        try:
            storage = get_storage_backend()
            storage.delete(storage_path)
        except StorageError:
            pass

    if was_primary:
        latest = db.execute(
            select(Resume)
            .where(Resume.user_id == current_user.id)
            .order_by(Resume.created_at.desc())
            .limit(1)
        ).scalar_one_or_none()
        if latest is not None:
            latest.is_primary = True
            db.add(latest)
            db.commit()

    return MessageResponse(message="Resume deleted.")
