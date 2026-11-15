import re
from typing import List, Dict, Any, Optional
from urllib.parse import urlparse, urlencode, parse_qsl, urlunparse
import httpx
from sqlalchemy.orm import Session

from src.database.repositories.job_repository import JobRepository
from src.database.models import Job
from src.schemas.matching import UserProfile
from src.services.discovery.direct_ats import DirectATSSource
import logging

logger = logging.getLogger(__name__)

from src.services.matching.normalization import (
    COUNTRY_REGIONS,
    COUNTRY_ALIASES,
    CITY_SYNONYMS,
    REMOTE_ALIASES,
    resolve_country_from_target,
    resolve_job_location_country,
    is_senior_title
)

AMBIGUOUS_LOCATIONS = {
    "", "n/a", "na", "null", "none", "not specified", "unspecified",
    "multiple locations", "various", "worldwide", "global", "anywhere"
}

def clean_url(url: str) -> str:
    """Removes common tracking parameters from a URL."""
    if not url:
        return url
    parsed = urlparse(url)
    qs = parse_qsl(parsed.query)
    
    # Keep only params that are not tracking related
    tracking_params = {'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content', 'gh_src'}
    clean_qs = [(k, v) for k, v in qs if k.lower() not in tracking_params]
    
    clean_query = urlencode(clean_qs)
    return urlunparse((parsed.scheme, parsed.netloc, parsed.path, parsed.params, clean_query, parsed.fragment))

def is_role_match(title: str, target_roles: List[str], candidate_exp: Optional[float] = None) -> bool:
    """Intelligently matches job titles to target roles using word boundaries and tech synonyms."""
    if not title:
        return False

    title_lower = title.lower().strip()

    # Profile-driven Seniority Tier Filtering:
    # If candidate has <= 2 years of experience and does not target senior roles,
    # reject titles containing Senior, Staff, Principal, Director, Lead, VP, or Level 2+.
    user_wants_senior = any(
        any(re.search(rf'\b{re.escape(k)}\b', r.lower()) for k in ["senior", "sr", "sr.", "staff", "principal", "director", "lead", "head", "vp", "architect"])
        for r in (target_roles or [])
    )
    if candidate_exp is not None and candidate_exp <= 2.0 and not user_wants_senior:
        if is_senior_title(title):
            return False

    if not target_roles:
        return True

    # Semantic Role Synonym Clusters (eliminates exact-string brittleness)
    SEMANTIC_ROLE_CLUSTERS = [
        (
            ["ai", "machine learning", "ml", "ai engineer", "ai developer", "artificial intelligence", "genai", "generative ai", "llm", "deep learning", "nlp", "computer vision"],
            r'\b(machine\s+learning|ml\b|ai\s+engineer|ai\s+developer|artificial\s+intelligence|deep\s+learning|generative\s+ai|genai|llm|llms|nlp|computer\s+vision|applied\s+ai)\b'
        ),
        (
            ["software engineer", "swe", "sde", "software developer", "full stack", "fullstack", "full stack engineer", "full stack developer", "application engineer"],
            r'\b(software\s+(?:engineer|developer|development\s+engineer)|swe\b|sde\b|full\s*stack(?:\s+(?:developer|engineer))?|application\s+engineer)\b'
        ),
        (
            ["backend", "backend developer", "backend engineer", "back-end", "systems engineer", "api engineer", "python developer", "python engineer"],
            r'\b(backend|back-end|systems\s+engineer|api\s+(?:engineer|developer)|server\s+engineer|python\s+(?:engineer|developer)|cloud\s+(?:backend|engineer))\b'
        ),
        (
            ["python", "python developer"],
            r'\bpython\b'
        ),
        (
            ["data scientist", "data science", "applied scientist", "decision scientist", "research scientist", "statistician"],
            r'\b(data\s+scientist|data\s+science|applied\s+scientist|decision\s+scientist|research\s+scientist|statistician)\b'
        ),
        (
            ["data analyst", "business analyst", "data analytics", "bi developer", "bi analyst", "business intelligence", "analytics engineer", "reporting analyst", "product analyst"],
            r'\b(data\s+analyst|business\s+analyst|data\s+analytics|bi\s+developer|bi\s+analyst|business\s+intelligence|analytics\s+engineer|reporting\s+analyst|product\s+analyst)\b'
        ),
        (
            ["data engineer", "data engineering", "big data", "etl developer", "data platform", "database engineer", "sql developer"],
            r'\b(data\s+engineer|data\s+engineering|big\s+data|etl\s+developer|data\s+platform|database\s+engineer|sql\s+developer)\b'
        ),
        (
            ["devops", "cloud engineer", "cloud architect", "sre", "site reliability engineer", "platform engineer", "infrastructure engineer", "sysadmin", "systems administrator"],
            r'\b(devops|cloud\s+engineer|cloud\s+architect|sre\b|site\s+reliability|platform\s+engineer|infrastructure\s+engineer|sysadmin|systems\s+admin(?:istrator)?)\b'
        ),
        (
            ["frontend", "front-end", "frontend developer", "frontend engineer", "react developer", "ui engineer", "web developer"],
            r'\b(frontend|front-end|ui\s+engineer|react\s+developer|web\s+developer)\b'
        ),
        (
            ["mobile developer", "mobile engineer", "android developer", "android engineer", "ios developer", "ios engineer", "flutter developer", "react native developer"],
            r'\b(mobile\s+(?:developer|engineer)|android\s+(?:developer|engineer)|ios\s+(?:developer|engineer)|flutter(?:\s+developer)?|react\s+native(?:\s+developer)?)\b'
        ),
        (
            ["qa engineer", "qa analyst", "sdet", "test engineer", "automation engineer", "software test engineer", "quality assurance"],
            r'\b(qa\s+engineer|qa\s+analyst|sdet\b|test\s+engineer|automation\s+engineer|software\s+test|quality\s+assurance)\b'
        ),
        (
            ["cybersecurity", "security engineer", "information security", "appsec", "infosec", "soc analyst", "security analyst"],
            r'\b(cybersecurity|security\s+engineer|information\s+security|appsec\b|infosec\b|soc\s+analyst|security\s+analyst)\b'
        ),
        (
            ["product manager", "technical product manager", "associate product manager", "apm", "solutions engineer", "solutions architect", "technical support engineer"],
            r'\b(product\s+manager|technical\s+product\s+manager|associate\s+product\s+manager|apm\b|solutions\s+engineer|solutions\s+architect|technical\s+support\s+engineer)\b'
        ),
        (
            ["intern", "internship", "trainee", "apprentice", "co-op"],
            r'\b(intern|internship|interns|co-op|apprentice|trainee|early\s+career|graduate\s+engineer\s+trainee|get\b)\b'
        )
    ]

    for role in target_roles:
        r = role.lower().strip()
        if not r:
            continue

        # Check semantic cluster match first
        cluster_matched = False
        for triggers, pattern in SEMANTIC_ROLE_CLUSTERS:
            if any(trig in r for trig in triggers):
                if re.search(pattern, title_lower):
                    if r in ["intern", "internship"] and re.search(r'\b(international|internal)\b', title_lower) and not re.search(r'\b(intern|internship)\b', title_lower):
                        continue
                    return True
                cluster_matched = True

        # Fallback to direct word-boundary match
        escaped = re.escape(r)
        if re.search(rf'\b{escaped}\b', title_lower):
            return True

    return False

def is_location_or_remote_match(job, target_locations: List[str], remote_pref: str = "") -> bool:
    """
    Evaluates obvious location eligibility during Discovery in a country-agnostic, profile-driven manner:
    - If user specifies target countries (e.g. India, Germany, US, UK):
      - Allows relevant onsite & remote jobs in targeted countries/cities.
      - Disqualifies remote jobs restricted to foreign jurisdictions (e.g. Remote Spain, Remote Poland, Remote Canada
        when candidate targeted India or Germany).
      - Allows true Worldwide / Global Remote / Anywhere opportunities.
    - If user has no country targets (e.g. [] or ['Remote']):
      - Allows all remote opportunities.
    """
    loc_lower = (job.location or "").lower().strip()
    title_lower = (job.title or "").lower().strip()
    remote_pref_clean = (remote_pref or "").lower().strip()
    
    # 1. Determine if job is remote
    is_remote_job = getattr(job, "remote", False) or any(term in loc_lower or term in title_lower for term in REMOTE_ALIASES)
    user_selects_remote = remote_pref_clean in ["remote", "any", ""] or any("remote" in l.lower() for l in (target_locations or []))

    # Resolve user target countries and cities first
    user_target_countries = set()
    user_target_cities = set()
    raw_targets = []
    
    for t in (target_locations or []):
        t_clean = t.strip().lower()
        if not t_clean or t_clean == "remote":
            continue
        raw_targets.append(t_clean)
        c, city = resolve_country_from_target(t_clean)
        if c:
            user_target_countries.add(c)
        if city:
            user_target_cities.add(city)

    job_country = resolve_job_location_country(loc_lower)

    # Check for true worldwide/global remote (no specific country restriction)
    is_worldwide_remote = is_remote_job and (
        not loc_lower 
        or any(term in loc_lower or term in title_lower for term in ["worldwide", "global", "anywhere", "work from anywhere", "all locations", "home based - worldwide"])
        or (job_country is None and any(term in loc_lower for term in REMOTE_ALIASES))
    )

    # If user has targeted specific countries:
    if user_target_countries:
        # A. Foreign jurisdiction restriction:
        # If job is located in a specific country outside user's targets (whether remote or onsite),
        # candidate cannot legally/physically work there -> Disqualify!
        if job_country and job_country not in user_target_countries:
            # Multi-location check: if job also mentions user's target country or city, allow it
            has_target = any(
                re.search(rf'\b{re.escape(a)}\b', loc_lower)
                for c in user_target_countries
                for a in COUNTRY_ALIASES.get(c, [c])
            ) or any(t_clean in loc_lower for t_clean in raw_targets)
            if not has_target:
                return False

        # B. Job is in one of the user's targeted countries (onsite or remote) -> Allow!
        if job_country and job_country in user_target_countries:
            return True

        # C. Worldwide / Global Remote without country restriction -> Allow!
        if is_worldwide_remote:
            return True

        # D. Ambiguous or missing location / unrestricted remote -> Allow during discovery for matching evaluation
        if not loc_lower or loc_lower in AMBIGUOUS_LOCATIONS or (is_remote_job and job_country is None):
            return True

        # E. Direct target city match
        for t_clean in raw_targets:
            if t_clean in loc_lower:
                return True
            target_canonical = CITY_SYNONYMS.get(t_clean, t_clean)
            synonyms = {k for k, v in CITY_SYNONYMS.items() if v == target_canonical} | {target_canonical}
            if any(re.search(rf'\b{re.escape(s)}\b', loc_lower) for s in synonyms if len(s) > 2):
                return True

        return False

    # If user has no specific country targets (e.g. only 'Remote' or empty):
    if remote_pref_clean == "remote":
        return is_remote_job

    if remote_pref_clean == "onsite":
        return not is_remote_job

    return True

class JobDiscoveryService:
    def __init__(self):
        self.source = DirectATSSource()

    def _fetch_job_description(self, j) -> str:
        if j.description:
            return j.description
            
        if not j.id or not j.company_name:
            return ""
            
        parts = str(j.id).split(":", 1)
        if len(parts) == 2:
            provider_slug = parts[0].lower()
            job_id = parts[1]
        else:
            return ""
            
        company_slug = j.company_name.lower().replace(' ', '')
        
        try:
            if provider_slug == "greenhouse":
                url = f"https://boards-api.greenhouse.io/v1/boards/{company_slug}/jobs/{job_id}?content=true"
                resp = httpx.get(url, timeout=10.0)
                if resp.status_code == 200:
                    data = resp.json()
                    return data.get("content", "")
            elif provider_slug == "smartrecruiters":
                url = f"https://api.smartrecruiters.com/v1/companies/{company_slug}/postings/{job_id}"
                resp = httpx.get(url, timeout=10.0)
                if resp.status_code == 200:
                    data = resp.json()
                    sections = data.get("jobAd", {}).get("sections", {})
                    combined = []
                    for sec in ["companyDescription", "jobDescription", "qualifications", "additionalInformation"]:
                        txt = sections.get(sec, {}).get("text", "")
                        if txt:
                            combined.append(txt)
                    return "\n\n".join(combined)
        except Exception as e:
            logger.error(f"Failed to fetch JD for {j.id} via API: {e}")
            
        return ""

    def discover_jobs(self, db: Session, profile: UserProfile) -> Dict[str, Any]:
        logger.info("Starting direct job discovery across ATS boards...")
        
        target_roles = profile.target_roles or []
        target_locations = profile.locations or []
        remote_pref = (profile.remote_preference or "").lower()
        
        # 1. Fetch raw jobs across all user-enabled discovery adapters
        enabled = getattr(profile, "enabled_adapters", None) or ["direct_ats"]
        if not enabled:
            enabled = ["direct_ats"]
            
        raw_jobs: List[RawJob] = []
        fetch_tasks = {}

        # A. Direct ATS Boards
        if "direct_ats" in enabled:
            companies = getattr(profile, "tracked_companies", None)
            source = DirectATSSource(companies=companies) if (companies and len(companies) > 0) else self.source
            fetch_tasks["DirectATSSource"] = source.fetch_jobs

        # B. Apify: Fantastic Jobs (Company Career Sites)
        if "apify_fantastic_jobs" in enabled:
            from src.services.discovery.apify_actors.fantastic_jobs import FantasticJobsSource
            fj_source = FantasticJobsSource(profile=profile)
            fetch_tasks["FantasticJobsSource"] = fj_source.fetch_jobs

        # C. Apify: Naukri (India & Regional Tech Hub Jobs)
        if "apify_naukri" in enabled:
            from src.services.discovery.apify_actors.naukri import NaukriSource
            naukri_source = NaukriSource(profile=profile)
            fetch_tasks["NaukriSource"] = naukri_source.fetch_jobs

        # D. Apify: LinkedIn (Global & India Roles)
        if "apify_linkedin" in enabled:
            from src.services.discovery.apify_actors.linkedin import LinkedInSource
            li_source = LinkedInSource(profile=profile)
            fetch_tasks["LinkedInSource"] = li_source.fetch_jobs

        # E. Apify: Internshala (Internships & Fresher Roles)
        if "apify_internshala" in enabled:
            from src.services.discovery.apify_actors.internshala import InternshalaSource
            ish_source = InternshalaSource(profile=profile)
            fetch_tasks["InternshalaSource"] = ish_source.fetch_jobs

        # Execute all enabled adapters concurrently for maximum discovery speed
        if fetch_tasks:
            import concurrent.futures
            max_workers = min(5, len(fetch_tasks))
            with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
                future_to_adapter = {executor.submit(fn): name for name, fn in fetch_tasks.items()}
                for future in concurrent.futures.as_completed(future_to_adapter):
                    adapter_name = future_to_adapter[future]
                    try:
                        jobs = future.result()
                        logger.info(f"{adapter_name} fetched {len(jobs)} raw jobs.")
                        raw_jobs.extend(jobs)
                    except Exception as e:
                        logger.error(f"{adapter_name} fetch error: {e}", exc_info=True)

        fetched_count = len(raw_jobs)
        logger.info(f"Fetched {fetched_count} raw jobs across enabled adapters ({enabled}). Filtering...")

        # 2. Filtering by user preferences & seniority gate
        candidate_exp = getattr(profile, "experience_years", None)
        filtered_jobs = []
        for j in raw_jobs:
            if not is_role_match(j.title, target_roles, candidate_exp=candidate_exp):
                continue
                
            if not is_location_or_remote_match(j, target_locations, remote_pref):
                continue
                
            filtered_jobs.append(j)
            
        logger.info(f"After filtering: {len(filtered_jobs)} matching jobs remain.")
        
        # 3. Deduplication and Persisting
        new_jobs_count = 0
        updated_jobs_count = 0
        duplicates_removed = fetched_count - len(filtered_jobs)
        new_job_ids = []
        jobs_summaries = []
        
        try:
            for j in filtered_jobs:
                clean_application_url = clean_url(j.url)
                remote_status = "remote" if (j.remote or any(k in (j.location or "").lower() for k in REMOTE_ALIASES)) else "onsite"
                
                # Check if job already exists in DB with complete JD
                existing = db.query(Job).filter(Job.source == j.source, Job.source_job_id == str(j.id)).first()
                if existing and existing.complete_jd:
                    full_description = existing.complete_jd
                elif j.description:
                    full_description = j.description
                else:
                    full_description = self._fetch_job_description(j)
                
                job, created = JobRepository.upsert_job(
                    db=db,
                    title=j.title,
                    company=j.company_name,
                    complete_jd=full_description,
                    source=j.source,
                    source_job_id=str(j.id),
                    location=j.location,
                    application_url=clean_application_url,
                    remote_status=remote_status,
                    date_posted=j.posted_at
                )
                
                if created:
                    new_jobs_count += 1
                    new_job_ids.append(job.id)
                else:
                    updated_jobs_count += 1
                    
                jobs_summaries.append({
                    "id": job.id,
                    "title": job.title,
                    "company": job.company,
                    "location": job.location,
                    "source": job.source
                })
            db.commit()
        except Exception as e:
            db.rollback()
            logger.error(f"Error persisting discovered jobs: {e}", exc_info=True)
            raise
            
        source_label = "Hybrid" if len(enabled) > 1 else (enabled[0] if enabled else "Direct_ATS")
        return {
            "source": source_label,
            "fetched": fetched_count,
            "new_jobs": new_jobs_count,
            "updated_jobs": updated_jobs_count,
            "duplicates_removed": duplicates_removed,
            "new_job_ids": new_job_ids,
            "jobs": jobs_summaries
        }

