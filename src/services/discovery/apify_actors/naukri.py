import re
import hashlib
import logging
from typing import List, Dict, Any, Optional
from src.services.discovery.base import RawJob
from src.services.discovery.apify_actors.base import BaseApifyActorSource
from src.schemas.matching import UserProfile

logger = logging.getLogger(__name__)

class NaukriSource(BaseApifyActorSource):
    """
    Adapter for Apify Actor: muhammetakkurtt/naukri-job-scraper
    Queries India & regional tech hub jobs on Naukri.com.
    """
    ACTOR_ID = "muhammetakkurtt/naukri-job-scraper"

    def __init__(self, profile: Optional[UserProfile] = None, token: Optional[str] = None):
        super().__init__(actor_id=self.ACTOR_ID, token=token)
        self.profile = profile

    def build_input(self) -> Dict[str, Any]:
        """Maps candidate profile preferences to Naukri Actor input schema."""
        keyword: str = "software engineer"
        location: str = "India"
        experience: str = "0"

        if self.profile:
            # Map target roles - sanitize slashes, special chars, and strip standalone 'intern'
            clean_roles = []
            for r in (self.profile.target_roles or []):
                cleaned = re.sub(r'[/\\()]+', ' ', r).strip()
                # If title was 'AI/ML Intern', transform to 'AI ML Engineer' or 'AI ML' for clean portal matching
                cleaned = re.sub(r'(?i)\b(intern|internship)\b', '', cleaned).strip()
                if not cleaned:
                    cleaned = "Software Engineer"
                elif cleaned.lower() in ["ai ml", "machine learning", "genai", "deep learning"]:
                    cleaned = f"{cleaned} Engineer"
                if cleaned and cleaned.lower() not in [x.lower() for x in clean_roles]:
                    clean_roles.append(cleaned)

            if clean_roles:
                # Comma-separated query leverages Naukri's multi-designation/skills search capability
                keyword = ", ".join(clean_roles[:3]).lower()

            # Map location
            locs = [l.strip() for l in (self.profile.locations or []) if l.strip().lower() != "remote"]
            if locs:
                location = locs[0].title() if locs[0].islower() else locs[0]

            # Map experience
            exp_yrs = getattr(self.profile, "experience_years", None)
            if exp_yrs is not None:
                if exp_yrs <= 1.0:
                    experience = "0"
                elif exp_yrs <= 3.0:
                    experience = "1"
                elif exp_yrs <= 5.0:
                    experience = "3"
                else:
                    experience = "5"

        payload: Dict[str, Any] = {
            "keyword": keyword,
            "location": location,
            "experience": experience,
            "maxJobs": 50, # Optimized daily volume
            "freshness": "30",
            "fetchDetails": True,
            "jobBoard": "naukri",
            "sortBy": "date"
        }
        return payload

    def normalize_item(self, item: Dict[str, Any]) -> Optional[RawJob]:
        """Converts raw Naukri dataset item into standardized RawJob."""
        # When fetchDetails=True, the item contains nested 'jobDetails'
        jd = item.get("jobDetails") if isinstance(item.get("jobDetails"), dict) else item

        url = jd.get("staticUrl") or item.get("jdURL") or item.get("url") or ""
        if not url:
            return None

        title = jd.get("title") or item.get("title") or "Unknown Title"
        
        # Company name extraction
        company_detail = jd.get("companyDetail") if isinstance(jd.get("companyDetail"), dict) else {}
        company = (
            company_detail.get("name")
            or jd.get("staticCompanyName")
            or item.get("companyName")
            or item.get("company")
            or "Unknown Company"
        )
        
        # Location extraction (can be list of dicts with 'label' or string)
        locs = jd.get("locations") or item.get("location") or ""
        if isinstance(locs, list):
            loc_labels = [l.get("label") for l in locs if isinstance(l, dict) and l.get("label")]
            location_str = ", ".join(loc_labels) if loc_labels else ", ".join(str(x) for x in locs if x and "{" not in str(x))
        else:
            location_str = str(locs).strip()

        # Description
        description = jd.get("description") or item.get("jobDescription") or item.get("description") or ""

        # Work Mode / Remote flag
        is_remote = (
            "remote" in location_str.lower()
            or "wfh" in location_str.lower()
            or "work from home" in location_str.lower()
            or "remote" in title.lower()
            or str(jd.get("wfhType") or "").lower() == "remote"
        )

        item_id = str(jd.get("jobId") or item.get("jobId") or hashlib.md5(url.encode()).hexdigest()[:12])

        return RawJob(
            id=f"naukri:{item_id}",
            title=title,
            company_name=company,
            location=location_str or None,
            description=description,
            url=url,
            remote=is_remote,
            source="Apify_Naukri",
            posted_at=jd.get("createdDate") or item.get("postedAt") or item.get("scrapedAt")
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
                    logger.debug(f"Failed to normalize Naukri record: {e}")
        except Exception as e:
            logger.error(f"Error in NaukriSource.fetch_jobs: {e}")
        return jobs
