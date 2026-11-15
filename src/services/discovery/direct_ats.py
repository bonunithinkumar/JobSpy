import httpx
import re
import html
import asyncio
from typing import List, Dict, Any
from src.services.discovery.base import JobSource, RawJob
import logging

logger = logging.getLogger(__name__)

DEFAULT_COMPANIES = [
    # Greenhouse
    {"provider": "greenhouse", "company": "stripe"},
    {"provider": "greenhouse", "company": "anthropic"},
    {"provider": "greenhouse", "company": "reddit"},
    {"provider": "greenhouse", "company": "rubrik"},
    {"provider": "greenhouse", "company": "twilio"},
    {"provider": "greenhouse", "company": "mongodb"},
    {"provider": "greenhouse", "company": "canonical"},
    {"provider": "greenhouse", "company": "elastic"},
    {"provider": "greenhouse", "company": "datadog"},
    {"provider": "greenhouse", "company": "gitlab"},
    {"provider": "greenhouse", "company": "figma"},
    {"provider": "greenhouse", "company": "cloudflare"},
    {"provider": "greenhouse", "company": "coinbase"},
    {"provider": "greenhouse", "company": "brex"},
    {"provider": "greenhouse", "company": "gusto"},
    {"provider": "greenhouse", "company": "pinterest"},
    {"provider": "greenhouse", "company": "lyft"},
    {"provider": "greenhouse", "company": "airbnb"},
    {"provider": "greenhouse", "company": "discord"},
    {"provider": "greenhouse", "company": "databricks"},
    {"provider": "greenhouse", "company": "okta"},
    {"provider": "greenhouse", "company": "samsara"},
    {"provider": "greenhouse", "company": "instacart"},
    {"provider": "greenhouse", "company": "scaleai"},
    {"provider": "greenhouse", "company": "affirm"},
    {"provider": "greenhouse", "company": "chime"},
    {"provider": "greenhouse", "company": "flexport"},
    {"provider": "greenhouse", "company": "cockroachlabs"},
    {"provider": "greenhouse", "company": "inmobi"},
    {"provider": "greenhouse", "company": "groww"},
    
    # Lever
    {"provider": "lever", "company": "palantir"},
    {"provider": "lever", "company": "spotify"},
    
    # Ashby
    {"provider": "ashby", "company": "openai"},
    {"provider": "ashby", "company": "notion"},
    {"provider": "ashby", "company": "cursor"},
    {"provider": "ashby", "company": "replit"},
    {"provider": "ashby", "company": "perplexity"},
    {"provider": "ashby", "company": "ramp"},
    {"provider": "ashby", "company": "linear"},
    {"provider": "ashby", "company": "posthog"},
    {"provider": "ashby", "company": "supabase"},
    {"provider": "ashby", "company": "sentry"},
    {"provider": "ashby", "company": "temporal"},
    {"provider": "ashby", "company": "deepgram"},
    {"provider": "ashby", "company": "cohere"},
    {"provider": "ashby", "company": "dust"},

    # SmartRecruiters
    {"provider": "smartrecruiters", "company": "colliers"},

    # Workable
    {"provider": "workable", "company": "feedly"},
]

REMOTE_KEYWORDS = ["remote", "virtual", "anywhere", "worldwide", "wfh", "telecommute"]

def clean_html(raw_html: str) -> str:
    """Converts HTML job descriptions to clean, readable plain text."""
    if not raw_html:
        return ""
    text = html.unescape(raw_html)
    text = re.sub(r'<br\s*/?>', '\n', text)
    text = re.sub(r'</p>', '\n\n', text)
    text = re.sub(r'</li>', '\n', text)
    text = re.sub(r'<li[^>]*>', '• ', text)
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'\n\s*\n\s*\n', '\n\n', text)
    return text.strip()

class DirectATSSource(JobSource):
    """
    Directly queries public ATS board APIs (Greenhouse, Lever, Ashby)
    for high-speed, zero-credential, parallel job discovery.
    """
    def __init__(self, companies: List[Dict[str, str]] = None):
        self.companies = companies if (companies is not None and len(companies) > 0) else DEFAULT_COMPANIES

    async def _fetch_greenhouse(self, client: httpx.AsyncClient, company: str) -> List[RawJob]:
        jobs: List[RawJob] = []
        try:
            url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs?content=true"
            resp = await client.get(url, timeout=10.0)
            if resp.status_code != 200:
                logger.warning(f"Greenhouse board for {company} returned status {resp.status_code}")
                return jobs
                
            data = resp.json()
            for j in data.get("jobs", []):
                location_data = j.get("location") or {}
                location_name = location_data.get("name") if isinstance(location_data, dict) else str(location_data)
                title = j.get("title", "Unknown Title")
                loc_lower = (location_name or "").lower()
                title_lower = title.lower()
                is_remote = any(k in loc_lower or k in title_lower for k in REMOTE_KEYWORDS)
                
                jobs.append(RawJob(
                    id=f"greenhouse:{j.get('id')}",
                    title=title,
                    company_name=company.capitalize(),
                    location=location_name,
                    description=clean_html(j.get("content", "")),
                    url=j.get("absolute_url") or f"https://boards.greenhouse.io/{company}/jobs/{j.get('id')}",
                    remote=is_remote,
                    source="Direct_Greenhouse",
                    posted_at=j.get("updated_at")
                ))
        except Exception as e:
            err = str(e) or type(e).__name__
            logger.warning(f"Error fetching Greenhouse jobs for {company}: {err}")
        return jobs

    async def _fetch_lever(self, client: httpx.AsyncClient, company: str) -> List[RawJob]:
        jobs: List[RawJob] = []
        try:
            url = f"https://api.lever.co/v0/postings/{company}?mode=json"
            resp = await client.get(url, timeout=10.0)
            if resp.status_code != 200:
                logger.warning(f"Lever board for {company} returned status {resp.status_code}")
                return jobs
                
            data = resp.json()
            for j in data:
                categories = j.get("categories") or {}
                location_name = categories.get("location") or ""
                title = j.get("text", "Unknown Title")
                loc_lower = (location_name or "").lower()
                title_lower = title.lower()
                workplace = (j.get("workplaceType") or "").lower()
                
                is_remote = workplace == "remote" or any(k in loc_lower or k in title_lower for k in REMOTE_KEYWORDS)
                
                desc = j.get("descriptionPlain") or clean_html(j.get("description", ""))
                if j.get("additionalPlain"):
                    desc = f"{desc}\n\n{j.get('additionalPlain')}".strip()
                    
                jobs.append(RawJob(
                    id=f"lever:{j.get('id')}",
                    title=title,
                    company_name=company.capitalize(),
                    location=location_name,
                    description=desc,
                    url=j.get("hostedUrl") or j.get("applyUrl") or f"https://jobs.lever.co/{company}/{j.get('id')}",
                    remote=is_remote,
                    source="Direct_Lever",
                    posted_at=str(j.get("createdAt")) if j.get("createdAt") else None
                ))
        except Exception as e:
            err = str(e) or type(e).__name__
            logger.warning(f"Error fetching Lever jobs for {company}: {err}")
        return jobs

    async def _fetch_ashby(self, client: httpx.AsyncClient, company: str) -> List[RawJob]:
        jobs: List[RawJob] = []
        try:
            url = f"https://api.ashbyhq.com/posting-api/job-board/{company}"
            resp = await client.get(url, timeout=10.0)
            if resp.status_code != 200:
                logger.warning(f"Ashby board for {company} returned status {resp.status_code}")
                return jobs
                
            data = resp.json()
            for j in data.get("jobs", []):
                location_name = j.get("location") or ""
                title = j.get("title", "Unknown Title")
                loc_lower = (location_name or "").lower()
                title_lower = title.lower()
                workplace = (j.get("workplaceType") or "").lower()
                has_remote_kw = any(k in loc_lower or k in title_lower for k in REMOTE_KEYWORDS)
                
                if workplace in ["hybrid", "inoffice", "onsite"] and not has_remote_kw:
                    is_remote = False
                elif workplace == "remote" or has_remote_kw:
                    is_remote = True
                else:
                    is_remote = bool(j.get("isRemote"))
                desc = j.get("descriptionPlain") or clean_html(j.get("descriptionHtml", ""))
                
                jobs.append(RawJob(
                    id=f"ashby:{j.get('id')}",
                    title=title,
                    company_name=company.capitalize(),
                    location=location_name,
                    description=desc,
                    url=j.get("jobUrl") or j.get("applyUrl") or f"https://jobs.ashbyhq.com/{company}/{j.get('id')}",
                    remote=is_remote,
                    source="Direct_Ashby",
                    posted_at=j.get("publishedAt")
                ))
        except Exception as e:
            err = str(e) or type(e).__name__
            logger.warning(f"Error fetching Ashby jobs for {company}: {err}")
        return jobs

    async def _fetch_smartrecruiters(self, client: httpx.AsyncClient, company: str) -> List[RawJob]:
        jobs: List[RawJob] = []
        try:
            url = f"https://api.smartrecruiters.com/v1/companies/{company}/postings?limit=100"
            resp = await client.get(url, timeout=10.0)
            if resp.status_code != 200:
                logger.warning(f"SmartRecruiters board for {company} returned status {resp.status_code}")
                return jobs
                
            data = resp.json()
            for j in data.get("content", []):
                loc = j.get("location") or {}
                location_name = loc.get("fullLocation") or f"{loc.get('city', '')}, {loc.get('country', '')}".strip(', ')
                title = j.get("name", "Unknown Title")
                loc_lower = (location_name or "").lower()
                title_lower = title.lower()
                is_remote = bool(loc.get("remote")) or any(k in loc_lower or k in title_lower for k in REMOTE_KEYWORDS)
                
                job_id = str(j.get("id") or j.get("refNumber"))
                apply_url = f"https://jobs.smartrecruiters.com/{company}/{job_id}"
                
                jobs.append(RawJob(
                    id=f"smartrecruiters:{job_id}",
                    title=title,
                    company_name=company.capitalize(),
                    location=location_name,
                    description="",
                    url=apply_url,
                    remote=is_remote,
                    source="Direct_SmartRecruiters",
                    posted_at=j.get("releasedDate")
                ))
        except Exception as e:
            err = str(e) or type(e).__name__
            logger.warning(f"Error fetching SmartRecruiters jobs for {company}: {err}")
        return jobs

    async def _fetch_workable(self, client: httpx.AsyncClient, company: str) -> List[RawJob]:
        jobs: List[RawJob] = []
        try:
            url = f"https://apply.workable.com/api/v3/accounts/{company}/jobs"
            resp = await client.post(url, json={}, timeout=10.0)
            if resp.status_code != 200:
                logger.warning(f"Workable board for {company} returned status {resp.status_code}")
                return jobs
                
            data = resp.json()
            for j in data.get("results", []):
                shortcode = j.get("shortcode") or j.get("id")
                title = j.get("title", "Unknown Title")
                loc = j.get("location") or {}
                city = loc.get("city", "")
                country = loc.get("country", "")
                location_name = f"{city}, {country}".strip(', ') if (city or country) else str(loc)
                loc_lower = (location_name or "").lower()
                title_lower = title.lower()
                workplace = (j.get("workplace") or "").lower()
                is_remote = workplace == "remote" or any(k in loc_lower or k in title_lower for k in REMOTE_KEYWORDS)
                
                url_apply = f"https://apply.workable.com/{company}/j/{shortcode}/"
                desc = clean_html(j.get("description", ""))

                jobs.append(RawJob(
                    id=f"workable:{shortcode}",
                    title=title,
                    company_name=company.capitalize(),
                    location=location_name,
                    description=desc,
                    url=url_apply,
                    remote=is_remote,
                    source="Direct_Workable",
                    posted_at=j.get("published")
                ))
        except Exception as e:
            err = str(e) or type(e).__name__
            logger.warning(f"Error fetching Workable jobs for {company}: {err}")
        return jobs

    async def _fetch_company(self, client: httpx.AsyncClient, item: Dict[str, str]) -> List[RawJob]:
        provider = (item.get("provider") or "greenhouse").lower()
        company = (item.get("company") or item.get("slug") or "").strip().lower()
        if not company:
            return []
            
        if provider == "greenhouse":
            return await self._fetch_greenhouse(client, company)
        elif provider == "lever":
            return await self._fetch_lever(client, company)
        elif provider == "ashby":
            return await self._fetch_ashby(client, company)
        elif provider in ["smartrecruiters", "smart_recruiters"]:
            return await self._fetch_smartrecruiters(client, company)
        elif provider == "workable":
            return await self._fetch_workable(client, company)
        else:
            logger.warning(f"Unknown ATS provider '{provider}' for company '{company}'")
            return []

    async def fetch_jobs_async(self) -> List[RawJob]:
        raw_jobs: List[RawJob] = []
        limits = httpx.Limits(max_keepalive_connections=20, max_connections=40)
        async with httpx.AsyncClient(timeout=10.0, limits=limits, headers={"User-Agent": "JobSPY/1.0"}) as client:
            tasks = [self._fetch_company(client, item) for item in self.companies]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for res in results:
                if isinstance(res, list):
                    raw_jobs.extend(res)
                elif isinstance(res, Exception):
                    logger.error(f"Async fetch task raised: {res}")
                    
        logger.info(f"DirectATSSource async collected {len(raw_jobs)} raw jobs from {len(self.companies)} companies.")
        return raw_jobs

    def fetch_jobs(self) -> List[RawJob]:
        """Synchronous wrapper for fetch_jobs_async for compatibility."""
        try:
            return asyncio.run(self.fetch_jobs_async())
        except RuntimeError:
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                return executor.submit(asyncio.run, self.fetch_jobs_async()).result()
