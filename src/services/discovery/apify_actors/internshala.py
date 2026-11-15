import re
import hashlib
import logging
from typing import List, Dict, Any, Optional
from src.services.discovery.base import RawJob
from src.services.discovery.apify_actors.base import BaseApifyActorSource
from src.schemas.matching import UserProfile

logger = logging.getLogger(__name__)

class InternshalaSource(BaseApifyActorSource):
    """
    Adapter for Apify Actor: themineworks/internshala-jobs-scraper
    Queries internship & fresher roles from Internshala.
    """
    ACTOR_ID = "themineworks/internshala-jobs-scraper"

    def __init__(self, profile: Optional[UserProfile] = None, token: Optional[str] = None):
        super().__init__(actor_id=self.ACTOR_ID, token=token)
        self.profile = profile

    def build_input(self) -> Dict[str, Any]:
        """Maps candidate profile preferences to Internshala Actor input schema."""
        search_keywords: List[str] = []
        employment_type: str = "internship"
        wfh_only: bool = False

        if self.profile:
            # Map target roles - sanitize slashes and extract clean skill/domain keywords
            for r in (self.profile.target_roles or []):
                cleaned = re.sub(r'[/\\()]+', ' ', r).strip()
                cleaned = re.sub(r'(?i)\b(intern|internship)\b', '', cleaned).strip()
                if not cleaned:
                    continue
                # Normalize AI/ML acronyms to standard searchable terms on Internshala
                if cleaned.lower() in ["ai ml", "ai", "artificial intelligence"]:
                    kw = "Artificial Intelligence"
                elif "machine learning" in cleaned.lower():
                    kw = "Machine Learning"
                elif "python" in cleaned.lower():
                    kw = "Python"
                elif "generative ai" in cleaned.lower() or "genai" in cleaned.lower():
                    kw = "Artificial Intelligence"
                else:
                    kw = cleaned

                if kw and kw.lower() not in [k.lower() for k in search_keywords]:
                    search_keywords.append(kw)

            # If candidate has > 1 year experience, check for fresher jobs instead of internships
            exp_yrs = getattr(self.profile, "experience_years", None)
            if exp_yrs is not None and exp_yrs > 1.0:
                employment_type = "job"
            else:
                employment_type = "internship"

            # Remote preference: If candidate prefers remote, prioritize work from home
            rem = (self.profile.remote_preference or "").lower()
            wfh_only = (rem == "remote")

        if not search_keywords:
            search_keywords = ["Software Development", "Python", "Machine Learning", "Backend Development"]

        payload: Dict[str, Any] = {
            "searchKeywords": search_keywords[:4],
            "employmentType": employment_type,
            "workFromHome": wfh_only,
            "partTime": False,
            "maxResults": 30, # Optimized daily volume
            "includeDescription": True
        }
        return payload

    def normalize_item(self, item: Dict[str, Any]) -> Optional[RawJob]:
        """Converts raw Internshala dataset item into standardized RawJob."""
        raw_title = item.get("title")
        company = item.get("company") or item.get("companyName")
        if not raw_title or not company:
            return None

        # On Internshala, every listing is an internship. Ensure title reflects this if not already mentioned.
        title_clean = str(raw_title).strip()
        if "intern" not in title_clean.lower():
            title = f"{title_clean} Intern"
        else:
            title = title_clean

        # Resolve URL: actor returns apply_url or listing_id
        url = (
            item.get("apply_url")
            or (f"https://internshala.com/internship/detail/{item['listing_id']}" if item.get("listing_id") else None)
            or item.get("url")
            or item.get("link")
            or ""
        )
        if not url:
            return None

        # Location can be string or list. Internshala is exclusively an India-based platform.
        loc_val = item.get("location") or ""
        if isinstance(loc_val, list):
            location_str = ", ".join(str(x) for x in loc_val if x)
        else:
            location_str = str(loc_val).strip()

        if location_str:
            if "india" not in location_str.lower():
                location_str = f"{location_str}, India"
        else:
            location_str = "India"

        # Work from home / Remote flag
        is_remote = bool(
            item.get("work_from_home")
            or "work from home" in location_str.lower()
            or "remote" in location_str.lower()
            or "remote" in title.lower()
        )

        # Description
        description = item.get("description") or ""
        if item.get("skills"):
            skills_txt = ", ".join(item.get("skills"))
            description = f"{description}\n\nRequired Skills: {skills_txt}".strip()

        item_id = str(item.get("listing_id") or hashlib.md5(url.encode()).hexdigest()[:12])

        return RawJob(
            id=f"internshala:{item_id}",
            title=title,
            company_name=company,
            location=location_str or None,
            description=description,
            url=url,
            remote=is_remote,
            source="Apify_Internshala",
            posted_at=item.get("posted_text") or item.get("postedDate") or item.get("startDate")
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
                    logger.debug(f"Failed to normalize Internshala record: {e}")
        except Exception as e:
            logger.error(f"Error in InternshalaSource.fetch_jobs: {e}")
        return jobs
