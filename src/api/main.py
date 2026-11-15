from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.config import ALLOWED_ORIGINS
from src.database.session import init_db

from src.api.routers import profile, projects, jd, jobs, search, templates, debug_tools

def create_app() -> FastAPI:
    # Initialize DB (creates tables if they don't exist)
    init_db()
    
    app = FastAPI(
        title="JobSPY API",
        description="FastAPI Backend for JobSPY Intelligence",
        version="1.0.0"
    )

    # Configure CORS with allowed origins from config/env
    app.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register Routers
    app.include_router(profile.router)
    app.include_router(projects.router)
    app.include_router(jd.router)
    app.include_router(jobs.router)
    app.include_router(search.router)
    app.include_router(templates.router)
    # Debug/manual-testing endpoints (not used by frontend)
    app.include_router(debug_tools.router)

    @app.get("/health", tags=["Health"])
    def health_check():
        return {"status": "ok"}

    return app

app = create_app()
