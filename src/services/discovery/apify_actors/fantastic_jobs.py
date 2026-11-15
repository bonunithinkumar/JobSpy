import re
import hashlib
import logging
from typing import List, Dict, Any, Optional
from src.services.discovery.base import RawJob
from src.services.discovery.apify_actors.base import BaseApifyActorSource
from src.schemas.matching import UserProfile

logger = logging.getLogger(__name__)

class FantasticJobsSource(BaseApifyActorSource):
    """
    Adapter for Apify Actor: fantastic-jobs/career-site-job-listing-api
    Queries direct company career sites indexed across multiple ATS systems.
    """
    ACTOR_ID = "fantastic-jobs/career-site-job-listing-api"

    def __init__(self, profile: Optional[UserProfile] = None, token: Optional[str] = None):
        super().__init__(actor_id=self.ACTOR_ID, token=token)
        self.profile = profile

    def build_input(self) -> Dict[str, Any]:
        """Maps candidate profile preferences to Fantastic Jobs input schema."""
        title_search: List[str] = []
        location_search: List[str] = []

        if self.profile:
            # Map target roles - sanitize slashes and skip generic standalone 'intern'
            for role in (self.profile.target_roles or []):
                r_clean = re.sub(r'[/\\()]+', ' ', role).strip()
                if r_clean and r_clean.lower() != "intern" and r_clean.lower() not in [t.lower() for t in title_search]:
                    title_search.append(r_clean)

            # Map target locations
            for loc in (self.profile.locations or []):
                l_clean = loc.strip()
                if l_clean and l_clean.lower() != "remote" and l_clean.lower() not in [x.lower() for x in location_search]:
                    location_search.append(l_clean.title() if l_clean.islower() else l_clean)

        if not title_search:
            title_search = ["Software Engineer", "Backend Developer"]

        payload: Dict[str, Any] = {
            "titleSearch": title_search[:5],
            "maxJobs": 30, # Optimized daily volume
            "timeRange": "7d"
        }
        if location_search:
            payload["locationSearch"] = location_search[:3]

        return payload

    def normalize_item(self, item: Dict[str, Any]) -> Optional[RawJob]:
        """Converts raw Fantastic Jobs dataset item into standardized RawJob."""
        url = item.get("url") or item.get("jobUrl") or item.get("link") or ""
        if not url:
            return None

        title = item.get("title") or item.get("jobTitle") or "Unknown Title"
        company = item.get("organization") or item.get("companyName") or item.get("company") or "Unknown Company"
        
        # Robust Location Parsing: Never allow stringified dicts like {'@type': 'Place'}
        location_str = ""
        if item.get("locations_derived") and isinstance(item.get("locations_derived"), list):
            location_str = ", ".join(str(x) for x in item["locations_derived"] if x)
        elif item.get("cities_derived") and isinstance(item.get("cities_derived"), list):
            city = item["cities_derived"][0] if item["cities_derived"] else ""
            country = item.get("countries_derived", [""])[0] if item.get("countries_derived") else ""
            location_str = f"{city}, {country}".strip(", ")
        elif item.get("locations") and isinstance(item.get("locations"), list):
            parts = []
            for loc_obj in item["locations"]:
                if isinstance(loc_obj, dict):
                    addr = loc_obj.get("address", {})
                    if isinstance(addr, dict):
                        city = addr.get("addressLocality")
                        country = addr.get("addressCountry")
                        if city and country:
                            parts.append(f"{city}, {country}")
                        elif city:
                            parts.append(str(city))
                        elif country:
                            parts.append(str(country))
                    elif loc_obj.get("name"):
                        parts.append(str(loc_obj["name"]))
                elif isinstance(loc_obj, str) and "{" not in loc_obj:
                    parts.append(loc_obj)
            location_str = ", ".join(parts)
        elif item.get("location") and isinstance(item.get("location"), str) and "{" not in item.get("location"):
            location_str = item.get("location")

        # Work arrangement / Remote flag
        arr = str(item.get("ai_work_arrangement") or item.get("aiWorkArrangement") or "").lower()
        is_remote = (
            bool(item.get("isRemote"))
            or arr == "remote"
            or "remote" in location_str.lower()
            or "remote" in title.lower()
        )

        # Description
        description = item.get("description_text") or item.get("descriptionText") or item.get("description") or item.get("ai_core_responsibilities") or ""

        # Deterministic Stable ID
        item_id = str(item.get("id") or item.get("jobId") or hashlib.md5(url.encode()).hexdigest()[:12])

        return RawJob(
            id=f"fantastic:{item_id}",
            title=title,
            company_name=company,
            location=location_str or None,
            description=description,
            url=url,
            remote=is_remote,
            source="Apify_FantasticJobs",
            posted_at=item.get("date_posted") or item.get("postedDate") or item.get("createdAt") or item.get("datePosted")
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
                    logger.debug(f"Failed to normalize Fantastic Jobs record: {e}")
        except Exception as e:
            logger.error(f"Error in FantasticJobsSource.fetch_jobs: {e}")
        return jobs
