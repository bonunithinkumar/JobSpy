from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, JSON, DateTime, Float, Boolean, ForeignKey
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class UserProfile(Base):
    """
    Singleton factual profile for the user. ID should always be 1.
    """
    __tablename__ = "user_profile"

    id = Column(Integer, primary_key=True, default=1)
    target_roles = Column(JSON, default=list) # List[str]
    experience_level = Column(String, default="fresher", nullable=True) # internship | fresher | mid | high
    experience_years = Column(Float, nullable=True)
    locations = Column(JSON, default=list) # List[str]
    remote_preference = Column(String, nullable=True)
    employment_types = Column(JSON, default=list) # List[str]
    skills = Column(JSON, default=list) # List[str]
    education = Column(JSON, default=list) # List[str]
    certifications = Column(JSON, default=list) # List[str]
    min_match_score = Column(Float, default=20.0, nullable=True)
    tracked_companies = Column(JSON, default=list) # List[Dict[str, str]]
    enabled_adapters = Column(JSON, default=list) # List[str], e.g. ['direct_ats', 'apify_naukri']

class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    problem_statement = Column(Text, nullable=False)
    solution = Column(Text, nullable=False)
    tech_stack = Column(JSON, nullable=False)  # List[str]
    procedure = Column(Text, nullable=False)
    results = Column(Text, nullable=False)
    
    # Optional fields
    description = Column(Text, nullable=True)
    role = Column(String, nullable=True)
    architecture = Column(Text, nullable=True)
    dataset = Column(String, nullable=True)
    algorithms = Column(JSON, nullable=True)  # List[str]
    metrics = Column(JSON, nullable=True)  # List[str]
    challenges = Column(Text, nullable=True)
    deployment = Column(String, nullable=True)
    links = Column(JSON, nullable=True)  # List[str]
    keywords = Column(JSON, nullable=True)  # List[str]
    domain = Column(String, nullable=True)
    skills = Column(JSON, default=list)  # List[str]
    suited_roles = Column(JSON, default=list)  # List[str]
    is_flagship = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class ResumeTemplate(Base):
    __tablename__ = "resume_templates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    filepath = Column(String, nullable=False)
    content = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    is_default = Column(Boolean, default=False)

class SearchRun(Base):
    """
    Tracks the progress and results of a pipeline execution.
    """
    __tablename__ = "search_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    status = Column(String, default="STARTING") # STARTING, DISCOVERING, ANALYZING, MATCHING, RANKING, TAILORING, COMPLETED, FAILED
    
    # Progress metrics
    jobs_discovered = Column(Integer, default=0)
    jobs_analyzed = Column(Integer, default=0)
    jobs_matched = Column(Integer, default=0)
    jobs_tailored = Column(Integer, default=0)
    
    # Optional parameters used
    preferences_json = Column(JSON, nullable=True)
    template_id = Column(Integer, ForeignKey("resume_templates.id", ondelete="SET NULL"), nullable=True)
    
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    error_log = Column(Text, nullable=True)

class Job(Base):
    """
    Core representation of a job opportunity.
    status: internal JobSPY processing state (e.g., NEW, ANALYZED, TAILORED, READY)
    """
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    company = Column(String, nullable=True)
    title = Column(String, nullable=True)
    location = Column(String, nullable=True)
    source = Column(String, nullable=True)
    source_job_id = Column(String, nullable=True)
    application_url = Column(String, nullable=True)
    
    complete_jd = Column(Text, nullable=False) # The original, unadulterated JD text
    
    date_discovered = Column(DateTime, default=datetime.utcnow)
    date_posted = Column(DateTime, nullable=True)
    remote_status = Column(String, nullable=True)
    
    status = Column(String, default="NEW") 
    match_score = Column(Float, nullable=True) # Extracted for easy sorting
    
    is_shortlisted = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships (cascade deletes to clean up associated records)
    analysis = relationship("JobAnalysisRecord", back_populates="job", uselist=False, cascade="all, delete-orphan")
    match_result = relationship("MatchResultRecord", back_populates="job", uselist=False, cascade="all, delete-orphan")
    project_selection = relationship("ProjectSelectionRecord", back_populates="job", uselist=False, cascade="all, delete-orphan")
    tailored_resumes = relationship("TailoredResumeRecord", back_populates="job", cascade="all, delete-orphan")
    application = relationship("Application", back_populates="job", uselist=False, cascade="all, delete-orphan")
    daily_shortlist_entry = relationship("DailyShortlist", back_populates="job", uselist=False, cascade="all, delete-orphan")

class JobAnalysisRecord(Base):
    __tablename__ = "job_analyses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), unique=True)
    analysis_json = Column(JSON, nullable=False) # Dump of JobAnalysis Pydantic model

    job = relationship("Job", back_populates="analysis")

class MatchResultRecord(Base):
    __tablename__ = "match_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), unique=True)
    score = Column(Float, nullable=False)
    match_json = Column(JSON, nullable=False) # Dump of MatchResult Pydantic model

    job = relationship("Job", back_populates="match_result")

class ProjectSelectionRecord(Base):
    __tablename__ = "project_selections"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), unique=True)
    selection_json = Column(JSON, nullable=False) # Dump of List[ProjectRelevanceResult]

    job = relationship("Job", back_populates="project_selection")

class TailoredResumeRecord(Base):
    __tablename__ = "tailored_resumes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"))
    template_id = Column(Integer, ForeignKey("resume_templates.id", ondelete="SET NULL"), nullable=True)
    
    latex_source = Column(Text, nullable=True)
    resume_json = Column(JSON, nullable=True, default=dict) # Dump of TailoredResumeContent / metadata
    ats_json = Column(JSON, nullable=True, default=dict) # Dump of ATSOptimizationResult
    
    # Placeholders for compiled files
    pdf_path = Column(String, nullable=True)
    tex_path = Column(String, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)

    job = relationship("Job", back_populates="tailored_resumes")
    template = relationship("ResumeTemplate", foreign_keys=[template_id])
    fact_check = relationship("FactCheckRecord", back_populates="tailored_resume", uselist=False, cascade="all, delete-orphan")

class FactCheckRecord(Base):
    __tablename__ = "fact_checks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tailored_resume_id = Column(Integer, ForeignKey("tailored_resumes.id", ondelete="CASCADE"), unique=True)
    
    status = Column(String, nullable=False) # PASS, REVIEW, FAIL
    check_json = Column(JSON, nullable=False) # Dump of FactCheckResult
    
    created_at = Column(DateTime, default=datetime.utcnow)

    tailored_resume = relationship("TailoredResumeRecord", back_populates="fact_check")

class Application(Base):
    """
    Tracks the real-world application state.
    status: NOT_APPLIED, APPLIED, ASSESSMENT, INTERVIEW, REJECTED, OFFER
    """
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), unique=True)
    
    status = Column(String, default="NOT_APPLIED")
    applied_at = Column(DateTime, nullable=True)
    notes = Column(Text, nullable=True)
    
    # If a specific tailored resume was used, link it here
    resume_used_id = Column(Integer, ForeignKey("tailored_resumes.id", ondelete="SET NULL"), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    job = relationship("Job", back_populates="application")

class DailyShortlist(Base):
    """
    Tracks high-priority curated jobs selected for the candidate daily shortlist.
    """
    __tablename__ = "daily_shortlist"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), unique=True)
    added_at = Column(DateTime, default=datetime.utcnow)
    notes = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)

    job = relationship("Job", back_populates="daily_shortlist_entry")
