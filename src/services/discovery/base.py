from abc import ABC, abstractmethod
from typing import List, Optional
from pydantic import BaseModel

class RawJob(BaseModel):
    """
    A unified raw job model that specific source adapters must map their output to.
    This acts as an intermediary before mapping to the SQLite Job model.
    """
    id: str
    title: str
    company_name: str
    location: Optional[str] = None
    description: str
    url: str
    remote: bool = False
    source: str
    posted_at: Optional[str] = None

class JobSource(ABC):
    """
    Base interface for job discovery sources.
    """
    
    @abstractmethod
    def fetch_jobs(self) -> List[RawJob]:
        """
        Fetch jobs from the source without pre-filtering (if the source doesn't support it).
        The service layer will apply local filtering later.
        """
        pass
