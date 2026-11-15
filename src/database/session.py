from sqlalchemy import create_engine, text, event
from sqlalchemy.orm import sessionmaker
from src.config import DATABASE_URL
from src.database.models import Base

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False, "timeout": 30.0}
)

@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL;")
    cursor.execute("PRAGMA synchronous=NORMAL;")
    cursor.execute("PRAGMA busy_timeout=30000;")
    cursor.execute("PRAGMA foreign_keys=ON;")
    cursor.close()

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False
)

def init_db():
    Base.metadata.create_all(bind=engine)
    
    # Ensure new columns exist in SQLite for existing databases
    with engine.connect() as conn:
        try:
            res = conn.execute(text("PRAGMA table_info(user_profile)"))
            cols = [row[1] for row in res.fetchall()]
            if "min_match_score" not in cols:
                conn.execute(text("ALTER TABLE user_profile ADD COLUMN min_match_score FLOAT DEFAULT 20.0"))
                conn.commit()
            if "tracked_companies" not in cols:
                conn.execute(text("ALTER TABLE user_profile ADD COLUMN tracked_companies JSON DEFAULT '[]'"))
                conn.commit()
            if "experience_level" not in cols:
                conn.execute(text("ALTER TABLE user_profile ADD COLUMN experience_level VARCHAR DEFAULT 'fresher'"))
                conn.commit()

            # Migrations for resume_templates
            res = conn.execute(text("PRAGMA table_info(resume_templates)"))
            tmpl_cols = [row[1] for row in res.fetchall()]
            if "content" not in tmpl_cols:
                conn.execute(text("ALTER TABLE resume_templates ADD COLUMN content TEXT"))
                conn.commit()
            if "is_default" not in tmpl_cols:
                conn.execute(text("ALTER TABLE resume_templates ADD COLUMN is_default BOOLEAN DEFAULT 0"))
                conn.commit()

            # Migrations for tailored_resumes
            res = conn.execute(text("PRAGMA table_info(tailored_resumes)"))
            tr_cols = [row[1] for row in res.fetchall()]
            if "latex_source" not in tr_cols:
                conn.execute(text("ALTER TABLE tailored_resumes ADD COLUMN latex_source TEXT"))
                conn.commit()
            if "template_id" not in tr_cols:
                conn.execute(text("ALTER TABLE tailored_resumes ADD COLUMN template_id INTEGER"))
                conn.commit()

            # Migrations for jobs
            res = conn.execute(text("PRAGMA table_info(jobs)"))
            job_cols = [row[1] for row in res.fetchall()]
            if "is_shortlisted" not in job_cols:
                conn.execute(text("ALTER TABLE jobs ADD COLUMN is_shortlisted BOOLEAN DEFAULT 0"))
                conn.commit()

            # Migrations for projects
            res = conn.execute(text("PRAGMA table_info(projects)"))
            proj_cols = [row[1] for row in res.fetchall()]
            if "skills" not in proj_cols:
                conn.execute(text("ALTER TABLE projects ADD COLUMN skills JSON DEFAULT '[]'"))
                conn.commit()
            if "suited_roles" not in proj_cols:
                conn.execute(text("ALTER TABLE projects ADD COLUMN suited_roles JSON DEFAULT '[]'"))
                conn.commit()
            if "is_flagship" not in proj_cols:
                conn.execute(text("ALTER TABLE projects ADD COLUMN is_flagship BOOLEAN DEFAULT 0"))
                conn.commit()
        except Exception as e:
            pass
    
    # Seed the single UserProfile to preserve historical CLI hardcoded data
    from src.database.repositories.profile_repository import ProfileRepository
    from src.schemas.matching import UserProfile as UserProfileSchema
    from src.services.discovery.direct_ats import DEFAULT_COMPANIES
    db = SessionLocal()
    try:
        profile = ProfileRepository.get_profile(db)
        if not profile.target_roles:
            default_profile = UserProfileSchema(
                target_roles=["Machine Learning Engineer", "Software Engineer", "Data Scientist"],
                experience_years=2.0, 
                locations=["Remote", "India"],
                remote_preference="remote",
                skills=["Python", "SQL", "FastAPI", "Docker", "Machine Learning", "XGBoost", "Git"],
                tracked_companies=DEFAULT_COMPANIES
            )
            ProfileRepository.update_profile(db, default_profile)
        elif not profile.tracked_companies:
            profile.tracked_companies = DEFAULT_COMPANIES
            db.commit()
            
        # Clean up any stale/zombie search runs left from a previous crash/restart
        # Sync and register templates from disk
        from src.database.models import SearchRun, ResumeTemplate
        import os
        import glob

        template_files = glob.glob("data/templates/*.tex")
        for tf in template_files:
            base_name = os.path.splitext(os.path.basename(tf))[0]
            existing = db.query(ResumeTemplate).filter((ResumeTemplate.name == base_name) | (ResumeTemplate.filepath == tf)).first()
            content = ""
            try:
                with open(tf, "r", encoding="utf-8") as f:
                    content = f.read()
            except Exception:
                pass

            if not existing:
                new_t = ResumeTemplate(
                    name=base_name,
                    description=f"{base_name.replace('_', ' ').title()} LaTeX Resume Template",
                    filepath=tf,
                    content=content,
                    is_default=False
                )
                db.add(new_t)
            elif not existing.content and content:
                existing.content = content

        db.commit()

        templates = db.query(ResumeTemplate).all()
        if templates and not any(t.is_default for t in templates):
            templates[0].is_default = True
            db.commit()
            
        stale_runs = db.query(SearchRun).filter(SearchRun.status.notin_(["COMPLETED", "FAILED"])).all()
        for r in stale_runs:
            r.status = "FAILED"
            r.error_log = (r.error_log or "") + "\nMarked as FAILED due to server restart."
        if stale_runs:
            db.commit()

        # Ensure all existing projects have tags enriched
        try:
            from src.services.project_tagger import enrich_all_existing_projects
            enrich_all_existing_projects(db)
        except Exception as e:
            pass
    finally:
        db.close()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
