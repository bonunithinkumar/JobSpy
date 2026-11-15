import pytest
from pydantic import ValidationError
from src.schemas.project import ProjectDraft
from src.services.project import ProjectService
from src.database.session import Base
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSessionLocal()
    yield db
    db.close()

def test_create_valid_project(db_session):
    draft = ProjectDraft(
        name="Test Project",
        problem_statement="Problem",
        solution="Solution",
        tech_stack=["Python"],
        procedure="Step 1",
        results="Success"
    )
    project = ProjectService.create_project(db_session, draft)
    assert project.id is not None
    assert project.name == "Test Project"

def test_missing_required_fields():
    with pytest.raises(ValidationError):
        ProjectDraft(
            name="Test Project",
            problem_statement="Problem"
            # Missing other 4 required fields
        )

def test_crud_operations(db_session):
    draft = ProjectDraft(
        name="Test Project",
        problem_statement="Problem",
        solution="Solution",
        tech_stack=["Python"],
        procedure="Step 1",
        results="Success"
    )
    
    # Create
    project = ProjectService.create_project(db_session, draft)
    project_id = project.id
    
    # Read
    fetched = ProjectService.get_project(db_session, project_id)
    assert fetched.name == "Test Project"
    
    # Update
    draft.name = "Updated Project"
    updated = ProjectService.update_project(db_session, project_id, draft)
    assert updated.name == "Updated Project"
    
    # List
    projects = ProjectService.list_projects(db_session)
    assert len(projects) == 1
    
    # Delete
    success = ProjectService.delete_project(db_session, project_id)
    assert success is True
    assert ProjectService.get_project(db_session, project_id) is None
