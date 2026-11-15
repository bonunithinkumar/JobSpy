import os
import shutil
from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, Request
from sqlalchemy.orm import Session
from src.database.session import get_db
from src.database.models import ResumeTemplate
from pydantic import BaseModel

router = APIRouter(prefix="/api/templates", tags=["Templates"])

class TemplateResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    is_active: bool = True
    is_default: bool = False
    content: Optional[str] = None

    class Config:
        from_attributes = True

class TemplateCreateJSON(BaseModel):
    name: str
    description: Optional[str] = ""
    content: str
    is_default: Optional[bool] = False

class TemplateUpdateJSON(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    content: Optional[str] = None
    is_default: Optional[bool] = None

@router.get("", response_model=List[TemplateResponse])
def list_templates(db: Session = Depends(get_db)):
    templates = db.query(ResumeTemplate).order_by(ResumeTemplate.is_default.desc(), ResumeTemplate.id.desc()).all()
    # Ensure content is loaded if missing in DB but exists on disk
    for t in templates:
        if not t.content and t.filepath and os.path.exists(t.filepath):
            try:
                with open(t.filepath, "r", encoding="utf-8") as f:
                    t.content = f.read()
                db.commit()
            except Exception:
                pass
    return templates

@router.get("/{template_id}", response_model=TemplateResponse)
def get_template(template_id: int, db: Session = Depends(get_db)):
    template = db.query(ResumeTemplate).get(template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    if not template.content and template.filepath and os.path.exists(template.filepath):
        try:
            with open(template.filepath, "r", encoding="utf-8") as f:
                template.content = f.read()
            db.commit()
        except Exception:
            pass
    return template

@router.post("", response_model=TemplateResponse)
def create_template(
    payload: TemplateCreateJSON,
    db: Session = Depends(get_db)
):
    """Creates a new LaTeX template from raw LaTeX source content."""
    os.makedirs("data/templates", exist_ok=True)
    safe_name = "".join(c for c in payload.name if c.isalnum() or c in ("-", "_")).lower() or "template"
    filepath = f"data/templates/{safe_name}.tex"
    counter = 1
    while os.path.exists(filepath):
        filepath = f"data/templates/{safe_name}_{counter}.tex"
        counter += 1

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(payload.content)

    if payload.is_default:
        db.query(ResumeTemplate).update({ResumeTemplate.is_default: False})

    template = ResumeTemplate(
        name=payload.name,
        description=payload.description or "",
        filepath=filepath,
        content=payload.content,
        is_active=True,
        is_default=bool(payload.is_default)
    )
    db.add(template)
    db.commit()
    db.refresh(template)
    return template

@router.post("/upload", response_model=TemplateResponse)
def upload_template(
    name: str = Form(...),
    description: str = Form(""),
    file: UploadFile = File(...),
    is_default: bool = Form(False),
    db: Session = Depends(get_db)
):
    """Uploads a .tex file from disk."""
    if not file.filename.endswith(".tex"):
        raise HTTPException(status_code=400, detail="Only .tex files are supported.")
    
    os.makedirs("data/templates", exist_ok=True)
    filepath = f"data/templates/{file.filename}"
    counter = 1
    base_name, ext = os.path.splitext(file.filename)
    while os.path.exists(filepath):
        filepath = f"data/templates/{base_name}_{counter}{ext}"
        counter += 1
        
    raw_content = file.file.read().decode("utf-8", errors="replace")
    with open(filepath, "w", encoding="utf-8") as buffer:
        buffer.write(raw_content)

    if is_default:
        db.query(ResumeTemplate).update({ResumeTemplate.is_default: False})
        
    template = ResumeTemplate(
        name=name,
        description=description,
        filepath=filepath,
        content=raw_content,
        is_active=True,
        is_default=is_default
    )
    db.add(template)
    db.commit()
    db.refresh(template)
    return template

@router.put("/{template_id}", response_model=TemplateResponse)
def update_template(
    template_id: int,
    payload: TemplateUpdateJSON,
    db: Session = Depends(get_db)
):
    template = db.query(ResumeTemplate).get(template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    if payload.name is not None:
        template.name = payload.name
    if payload.description is not None:
        template.description = payload.description
    if payload.content is not None:
        template.content = payload.content
        if template.filepath:
            os.makedirs(os.path.dirname(template.filepath), exist_ok=True)
            with open(template.filepath, "w", encoding="utf-8") as f:
                f.write(payload.content)
    if payload.is_default is not None:
        if payload.is_default:
            db.query(ResumeTemplate).filter(ResumeTemplate.id != template_id).update({ResumeTemplate.is_default: False})
        template.is_default = payload.is_default

    db.commit()
    db.refresh(template)
    return template

@router.post("/{template_id}/set-default", response_model=TemplateResponse)
def set_default_template(template_id: int, db: Session = Depends(get_db)):
    template = db.query(ResumeTemplate).get(template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    db.query(ResumeTemplate).update({ResumeTemplate.is_default: False})
    template.is_default = True
    template.is_active = True
    db.commit()
    db.refresh(template)
    return template

@router.delete("/{template_id}")
def delete_template(template_id: int, db: Session = Depends(get_db)):
    template = db.query(ResumeTemplate).get(template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
        
    if template.filepath and os.path.exists(template.filepath):
        try:
            os.remove(template.filepath)
        except Exception:
            pass
        
    db.delete(template)
    db.commit()
    
    # If the deleted template was default, make another one default
    remaining = db.query(ResumeTemplate).all()
    if remaining and not any(r.is_default for r in remaining):
        remaining[0].is_default = True
        db.commit()

    return {"status": "deleted"}
