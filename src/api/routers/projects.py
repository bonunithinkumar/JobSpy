import os
import tempfile
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from src.api.dependencies import get_db
from src.schemas.project import ProjectDraft
from src.api.schemas import ProjectResponse
from src.services.project import ProjectService
from src.services.extraction import extract_text_from_file, extract_projects_from_resume

router = APIRouter(prefix="/api/projects", tags=["Projects"])

@router.get("", response_model=List[ProjectResponse])
def list_projects(db: Session = Depends(get_db)):
    return ProjectService.list_projects(db)

@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(project_id: int, db: Session = Depends(get_db)):
    project = ProjectService.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

@router.post("", response_model=ProjectResponse)
def create_project(draft: ProjectDraft, db: Session = Depends(get_db)):
    return ProjectService.create_project(db, draft)

@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(project_id: int, draft: ProjectDraft, db: Session = Depends(get_db)):
    project = ProjectService.update_project(db, project_id, draft)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

@router.delete("/{project_id}", status_code=204)
def delete_project(project_id: int, db: Session = Depends(get_db)):
    success = ProjectService.delete_project(db, project_id)
    if not success:
        raise HTTPException(status_code=404, detail="Project not found")

@router.post("/extract-from-resume", response_model=List[ProjectDraft])
async def extract_from_resume(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(('.txt', '.pdf')):
        raise HTTPException(status_code=400, detail="Only .txt and .pdf files are supported")
        
    try:
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Empty file")
            
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp:
            tmp.write(content)
            tmp_path = tmp.name
            
        try:
            text = extract_text_from_file(tmp_path)
            drafts = extract_projects_from_resume(text)
            return drafts
        finally:
            os.remove(tmp_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
