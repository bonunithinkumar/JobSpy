import os
import logging
from datetime import timedelta
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
from apify_client import ApifyClient
from src.services.discovery.base import JobSource, RawJob
from src.config import APIFY_TOKEN

logger = logging.getLogger(__name__)

class BaseApifyActorSource(JobSource):
    """
    Abstract base adapter for Apify Actors.
    Handles token management, client lifecycle, spending/timeout guards,
    and safe exception catching across all apify-client versions.
    """
    def __init__(self, actor_id: str, token: Optional[str] = None):
        self.actor_id = actor_id
        
        if token is None:
            # Ensure latest environment variables from .env are loaded
            load_dotenv(override=True)
            self.token = os.environ.get("APIFY_TOKEN") or APIFY_TOKEN or ""
        else:
            self.token = token
        self.client: Optional[ApifyClient] = None
        if self.token:
            try:
                self.client = ApifyClient(self.token)
            except Exception as e:
                logger.warning(f"Failed to initialize ApifyClient for actor {actor_id}: {e}")
                self.client = None
        else:
            logger.info(f"APIFY_TOKEN not set; actor '{actor_id}' will operate in no-op mode.")

    def is_configured(self) -> bool:
        """Returns True if a valid API token is present and client is initialized."""
        return bool(self.token and self.client)

    def run_actor_and_fetch_items(
        self,
        run_input: Dict[str, Any],
        timeout_secs: int = 90,
        memory_mbytes: int = 1024
    ) -> List[Dict[str, Any]]:
        """
        Executes the Apify Actor with input and returns dataset items.
        Safely traps timeouts, quota exhaustion, and API errors.
        Compatible with apify-client v1.x, v2.x, and v3.x.
        """
        if not self.is_configured():
            logger.warning(f"Skipping Apify actor '{self.actor_id}': APIFY_TOKEN is not configured.")
            return []

        logger.info(f"Triggering Apify Actor '{self.actor_id}' with input keys: {list(run_input.keys())}")
        try:
            # Build actor call arguments compatible with apify-client >= 3.x and legacy versions
            call_kwargs: Dict[str, Any] = {"run_input": run_input}
            if memory_mbytes:
                call_kwargs["memory_mbytes"] = memory_mbytes

            try:
                # apify-client >= 3.x uses run_timeout as timedelta
                call_kwargs["run_timeout"] = timedelta(seconds=timeout_secs)
                run = self.client.actor(self.actor_id).call(**call_kwargs)
            except TypeError:
                # Legacy apify-client fallback uses timeout_secs int
                call_kwargs.pop("run_timeout", None)
                call_kwargs["timeout_secs"] = timeout_secs
                run = self.client.actor(self.actor_id).call(**call_kwargs)

            if not run:
                logger.warning(f"Apify Actor '{self.actor_id}' call returned None.")
                return []

            # Safe extraction of defaultDatasetId across dict and Pydantic Run models
            dataset_id = getattr(run, "default_dataset_id", None)
            if not dataset_id and isinstance(run, dict):
                dataset_id = run.get("defaultDatasetId") or run.get("default_dataset_id")
            elif not dataset_id and hasattr(run, "model_dump"):
                dumped = run.model_dump()
                dataset_id = dumped.get("default_dataset_id") or dumped.get("defaultDatasetId")

            if not dataset_id:
                logger.warning(f"Apify Actor '{self.actor_id}' completed without a defaultDatasetId.")
                return []

            dataset_client = self.client.dataset(dataset_id)
            items = dataset_client.list_items().items or []
            logger.info(f"Apify Actor '{self.actor_id}' produced {len(items)} raw dataset items.")
            return items
        except Exception as e:
            err_msg = str(e) or type(e).__name__
            logger.error(f"Error executing Apify actor '{self.actor_id}': {err_msg}", exc_info=False)
            return []
