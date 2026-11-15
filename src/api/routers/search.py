from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException
from sqlalchemy.orm import Session
from src.database.session import get_db
from src.database.models import SearchRun
from pydantic import BaseModel

router = APIRouter(prefix="/api/search", tags=["Search"])

class StartSearchRequest(BaseModel):
    template_id: Optional[int] = None
    
class SearchRunResponse(BaseModel):
    id: int
    status: str
    jobs_discovered: int
    jobs_analyzed: int
    jobs_matched: int
    jobs_tailored: int
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_log: Optional[str] = None
    
    class Config:
        from_attributes = True

@router.post("/start", response_model=SearchRunResponse)
def start_search(
    req: StartSearchRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    # Check if an active search exists
    active = db.query(SearchRun).filter(SearchRun.status.notin_(["COMPLETED", "FAILED"])).first()
    if active:
        # If the active run has been hanging for more than 10 minutes, auto-expire it
        time_elapsed = datetime.utcnow() - (active.started_at or datetime.utcnow())
        if time_elapsed > timedelta(minutes=10):
            active.status = "FAILED"
            active.error_log = (active.error_log or "") + "\nRun timed out after 10 minutes."
            db.commit()
        else:
            raise HTTPException(status_code=400, detail="A search is already in progress.")
        
    run = SearchRun(
        status="STARTING",
        template_id=req.template_id,
        started_at=datetime.utcnow()
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    
    # Run the pipeline in the background
    from src.services.pipeline.pipeline import run_pipeline
    background_tasks.add_task(run_pipeline, run.id)
    
    return run

@router.post("/runs/reset")
def reset_runs(db: Session = Depends(get_db)):
    """Cancels/fails any active search runs immediately."""
    active_runs = db.query(SearchRun).filter(SearchRun.status.notin_(["COMPLETED", "FAILED"])).all()
    for r in active_runs:
        r.status = "FAILED"
        r.completed_at = datetime.utcnow()
        r.error_log = (r.error_log or "") + "\nManually cancelled/reset by user."
    db.commit()
    return {"message": f"Successfully reset {len(active_runs)} active run(s).", "count": len(active_runs)}

@router.get("/runs/latest", response_model=SearchRunResponse)
def get_latest_run(db: Session = Depends(get_db)):
    run = db.query(SearchRun).order_by(SearchRun.id.desc()).first()
    if not run:
        raise HTTPException(status_code=404, detail="No search runs found")
    return run

@router.get("/runs/{run_id}", response_model=SearchRunResponse)
def get_run(run_id: int, db: Session = Depends(get_db)):
    run = db.query(SearchRun).get(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return run

