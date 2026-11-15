import os
from typing import List
from apify_client import ApifyClient
from src.services.discovery.base import JobSource, RawJob
import logging

logger = logging.getLogger(__name__)

# A starting list of tech companies using Greenhouse/Lever/Ashby
DEFAULT_COMPANIES = [
    {"provider": "greenhouse", "company": "stripe"},
    {"provider": "greenhouse", "company": "airbnb"},
    {"provider": "greenhouse", "company": "discord"},
    {"provider": "greenhouse", "company": "figma"},
    {"provider": "greenhouse", "company": "notion"},
    {"provider": "greenhouse", "company": "plaid"},
    {"provider": "greenhouse", "company": "lyft"},
    {"provider": "greenhouse", "company": "pinterest"},
    {"provider": "greenhouse", "company": "robinhood"},
    {"provider": "greenhouse", "company": "reddit"},
    {"provider": "greenhouse", "company": "ramp"},
    {"provider": "greenhouse", "company": "rippling"},
    {"provider": "lever", "company": "netflix"},
    {"provider": "lever", "company": "canva"},
    {"provider": "lever", "company": "coursera"},
    {"provider": "lever", "company": "yelp"},
    {"provider": "lever", "company": "eventbrite"},
    {"provider": "lever", "company": "anthropic"},
    {"provider": "ashby", "company": "linear"},
    {"provider": "ashby", "company": "vercel"},
]

class ApifyATSSource(JobSource):
    def __init__(self):
        self.token = os.environ.get("APIFY_TOKEN")
        if not self.token:
            logger.warning("APIFY_TOKEN not found in environment. ApifyATSSource will fail if called.")
        self.client = ApifyClient(self.token)
        self.actor_id = "davidbenittah/greenhouse-lever-ashby-job-scraper"

    def fetch_jobs(self) -> List[RawJob]:
        if not self.token:
            raise ValueError("APIFY_TOKEN is required to fetch jobs via Apify.")
            
        run_input = {
            "boards": DEFAULT_COMPANIES,
        }

        logger.info(f"Triggering Apify Actor: {self.actor_id} for {len(DEFAULT_COMPANIES)} companies...")
        
        # Run the Actor and wait for it to finish
        run = self.client.actor(self.actor_id).call(run_input=run_input)
        
        logger.info("Apify Actor finished. Fetching dataset items...")
        # Fetch results from the run's dataset
        dataset_id = run["defaultDatasetId"]
        items = self.client.dataset(dataset_id).list_items().items
        
        raw_jobs = []
        for item in items:
            try:
                # The actor typically returns unified schema:
                # {
                #   "id": "...", "title": "...", "company": "...", 
                #   "location": "...", "descriptionText": "...", "url": "...", 
                #   "postedAt": "..."
                # }
                # We extract fields safely
                job_id = str(item.get("stableId") or item.get("id") or item.get("jobUrl"))
                title = item.get("title", "Unknown Title")
                company_name = item.get("company", "Unknown Company")
                location = item.get("location")
                description = item.get("descriptionHTML") or item.get("descriptionText", "")
                url = item.get("jobUrl") or item.get("url", "")
                
                # Treat empty URLs as invalid
                if not url:
                    continue
                    
                posted_at = item.get("postedAt")
                
                # Heuristic for remote
                is_remote = False
                loc_lower = (location or "").lower()
                title_lower = title.lower()
                if "remote" in loc_lower or "remote" in title_lower:
                    is_remote = True
                
                provider = item.get("provider", "Apify_ATS")
                
                raw = RawJob(
                    id=job_id,
                    title=title,
                    company_name=company_name,
                    location=location,
                    description=description,
                    url=url,
                    remote=is_remote,
                    source=f"Apify_{provider.capitalize()}",
                    posted_at=posted_at
                )
                raw_jobs.append(raw)
            except Exception as e:
                logger.error(f"Error mapping Apify item to RawJob: {e}")
                
        logger.info(f"Mapped {len(raw_jobs)} raw jobs from Apify dataset.")
        return raw_jobs
