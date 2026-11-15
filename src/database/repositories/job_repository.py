from typing import List, Optional, Any
from sqlalchemy.orm import Session
from sqlalchemy.orm import joinedload
from src.database.models import (
    Job, JobAnalysisRecord, MatchResultRecord, ProjectSelectionRecord,
    TailoredResumeRecord, FactCheckRecord, Application
)
from src.schemas.jd import JobAnalysis
from src.schemas.matching import MatchResult
from src.schemas.selection import ProjectRelevanceResult
from src.schemas.tailoring import TailoringResult
from src.schemas.validation import FactCheckResult

from datetime import datetime

class JobRepository:
    
    @staticmethod
    def create_job(db: Session, title: str, company: str, complete_jd: str, **kwargs) -> Job:
        job = Job(
            title=title,
            company=company,
            complete_jd=complete_jd,
            **kwargs
        )
        db.add(job)
        db.commit()
        db.refresh(job)
        return job

    @staticmethod
    def upsert_job(db: Session, title: str, company: str, complete_jd: str, source: str, source_job_id: str, location: str = None, application_url: str = None, remote_status: str = None, date_posted: Any = None) -> tuple[Job, bool]:
        """
        Upserts a job based on source and source_job_id. 
        Falls back to company+title+location exact match if source_job_id is missing.
        Returns a tuple of (Job, created: bool).
        """
        # Parse date_posted if provided as a string
        parsed_date_posted = None
        if date_posted:
            if isinstance(date_posted, datetime):
                parsed_date_posted = date_posted
            elif isinstance(date_posted, str):
                try:
                    clean_str = date_posted.replace('Z', '+00:00')
                    parsed_date_posted = datetime.fromisoformat(clean_str)
                except Exception:
                    parsed_date_posted = None

        # Try finding by source & source_job_id
        job = db.query(Job).filter(Job.source == source, Job.source_job_id == source_job_id).first()
        
        # Fallback deduplication
        if not job:
            loc_filter = Job.location == location if location else Job.location.is_(None)
            job = db.query(Job).filter(
                Job.company == company,
                Job.title == title,
                loc_filter
            ).first()
            
        if job:
            # Update fields only if changed, avoiding heavy disk writes on existing jobs
            changed = False
            if application_url and job.application_url != application_url:
                job.application_url = application_url
                changed = True
            if complete_jd and job.complete_jd != complete_jd:
                job.complete_jd = complete_jd
                changed = True
            if parsed_date_posted and job.date_posted != parsed_date_posted:
                job.date_posted = parsed_date_posted
                changed = True
            if not job.source_job_id and source_job_id:
                job.source_job_id = source_job_id
                changed = True
            if changed:
                db.flush()
            return job, False
            
        # Create new
        job = Job(
            title=title,
            company=company,
            location=location,
            source=source,
            source_job_id=source_job_id,
            application_url=application_url,
            complete_jd=complete_jd,
            remote_status=remote_status,
            date_posted=parsed_date_posted
        )
        db.add(job)
        db.flush()
        return job, True

    @staticmethod
    def get_job(db: Session, job_id: int) -> Optional[Job]:
        return db.query(Job).options(
            joinedload(Job.analysis),
            joinedload(Job.match_result),
            joinedload(Job.project_selection),
            joinedload(Job.tailored_resumes).joinedload(TailoredResumeRecord.fact_check),
            joinedload(Job.application)
        ).filter(Job.id == job_id).first()
        
    @staticmethod
    def list_jobs(db: Session) -> List[Job]:
        return db.query(Job).order_by(Job.match_score.desc().nullslast(), Job.id.desc()).all()
        
    @staticmethod
    def save_analysis(db: Session, job_id: int, analysis: JobAnalysis) -> JobAnalysisRecord:
        record = db.query(JobAnalysisRecord).filter(JobAnalysisRecord.job_id == job_id).first()
        if not record:
            record = JobAnalysisRecord(job_id=job_id)
            db.add(record)
        record.analysis_json = analysis.model_dump()
        
        job = db.query(Job).get(job_id)
        if job:
            job.status = "ANALYZED"
            
        db.commit()
        db.refresh(record)
        return record
        
    @staticmethod
    def save_match_result(db: Session, job_id: int, result: MatchResult) -> MatchResultRecord:
        record = db.query(MatchResultRecord).filter(MatchResultRecord.job_id == job_id).first()
        if not record:
            record = MatchResultRecord(job_id=job_id)
            db.add(record)
        record.score = result.overall_match_score
        record.match_json = result.model_dump()
        
        job = db.query(Job).get(job_id)
        if job:
            job.match_score = result.overall_match_score
            
        db.commit()
        db.refresh(record)
        return record

    @staticmethod
    def save_project_selection(db: Session, job_id: int, results: List[ProjectRelevanceResult]) -> ProjectSelectionRecord:
        record = db.query(ProjectSelectionRecord).filter(ProjectSelectionRecord.job_id == job_id).first()
        if not record:
            record = ProjectSelectionRecord(job_id=job_id)
            db.add(record)
        record.selection_json = [r.model_dump() for r in results]
        db.commit()
        db.refresh(record)
        return record
        
    @staticmethod
    def save_tailored_resume(db: Session, job_id: int, result: TailoringResult) -> TailoredResumeRecord:
        # For Tailored resumes, we allow multiple but typically we just add a new one.
        record = TailoredResumeRecord(
            job_id=job_id,
            resume_json=result.resume_content.model_dump(),
            ats_json=result.ats_analysis.model_dump()
        )
        db.add(record)
        
        job = db.query(Job).get(job_id)
        if job:
            job.status = "TAILORED"
            
        db.commit()
        db.refresh(record)
        return record
        
    @staticmethod
    def save_fact_check(db: Session, resume_id: int, result: FactCheckResult) -> FactCheckRecord:
        record = db.query(FactCheckRecord).filter(FactCheckRecord.tailored_resume_id == resume_id).first()
        if not record:
            record = FactCheckRecord(tailored_resume_id=resume_id)
            db.add(record)
        record.status = result.status.value
        record.check_json = result.model_dump()
        
        db.commit()
        db.refresh(record)
        return record
        
    @staticmethod
    def update_application_status(db: Session, job_id: int, status: str, notes: str = None) -> Application:
        app = db.query(Application).filter(Application.job_id == job_id).first()
        if not app:
            app = Application(job_id=job_id)
            db.add(app)
        app.status = status
        if notes is not None:
            app.notes = notes
            
        db.commit()
        db.refresh(app)
        return app

    @staticmethod
    def delete_job(db: Session, job_id: int) -> bool:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            return False
        # Clean up child records explicitly to prevent orphaned entries in SQLite
        db.query(MatchResultRecord).filter(MatchResultRecord.job_id == job_id).delete(synchronize_session=False)
        db.query(JobAnalysisRecord).filter(JobAnalysisRecord.job_id == job_id).delete(synchronize_session=False)
        db.query(ProjectSelectionRecord).filter(ProjectSelectionRecord.job_id == job_id).delete(synchronize_session=False)
        db.query(Application).filter(Application.job_id == job_id).delete(synchronize_session=False)
        
        resumes = db.query(TailoredResumeRecord).filter(TailoredResumeRecord.job_id == job_id).all()
        for r in resumes:
            db.query(FactCheckRecord).filter(FactCheckRecord.tailored_resume_id == r.id).delete(synchronize_session=False)
        db.query(TailoredResumeRecord).filter(TailoredResumeRecord.job_id == job_id).delete(synchronize_session=False)

        db.delete(job)
        db.commit()
        db.expire_all()
        return True
