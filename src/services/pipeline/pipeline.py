import os
import logging
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from src.database.session import SessionLocal
from src.database.models import (
    SearchRun, Job, JobAnalysisRecord, MatchResultRecord,
    ProjectSelectionRecord, TailoredResumeRecord, FactCheckRecord,
    ResumeTemplate, DailyShortlist
)
from src.database.repositories.job_repository import JobRepository
from src.services.discovery.service import JobDiscoveryService
from src.services.jd_analyzer import analyze_jd
from src.services.matching.matcher import HybridMatcher
from src.services.selection.selector import ProjectSelector
from src.services.tailoring.tailor import ResumeTailor
from src.services.validation.fact_checker import FactChecker
from src.services.pipeline.latex import generate_resume_files
import json
import time

from datetime import datetime

logger = logging.getLogger(__name__)

def update_run_status(db: Session, run: SearchRun, status: str, error: str = None):
    try:
        run.status = status
        if status in ["COMPLETED", "FAILED"]:
            run.completed_at = datetime.utcnow()
        if error:
            run.error_log = (run.error_log or "") + "\n" + error
        db.commit()
    except Exception:
        try:
            db.rollback()
            fresh_run = db.get(SearchRun, run.id)
            if fresh_run:
                fresh_run.status = status
                if status in ["COMPLETED", "FAILED"]:
                    fresh_run.completed_at = datetime.utcnow()
                if error:
                    fresh_run.error_log = (fresh_run.error_log or "") + "\n" + error
                db.commit()
        except Exception as e:
            logger.error(f"Failed to update run status: {e}")

def generate_latex_content(resume: Any) -> Dict[str, str]:
    # resume is a TailoredResumeContent object
    # We will generate raw LaTeX blocks to substitute into the template
    content = {}
    content["SUMMARY"] = resume.summary.text if resume.summary else ""
    
    # Skills
    skills_tex = []
    if resume.skills:
        for category, items in resume.skills.items():
            skills_tex.append(rf"\textbf{{{category}}}: {', '.join(items)}")
    content["SKILLS"] = r" \\ ".join(skills_tex)
    
    # Experience
    exp_tex = []
    if resume.experience:
        for exp in resume.experience:
            exp_tex.append(rf"\textbf{{{exp.title}}} at \textbf{{{exp.company}}}")
            exp_tex.append(r"\begin{itemize}")
            for bullet in exp.bullets:
                exp_tex.append(rf"  \item {bullet.text}")
            exp_tex.append(r"\end{itemize}")
    content["EXPERIENCE"] = "\n".join(exp_tex)
    
    # Projects
    proj_tex = []
    if resume.projects:
        for proj in resume.projects:
            proj_tex.append(rf"\textbf{{{proj.project_name}}}")
            proj_tex.append(r"\begin{itemize}")
            for bullet in proj.bullets:
                proj_tex.append(rf"  \item {bullet.text}")
            proj_tex.append(r"\end{itemize}")
    content["PROJECTS"] = "\n".join(proj_tex)
    
    content["EDUCATION"] = r" \\ ".join(resume.education) if resume.education else ""
    content["CERTIFICATIONS"] = r" \\ ".join(resume.certifications) if resume.certifications else ""
    content["COURSEWORK"] = r" \\ ".join(resume.coursework) if getattr(resume, "coursework", None) else ""
    content["ACHIEVEMENTS"] = r" \\ ".join(resume.achievements) if getattr(resume, "achievements", None) else ""
    
    return content

def run_pipeline(run_id: int):
    db = SessionLocal()
    run = db.get(SearchRun, run_id)
    if not run:
        logger.error(f"Search run {run_id} not found.")
        db.close()
        return

    try:
        from src.services.profile_builder import build_user_profile
        profile = build_user_profile(db)
        if not profile:
            update_run_status(db, run, "FAILED", "No user profile found")
            return

        # 1. Discovery
        update_run_status(db, run, "DISCOVERING")
        discovery_svc = JobDiscoveryService()
        discovery_results = discovery_svc.discover_jobs(db, profile)
        
        # 2. Fast Deterministic Matching (Screen ONLY newly discovered jobs from this run)
        update_run_status(db, run, "MATCHING")
        new_job_ids = discovery_results.get("new_job_ids", [])
        
        # We screen ONLY newly discovered jobs from this run plus any jobs currently in status 'NEW'.
        # Previously matched jobs retain their assigned scores and are NOT re-evaluated,
        # preserving system resources and previously assigned match scores.
        if new_job_ids:
            jobs_to_screen = db.query(Job).filter(Job.id.in_(new_job_ids)).order_by(Job.id.desc()).all()
        else:
            jobs_to_screen = db.query(Job).filter(Job.status == "NEW").order_by(Job.id.desc()).all()
            
        run.jobs_discovered = len(jobs_to_screen)
        db.commit()
        
        from src.services.matching.deterministic_matcher import DeterministicMatcher
        det_matcher = DeterministicMatcher()

        newly_matched_ids = []

        for job in jobs_to_screen:
            try:
                det_res = det_matcher.evaluate_raw_job(
                    title=job.title or "",
                    complete_jd=job.complete_jd or "",
                    location=job.location or "",
                    remote_status=job.remote_status or "",
                    user=profile
                )
                score = det_res["deterministic_score"]
                rec_label = "Strong Match" if score >= 75 else ("Good / Moderate Match" if score >= 60 else ("Weak Match" if score >= 40 else "Poor Match"))
                match_data = {
                    "overall_match_score": score,
                    "deterministic_score": score,
                    "llm_score": None,
                    "role_fit": det_res["role_score"],
                    "skill_match": det_res["skill_score"],
                    "experience_fit": det_res["exp_score"],
                    "location_fit": det_res["loc_score"],
                    "preference_fit": 100.0,
                    "matched_required_skills": det_res["matched_required"],
                    "missing_required_skills": det_res["missing_required"],
                    "matched_preferred_skills": det_res["matched_preferred"],
                    "missing_preferred_skills": det_res["missing_preferred"],
                    "strengths": [f"Skill match: {s}" for s in det_res["matched_required"][:5]],
                    "gaps": [f"Missing skill: {s}" for s in det_res["missing_required"][:5]],
                    "contextual_matches": [],
                    "contextual_gaps": [],
                    "recommendation": rec_label,
                    "explanation": f"Preliminary deterministic score: {score:.1f}% based on target roles, location/remote preferences, tech stack, and experience alignment.",
                    "confidence": "Medium"
                }

                match_rec = db.query(MatchResultRecord).filter(MatchResultRecord.job_id == job.id).first()
                if not match_rec:
                    match_rec = MatchResultRecord(
                        job_id=job.id,
                        score=score,
                        match_json=match_data
                    )
                    db.add(match_rec)
                else:
                    match_rec.score = score
                    match_rec.match_json = match_data

                is_eligible = det_res.get("is_eligible", True)
                job.match_score = score
                if not is_eligible:
                    job.status = "DISQUALIFIED"
                    job.is_shortlisted = False
                else:
                    job.status = "MATCHED"
                    run.jobs_matched += 1
                    newly_matched_ids.append(job.id)
            except Exception as e:
                logger.error(f"Error matching job {job.id}: {e}")

        db.commit()

        # ── CANDIDATE SELECTION FOR TAILORING ──────────────────────────────────
        update_run_status(db, run, "RANKING")

        # Select top eligible jobs newly matched in THIS run ordered by match score
        top_candidates = []
        if newly_matched_ids:
            newly_matched_jobs = (
                db.query(Job)
                .filter(Job.id.in_(newly_matched_ids), Job.match_score >= 40.0)
                .order_by(Job.match_score.desc())
                .all()
            )
            top_candidates = [j for j in newly_matched_jobs if not j.tailored_resumes][:5]

        # Prioritize newly discovered and matched jobs from this run
        top_5_jobs = top_candidates
        logger.info(f"Selected {len(top_5_jobs)} newly matched jobs from this run for resume tailoring.")

        update_run_status(db, run, "TAILORING")
        selector = ProjectSelector()
        tailor = ResumeTailor()
        fact_checker = FactChecker()
        
        # Load template
        template = None
        if run.template_id:
            template = db.get(ResumeTemplate, run.template_id)
        if not template:
            template = db.query(ResumeTemplate).filter(ResumeTemplate.is_default == True).first()
        if not template:
            template = db.query(ResumeTemplate).first()
            
        for job in top_5_jobs:
            job_id_val = getattr(job, "id", None)
            job_title_val = getattr(job, "title", "Job")
            try:
                # Guard: skip jobs that already have a tailored resume
                if job.tailored_resumes:
                    logger.info(f"Job {job_id_val} ({job_title_val!r}) already tailored — skipping.")
                    continue
                # Deep Analysis: Run analyze_jd ONLY on top candidates for tailoring
                analysis_obj = job.analysis.analysis_json if job.analysis else None
                if not analysis_obj:
                    analysis = analyze_jd(job.complete_jd)
                    analysis_rec = JobRepository.save_analysis(db, job.id, analysis)
                    analysis_obj = analysis_rec.analysis_json
                    run.jobs_analyzed += 1
                    db.commit()
                else:
                    run.jobs_analyzed += 1
                    db.commit()
                    
                match_obj = job.match_result.match_json if job.match_result else None
                if not match_obj:
                    continue
                    
                from src.schemas.jd import JobAnalysis
                from src.schemas.matching import MatchResult
                a_obj = JobAnalysis(**analysis_obj)
                m_obj = MatchResult(**match_obj)
                
                # Select Projects — evaluate all user projects against this job's analysis
                selection = selector.evaluate_projects(a_obj, profile.projects)
                top_selection = selection[:3]
                JobRepository.save_project_selection(db, job.id, selection)
                
                # Get the actual ProjectDraft objects for the top selected projects
                top_project_names = {s.project_name for s in top_selection}
                top_projects = [p for p in profile.projects if p.name in top_project_names]
                
                # Load Template LaTeX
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

                if template_latex:
                    # Direct Unified LaTeX Tailoring
                    latex_source = tailor.tailor_resume_latex(a_obj, profile, m_obj, top_projects, template_latex)
                    
                    from src.services.pipeline.latex import compile_latex_to_pdf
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
                    db.flush()
                    
                    fc_result = fact_checker.validate_latex(latex_source, profile)
                    fc_rec = FactCheckRecord(
                        tailored_resume_id=resume_rec.id,
                        status=fc_result.status.value,
                        check_json=fc_result.model_dump()
                    )
                    db.add(fc_rec)

                    job.status = "READY" if fc_result.status.value == "PASS" else ("REVIEW_REQUIRED" if fc_result.status.value == "REVIEW" else "FAILED")
                    run.jobs_tailored += 1
                    db.commit()
                else:
                    # Fallback JSON tailoring if no LaTeX template is available
                    tailoring_result = tailor.tailor_resume(a_obj, profile, m_obj, top_projects)
                    fc_result = fact_checker.validate(tailoring_result, profile)
                    
                    resume_rec = TailoredResumeRecord(
                        job_id=job.id,
                        resume_json=tailoring_result.resume_content.model_dump(),
                        ats_json=tailoring_result.ats_analysis.model_dump()
                    )
                    db.add(resume_rec)
                    db.flush()
                    
                    fc_rec = FactCheckRecord(
                        tailored_resume_id=resume_rec.id,
                        status=fc_result.status.value,
                        check_json=fc_result.model_dump()
                    )
                    db.add(fc_rec)
                    
                    job.status = "READY" if fc_result.status.value == "PASS" else ("REVIEW_REQUIRED" if fc_result.status.value == "REVIEW" else "FAILED")
                    run.jobs_tailored += 1
                    db.commit()

                # Polite pacing to respect LLM Token-Per-Minute (TPM) limits across jobs
                import time
                time.sleep(3)
                
            except Exception as e:
                db.rollback()
                logger.error(f"Error tailoring job {job_id_val} ({job_title_val}): {e}")
                import time
                time.sleep(2)

        update_run_status(db, run, "COMPLETED")
    except Exception as e:
        logger.error(f"Pipeline failed: {e}", exc_info=True)
        update_run_status(db, run, "FAILED", str(e))
    finally:
        db.close()
