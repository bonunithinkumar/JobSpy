from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from src.api.dependencies import get_db
from src.schemas.matching import UserProfile
from src.database.repositories.profile_repository import ProfileRepository
from src.services.profile_builder import build_user_profile

router = APIRouter(prefix="/api/profile", tags=["Profile"])

@router.get("", response_model=UserProfile)
def get_profile(db: Session = Depends(get_db)):
    """
    Returns the current UserProfile.
    """
    return build_user_profile(db)

@router.put("", response_model=UserProfile)
def update_profile(profile_data: UserProfile, db: Session = Depends(get_db)):
    """
    Updates the UserProfile.
    """
    ProfileRepository.update_profile(db, profile_data)
    # Re-build and return the full profile (includes projects from DB)
    return build_user_profile(db)

@router.patch("", response_model=UserProfile)
def patch_profile(profile_data: UserProfile, db: Session = Depends(get_db)):
    """
    Updates the UserProfile via PATCH.
    """
    return update_profile(profile_data, db)

