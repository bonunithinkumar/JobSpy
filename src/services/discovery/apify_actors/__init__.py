from src.services.discovery.apify_actors.base import BaseApifyActorSource
from src.services.discovery.apify_actors.fantastic_jobs import FantasticJobsSource
from src.services.discovery.apify_actors.naukri import NaukriSource
from src.services.discovery.apify_actors.linkedin import LinkedInSource
from src.services.discovery.apify_actors.internshala import InternshalaSource

APIFY_ADAPTER_REGISTRY = {
    "apify_fantastic_jobs": FantasticJobsSource,
    "apify_naukri": NaukriSource,
    "apify_linkedin": LinkedInSource,
    "apify_internshala": InternshalaSource,
}

__all__ = [
    "BaseApifyActorSource",
    "FantasticJobsSource",
    "NaukriSource",
    "LinkedInSource",
    "InternshalaSource",
    "APIFY_ADAPTER_REGISTRY"
]
