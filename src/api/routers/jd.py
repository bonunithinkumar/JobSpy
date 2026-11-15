import os
import tempfile
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from src.schemas.jd import JobAnalysis
from src.services.jd_analyzer import analyze_jd
from src.services.extraction import extract_text_from_file

router = APIRouter(prefix="/api/jd", tags=["Job Description"])

@router.post("/analyze", response_model=JobAnalysis)
async def analyze_jd_endpoint(
    text: str = Form(None),
    file: UploadFile = File(None)
):
    """
    Analyzes a Job Description. Provide either raw `text` OR a `file` (txt/pdf).
    """
    if not text and not file:
        raise HTTPException(status_code=400, detail="Must provide either text or a file.")
        
    jd_text = text
    if file:
        if not file.filename.lower().endswith(('.txt', '.pdf')):
            raise HTTPException(status_code=400, detail="Only .txt and .pdf files are supported")
            
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Empty file")
            
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp:
            tmp.write(content)
            tmp_path = tmp.name
            
        try:
            jd_text = extract_text_from_file(tmp_path)
        finally:
            os.remove(tmp_path)
            
    try:
        analysis = analyze_jd(jd_text)
        return analysis
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"JD Analysis failed: {str(e)}")
