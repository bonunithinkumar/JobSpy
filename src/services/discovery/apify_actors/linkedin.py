import re
import hashlib
import logging
from typing import List, Dict, Any, Optional
from src.services.discovery.base import RawJob
from src.services.discovery.apify_actors.base import BaseApifyActorSource
from src.schemas.matching import UserProfile

logger = logging.getLogger(__name__)

class LinkedInSource(BaseApifyActorSource):
    """
    Adapter for Apify Actor: bebity/linkedin-jobs-scraper
    Queries global & regional public job listings from LinkedIn without login.
    """
    ACTOR_ID = "bebity/linkedin-jobs-scraper"

    def __init__(self, profile: Optional[UserProfile] = None, token: Optional[str] = None):
        super().__init__(actor_id=self.ACTOR_ID, token=token)
        self.profile = profile

    def build_input(self) -> Dict[str, Any]:
        """Maps candidate profile preferences to LinkedIn Actor input schema."""
        titles: List[str] = []
        locations: List[str] = []

        if self.profile:
            # Map target roles - sanitize slashes and skip generic standalone 'intern'
            for r in (self.profile.target_roles or []):
                clean = re.sub(r'[/\\()]+', ' ', r).strip()
                if clean and clean.lower() != "intern" and clean.lower() not in [t.lower() for t in titles]:
                    titles.append(clean)

            # Target locations
            for l in (self.profile.locations or []):
                clean = l.strip()
                if clean and clean.lower() != "remote" and clean not in locations:
                    locations.append(clean.title() if clean.islower() else clean)

        if not titles:
            titles = ["Software Engineer", "Backend Developer"]
        if not locations:
            locations = ["India"]

        # Map experience levels (1=Internship, 2=Entry level, 3=Associate, 4=Mid-Senior, 5=Director, 6=Executive)
        exp_tier = getattr(self.profile, "experience_level", "fresher") if self.profile else "fresher"
        exp_years = getattr(self.profile, "experience_years", 0.0) if self.profile else 0.0
        
        if exp_tier in ["internship", "fresher"] or exp_years <= 1.0:
            experience_levels = ["1", "2"]
        elif exp_tier == "mid" or exp_years <= 5.0:
            experience_levels = ["2", "3", "4"]
        else:
            experience_levels = ["4", "5", "6"]

        target_titles = titles[:4]
        calculated_per_url = max(8, 50 // len(target_titles)) if target_titles else 12

        payload: Dict[str, Any] = {
            "titles": target_titles,
            "locations": locations[:3],
            "experienceLevels": experience_levels,
            "rows": 50,
            "publishedAt": "r604800", # Past week
            "companyProfile": False,
            "enrichCompany": False,
            "easyApply": False,
            "under10Applicants": False,
            "maxRowsPerUrl": calculated_per_url
        }
        return payload

    def normalize_item(self, item: Dict[str, Any]) -> Optional[RawJob]:
        """Converts raw LinkedIn dataset item into standardized RawJob."""
        url = item.get("jobUrl") or item.get("url") or item.get("link") or ""
        if not url:
            return None

        title = item.get("title") or item.get("jobTitle") or "Unknown Title"
        company = item.get("companyName") or item.get("company") or "Unknown Company"
        
        # Location
        location_val = item.get("location") or ""
        location_str = str(location_val).strip()

        # Description
        description = item.get("description") or item.get("jobDescription") or item.get("descriptionText") or ""

        # Workplace / Remote status
        work_type = str(item.get("workType") or item.get("workplace") or "").lower()
        is_remote = (
            work_type == "remote"
            or "remote" in location_str.lower()
            or "remote" in title.lower()
        )

        item_id = str(item.get("id") or item.get("jobId") or hashlib.md5(url.encode()).hexdigest()[:12])

        return RawJob(
            id=f"linkedin:{item_id}",
            title=title,
            company_name=company,
            location=location_str or None,
            description=description,
            url=url,
            remote=is_remote,
            source="Apify_LinkedIn",
            posted_at=item.get("publishedAt") or item.get("postedTime") or item.get("postedAt")
        )

    def fetch_jobs(self) -> List[RawJob]:
        """Executes the actor and returns normalized RawJobs."""
        jobs: List[RawJob] = []
        try:
            payload = self.build_input()
            raw_items = self.run_actor_and_fetch_items(payload, timeout_secs=90)
            for it in raw_items:
                try:
                    job = self.normalize_item(it)
                    if job:
                        jobs.append(job)
                except Exception as e:
                    logger.debug(f"Failed to normalize LinkedIn record: {e}")
        except Exception as e:
            logger.error(f"Error in LinkedInSource.fetch_jobs: {e}")
        return jobs
