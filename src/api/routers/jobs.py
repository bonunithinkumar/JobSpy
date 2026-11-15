import os
import re
import shutil
import logging
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

from src.api.dependencies import get_db
from src.database.repositories.job_repository import JobRepository
from src.services.jd_analyzer import analyze_jd
from src.services.matching.matcher import HybridMatcher
from src.services.selection.selector import ProjectSelector
from src.services.tailoring.tailor import ResumeTailor
from src.services.validation.fact_checker import FactChecker
from src.services.profile_builder import build_user_profile
from src.services.discovery.service import JobDiscoveryService

from src.schemas.jd import JobAnalysis
from src.schemas.matching import MatchResult
from src.schemas.selection import ProjectRelevanceResult
from src.schemas.tailoring import TailoringResult
from src.schemas.validation import FactCheckResult
from src.schemas.job import JobCreate, JobSummary
from src.database.models import SearchRun, Job, DailyShortlist

router = APIRouter(prefix="/api/jobs", tags=["Jobs"])

@router.get("", response_model=List[JobSummary])
def list_jobs(db: Session = Depends(get_db)):
    jobs = JobRepository.list_jobs(db)
    latest_run = db.query(SearchRun).order_by(SearchRun.id.desc()).first()
    cutoff = latest_run.started_at if (latest_run and latest_run.started_at) else None

    result = []
    for job in jobs:
        is_new = bool(cutoff and job.date_discovered and job.date_discovered >= cutoff)
        result.append(
            JobSummary(
                id=job.id,
                title=job.title,
                company=job.company,
                location=job.location,
                status=job.status,
                match_score=job.match_score,
                application_url=job.application_url,
                date_discovered=job.date_discovered,
                is_new=is_new,
                is_shortlisted=bool(job.is_shortlisted),
                has_tailored_resume=bool(job.tailored_resumes),
                source=job.source
            )
        )
    return result

@router.get("/shortlist", response_model=List[JobSummary])
def get_shortlist(db: Session = Depends(get_db)):
    """Returns candidate's active daily shortlist."""
    jobs = (
        db.query(Job)
        .filter(Job.is_shortlisted == True)
        .order_by(Job.match_score.desc())
        .all()
    )
    result = []
    for job in jobs:
        result.append(
            JobSummary(
                id=job.id,
                title=job.title,
                company=job.company,
                location=job.location,
                status=job.status,
                match_score=job.match_score,
                application_url=job.application_url,
                date_discovered=job.date_discovered,
                is_new=False,
                is_shortlisted=True,
                has_tailored_resume=bool(job.tailored_resumes)
            )
        )
    return result

@router.post("/{job_id}/shortlist", response_model=JobSummary)
def toggle_shortlist(job_id: int, db: Session = Depends(get_db)):
    """Toggles shortlist status for a job."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    job.is_shortlisted = not bool(job.is_shortlisted)
    entry = db.query(DailyShortlist).filter(DailyShortlist.job_id == job.id).first()
    if job.is_shortlisted:
        if not entry:
            entry = DailyShortlist(job_id=job.id, is_active=True, added_at=datetime.utcnow())
            db.add(entry)
        else:
            entry.is_active = True
    else:
        if entry:
            entry.is_active = False

    db.commit()
    db.refresh(job)
    return JobSummary(
        id=job.id,
        title=job.title,
        company=job.company,
        location=job.location,
        status=job.status,
        match_score=job.match_score,
        application_url=job.application_url,
        date_discovered=job.date_discovered,
        is_new=False,
        is_shortlisted=bool(job.is_shortlisted),
        has_tailored_resume=bool(job.tailored_resumes)
    )

@router.post("", response_model=JobSummary)
def create_job(job_in: JobCreate, db: Session = Depends(get_db)):
    job = JobRepository.create_job(
        db,
        title=job_in.title,
        company=job_in.company,
        complete_jd=job_in.complete_jd,
        location=job_in.location,
        application_url=job_in.application_url,
        source=job_in.source
    )
    return job

@router.post("/discover")
def discover_jobs(db: Session = Depends(get_db)):
    user_profile = build_user_profile(db)
    
    if not user_profile.target_roles:
        raise HTTPException(status_code=400, detail="Profile target_roles is empty. Please configure your settings first.")
        
    try:
        service = JobDiscoveryService()
        result = service.discover_jobs(db, user_profile)
        return result
    except Exception as e:
        logger.error(f"Error during job discovery: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{job_id}")
def get_job(job_id: int, db: Session = Depends(get_db)):
    job = JobRepository.get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
        
    latest_run = db.query(SearchRun).order_by(SearchRun.id.desc()).first()
    cutoff = latest_run.started_at if (latest_run and latest_run.started_at) else None
    is_new = bool(cutoff and job.date_discovered and job.date_discovered >= cutoff)

    # Build a composite response containing all relation data natively in a dict
    return {
        "id": job.id,
        "title": job.title,
        "company": job.company,
        "location": job.location,
        "complete_jd": job.complete_jd,
        "application_url": job.application_url,
        "status": job.status,
        "match_score": job.match_score,
        "date_discovered": job.date_discovered,
        "is_new": is_new,
        "analysis": job.analysis.analysis_json if job.analysis else None,
        "match_result": job.match_result.match_json if job.match_result else None,
        "project_selection": job.project_selection.selection_json if job.project_selection else None,
        "tailored_resumes": [
            {
                "id": r.id,
                "resume": r.resume_json,
                "ats": r.ats_json,
                "fact_check": r.fact_check.check_json if r.fact_check else None,
                "fact_check_status": r.fact_check.status if r.fact_check else None,
                "pdf_path": r.pdf_path,
                "tex_path": r.tex_path
            } for r in job.tailored_resumes
        ],
        "application": {
            "status": job.application.status,
            "applied_at": job.application.applied_at
        } if job.application else None
    }

@router.post("/{job_id}/analyze", response_model=JobAnalysis)
def analyze_job_jd(job_id: int, db: Session = Depends(get_db)):
    job = JobRepository.get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
        
    analysis = analyze_jd(job.complete_jd)
    JobRepository.save_analysis(db, job.id, analysis)
    return analysis

@router.post("/{job_id}/match", response_model=MatchResult)
def match_job(job_id: int, db: Session = Depends(get_db)):
    job = JobRepository.get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
        
    if not job.analysis:
        analysis = analyze_jd(job.complete_jd)
        JobRepository.save_analysis(db, job.id, analysis)
    else:
        analysis = JobAnalysis(**job.analysis.analysis_json)
        
    user_profile = build_user_profile(db)
    
    matcher = HybridMatcher()
    result = matcher.evaluate_job(analysis, user_profile)
    
    JobRepository.save_match_result(db, job.id, result)
    return result

@router.post("/{job_id}/select-projects", response_model=List[ProjectRelevanceResult])
def select_projects_for_job(job_id: int, db: Session = Depends(get_db)):
    job = JobRepository.get_job(db, job_id)
    if not job or not job.analysis:
        raise HTTPException(status_code=400, detail="Job not found or not analyzed yet")
        
    analysis = JobAnalysis(**job.analysis.analysis_json)
    user_profile = build_user_profile(db)
    
    selector = ProjectSelector()
    results = selector.evaluate_projects(analysis, user_profile.projects)
    
    JobRepository.save_project_selection(db, job.id, results)
    return results

from pydantic import BaseModel
import os
from src.database.models import ResumeTemplate, TailoredResumeRecord
from src.services.pipeline.latex import compile_latex_to_pdf

class TailorJobRequest(BaseModel):
    template_id: Optional[int] = None

class LatexResumeResponse(BaseModel):
    job_id: int
    latex_source: str
    template_id: Optional[int] = None
    template_name: Optional[str] = None
    has_pdf: bool = False
    has_tex: bool = False
    pdf_url: Optional[str] = None
    tex_url: Optional[str] = None

class UpdateLatexRequest(BaseModel):
    latex_source: str

class CompileLatexResponse(BaseModel):
    success: bool
    has_pdf: bool
    error_log: Optional[str] = None

@router.post("/{job_id}/tailor")
def tailor_resume_for_job(
    job_id: int, 
    payload: Optional[TailorJobRequest] = None, 
    db: Session = Depends(get_db)
):
    job = JobRepository.get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # 1. Auto-analyze JD if not analyzed yet
    if not job.analysis:
        analysis = analyze_jd(job.complete_jd)
        JobRepository.save_analysis(db, job.id, analysis)
    else:
        analysis = JobAnalysis(**job.analysis.analysis_json)

    user_profile = build_user_profile(db)

    # 2. Auto-select projects if not selected yet
    if not job.project_selection:
        selector = ProjectSelector()
        results = selector.evaluate_projects(analysis, user_profile.projects)
        JobRepository.save_project_selection(db, job.id, results)
        selection = results
    else:
        selection = [ProjectRelevanceResult(**r) for r in job.project_selection.selection_json]

    # 3. Safe match_result extraction (prevents AttributeError when match_result is None)
    match_result = MatchResult(**job.match_result.match_json) if (job.match_result and job.match_result.match_json) else None
    top_projects = [p for r in selection[:3] for p in user_profile.projects if p.name == r.project_name]

    # 4. Resolve Template
    template = None
    template_id = payload.template_id if payload else None
    if template_id:
        template = db.query(ResumeTemplate).get(template_id)
    if not template:
        template = db.query(ResumeTemplate).filter(ResumeTemplate.is_default == True).first()
    if not template:
        template = db.query(ResumeTemplate).first()

    template_latex = ""
    if template:
        if template.content:
            template_latex = template.content
        elif template.filepath and os.path.exists(template.filepath):
            try:
                with open(template.filepath, "r", encoding="utf-8") as f:
                    template_latex = f.read()
            except Exception:
                pass

    tailor = ResumeTailor()

    # 5. Direct LaTeX Tailoring if template is available
    if template_latex:
        latex_source = tailor.tailor_resume_latex(analysis, user_profile, match_result, top_projects, template_latex)
        success, tex_path, pdf_path, compile_err = compile_latex_to_pdf(latex_source, job.id)

        resume_rec = TailoredResumeRecord(
            job_id=job.id,
            template_id=template.id if template else None,
            latex_source=latex_source,
            tex_path=tex_path,
            pdf_path=pdf_path,
            resume_json={},
            ats_json={}
        )
        db.add(resume_rec)
        job.status = "READY"
        db.commit()
        db.refresh(resume_rec)

        return {
            "status": "success",
            "job_id": job.id,
            "has_pdf": bool(pdf_path and os.path.exists(pdf_path)),
            "latex_source": latex_source,
            "error_log": compile_err
        }
    else:
        # Fallback JSON tailoring if no LaTeX templates exist
        result = tailor.tailor_resume(analysis, user_profile, match_result, top_projects)
        JobRepository.save_tailored_resume(db, job.id, result)
        return result

@router.get("/{job_id}/resume/latex", response_model=LatexResumeResponse)
def get_resume_latex(job_id: int, db: Session = Depends(get_db)):
    job = JobRepository.get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if not job.tailored_resumes:
        return LatexResumeResponse(
            job_id=job.id,
            latex_source="",
            template_id=None,
            template_name=None,
            has_pdf=False,
            has_tex=False,
            pdf_url=f"/api/jobs/{job.id}/resume/pdf",
            tex_url=f"/api/jobs/{job.id}/resume/tex"
        )

    latest_record = job.tailored_resumes[-1]
    latex_source = latest_record.latex_source or ""
    if not latex_source and latest_record.tex_path and os.path.exists(latest_record.tex_path):
        try:
            with open(latest_record.tex_path, "r", encoding="utf-8") as f:
                latex_source = f.read()
        except Exception:
            pass

    has_pdf = bool(latest_record.pdf_path and os.path.exists(latest_record.pdf_path))
    has_tex = bool(latex_source or (latest_record.tex_path and os.path.exists(latest_record.tex_path)))

    return LatexResumeResponse(
        job_id=job.id,
        latex_source=latex_source,
        template_id=latest_record.template_id,
        template_name=latest_record.template.name if latest_record.template else None,
        has_pdf=has_pdf,
        has_tex=has_tex,
        pdf_url=f"/api/jobs/{job.id}/resume/pdf",
        tex_url=f"/api/jobs/{job.id}/resume/tex"
    )

@router.put("/{job_id}/resume/latex")
def update_resume_latex(
    job_id: int,
    payload: UpdateLatexRequest,
    db: Session = Depends(get_db)
):
    job = JobRepository.get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    success, tex_path, pdf_path, compile_err = compile_latex_to_pdf(payload.latex_source, job.id)

    if not job.tailored_resumes:
        latest_record = TailoredResumeRecord(
            job_id=job.id,
            latex_source=payload.latex_source,
            tex_path=tex_path,
            pdf_path=pdf_path,
            resume_json={},
            ats_json={},
            created_at=datetime.utcnow()
        )
        db.add(latest_record)
    else:
        latest_record = job.tailored_resumes[-1]
        latest_record.latex_source = payload.latex_source
        latest_record.tex_path = tex_path
        latest_record.pdf_path = pdf_path

    db.commit()

    return {
        "success": success,
        "has_pdf": bool(pdf_path and os.path.exists(pdf_path)),
        "error_log": compile_err,
        "pdf_url": f"/api/jobs/{job.id}/resume/pdf"
    }

@router.post("/{job_id}/resume/compile", response_model=CompileLatexResponse)
def compile_resume_latex(job_id: int, db: Session = Depends(get_db)):
    job = JobRepository.get_job(db, job_id)
    if not job or not job.tailored_resumes:
        raise HTTPException(status_code=404, detail="Tailored resume not found")

    latest_record = job.tailored_resumes[-1]
    source = latest_record.latex_source
    if not source and latest_record.tex_path and os.path.exists(latest_record.tex_path):
        with open(latest_record.tex_path, "r", encoding="utf-8") as f:
            source = f.read()

    if not source:
        raise HTTPException(status_code=400, detail="No LaTeX source available to compile")

    success, tex_path, pdf_path, compile_err = compile_latex_to_pdf(source, job.id)
    latest_record.tex_path = tex_path
    latest_record.pdf_path = pdf_path
    db.commit()

    return CompileLatexResponse(
        success=success,
        has_pdf=bool(pdf_path and os.path.exists(pdf_path)),
        error_log=compile_err
    )

@router.post("/{job_id}/fact-check", response_model=FactCheckResult)
def fact_check_resume(job_id: int, db: Session = Depends(get_db)):
    job = JobRepository.get_job(db, job_id)
    if not job or not job.tailored_resumes:
        raise HTTPException(status_code=400, detail="No tailored resume found to fact check")
        
    latest_resume_record = job.tailored_resumes[-1]
    user_profile = build_user_profile(db)
    checker = FactChecker()
    
    if latest_resume_record.latex_source:
        result = checker.validate_latex(latest_resume_record.latex_source, user_profile)
    elif latest_resume_record.resume_json and any(latest_resume_record.resume_json.values()):
        from src.schemas.tailoring import TailoredResumeContent, ATSOptimizationResult
        resume_content = TailoredResumeContent(**latest_resume_record.resume_json)
        ats_data = latest_resume_record.ats_json or {}
        ats_result = ATSOptimizationResult(
            **ats_data,
            required_skill_coverage=ats_data.get("required_skill_coverage", 100.0),
            preferred_skill_coverage=ats_data.get("preferred_skill_coverage", 100.0),
        )
        tailoring_result = TailoringResult(resume_content=resume_content, ats_analysis=ats_result)
        result = checker.validate(tailoring_result, user_profile)
    else:
        raise HTTPException(status_code=400, detail="No resume content or LaTeX found to fact check")
        
    JobRepository.save_fact_check(db, latest_resume_record.id, result)

    if result.status.value == "PASS":
        job.status = "READY"
    elif result.status.value == "REVIEW":
        job.status = "REVIEW_REQUIRED"
    elif result.status.value == "FAIL":
        job.status = "FAILED"
    db.commit()

    return result

@router.post("/{job_id}/apply")
def update_application(job_id: int, status: str, db: Session = Depends(get_db)):
    JobRepository.update_application_status(db, job_id, status)
    return {"status": "success"}

@router.get("/{job_id}/resume/pdf")
def download_resume_pdf(job_id: int, download: bool = False, db: Session = Depends(get_db)):
    job = JobRepository.get_job(db, job_id)
    if not job or not job.tailored_resumes:
        raise HTTPException(status_code=404, detail="Resume not found")
        
    latest_resume_record = job.tailored_resumes[-1]
    
    clean_company = re.sub(r'[^\w\-]', '_', job.company or "Job").strip('_') or "Job"
    pdf_filename = f"Resume_{clean_company}.pdf"
    disposition = "attachment" if download else "inline"
    
    # If PDF already exists on disk, stream it
    if latest_resume_record.pdf_path and os.path.exists(latest_resume_record.pdf_path):
        return FileResponse(
            path=latest_resume_record.pdf_path,
            media_type="application/pdf",
            content_disposition_type=disposition,
            filename=pdf_filename
        )

    # If PDF does not exist but we have LaTeX source, compile on demand!
    if latest_resume_record.latex_source:
        success, tex_path, pdf_path, compile_err = compile_latex_to_pdf(latest_resume_record.latex_source, job.id)
        if success and pdf_path and os.path.exists(pdf_path):
            latest_resume_record.tex_path = tex_path
            latest_resume_record.pdf_path = pdf_path
            db.commit()
            return FileResponse(
                path=pdf_path,
                media_type="application/pdf",
                content_disposition_type=disposition,
                filename=pdf_filename
            )
        else:
            raise HTTPException(status_code=400, detail=f"PDF compilation failed: {compile_err or 'Unknown error'}")

    raise HTTPException(status_code=404, detail="PDF not generated. Please generate or compile the resume first.")

@router.get("/{job_id}/resume/tex")
def download_resume_tex(job_id: int, db: Session = Depends(get_db)):
    job = JobRepository.get_job(db, job_id)
    if not job or not job.tailored_resumes:
        raise HTTPException(status_code=404, detail="Resume not found")
        
    latest_resume_record = job.tailored_resumes[-1]
    if latest_resume_record.latex_source:
        output_dir = f"data/resumes/{job.id}"
        os.makedirs(output_dir, exist_ok=True)
        tex_path = os.path.join(output_dir, "resume.tex")
        with open(tex_path, "w", encoding="utf-8") as f:
            f.write(latest_resume_record.latex_source)
        latest_resume_record.tex_path = tex_path
        db.commit()
        return FileResponse(
            path=tex_path,
            media_type="text/plain",
            filename=f"Resume_{job.company.replace(' ', '_') if job.company else 'Job'}.tex"
        )
    elif latest_resume_record.tex_path and os.path.exists(latest_resume_record.tex_path):
        return FileResponse(
            path=latest_resume_record.tex_path,
            media_type="text/plain",
            filename=f"Resume_{job.company.replace(' ', '_') if job.company else 'Job'}.tex"
        )

    raise HTTPException(status_code=404, detail="LaTeX source not generated")
 
@router.delete("/{job_id}")
def delete_job(job_id: int, db: Session = Depends(get_db)):
    job = JobRepository.get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Clean up any generated resume files on disk
    resume_dir = f"data/resumes/{job_id}"
    if os.path.exists(resume_dir):
        try:
            shutil.rmtree(resume_dir, ignore_errors=True)
        except Exception as e:
            logger.warning(f"Failed to delete resume directory {resume_dir}: {e}")

    success = JobRepository.delete_job(db, job_id)
    if not success:
        raise HTTPException(status_code=404, detail="Job not found")

    return {"status": "deleted", "job_id": job_id}

