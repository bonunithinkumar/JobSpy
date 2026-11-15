from sqlalchemy.orm import Session
from src.database.models import UserProfile as UserProfileModel
from src.schemas.matching import UserProfile as UserProfileSchema

class ProfileRepository:
    
    @staticmethod
    def get_profile(db: Session) -> UserProfileModel:
        profile = db.query(UserProfileModel).filter(UserProfileModel.id == 1).first()
        if not profile:
            profile = UserProfileModel(id=1)
            db.add(profile)
            db.commit()
            db.refresh(profile)
        return profile
    
    @staticmethod
    def update_profile(db: Session, update_data: UserProfileSchema) -> UserProfileModel:
        profile = ProfileRepository.get_profile(db)
        
        # We don't update projects here since projects are managed in the Project repository
        profile.target_roles = update_data.target_roles
        if hasattr(update_data, "experience_level") and update_data.experience_level is not None:
            profile.experience_level = update_data.experience_level
        profile.experience_years = update_data.experience_years
        profile.locations = update_data.locations
        profile.remote_preference = update_data.remote_preference
        profile.employment_types = update_data.employment_types
        profile.skills = update_data.skills
        profile.education = update_data.education
        profile.certifications = update_data.certifications
        if update_data.min_match_score is not None:
            profile.min_match_score = update_data.min_match_score
        if update_data.tracked_companies is not None:
            profile.tracked_companies = update_data.tracked_companies
        if hasattr(update_data, "enabled_adapters") and update_data.enabled_adapters is not None:
            profile.enabled_adapters = update_data.enabled_adapters
        
        db.commit()
        db.refresh(profile)
        return profile
