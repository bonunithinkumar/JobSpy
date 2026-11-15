from typing import List, Optional
from sqlalchemy.orm import Session
from src.database.models import Project
from src.schemas.project import ProjectDraft

class ProjectService:
    @staticmethod
    def create_project(db: Session, draft: ProjectDraft) -> Project:
        project = Project(**draft.model_dump())
        db.add(project)
        db.commit()
        db.refresh(project)
        
        # One-time LLM tagging if tags are not provided
        from src.services.project_tagger import enrich_project_record
        enrich_project_record(project, db, force=False)
        return project

    @staticmethod
    def get_project(db: Session, project_id: int) -> Optional[Project]:
        return db.query(Project).filter(Project.id == project_id).first()

    @staticmethod
    def list_projects(db: Session) -> List[Project]:
        return db.query(Project).all()

    @staticmethod
    def update_project(db: Session, project_id: int, draft: ProjectDraft) -> Optional[Project]:
        project = db.query(Project).filter(Project.id == project_id).first()
        if not project:
            return None
        
        for key, value in draft.model_dump().items():
            setattr(project, key, value)
            
        db.commit()
        db.refresh(project)

        # Re-evaluate tags on edit
        from src.services.project_tagger import enrich_project_record
        enrich_project_record(project, db, force=True)
        return project

    @staticmethod
    def delete_project(db: Session, project_id: int) -> bool:
        project = db.query(Project).filter(Project.id == project_id).first()
        if not project:
            return False
        
        db.delete(project)
        db.commit()
        return True
