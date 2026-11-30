from abc import ABC, abstractmethod
from typing import List, Optional
from pydantic import BaseModel

from core.metadata import PhoneMetadata


class EvidenceItem(BaseModel):
    source: str
    category: str
    signal: str
    confidence: str = "medium"  # low | medium | high
    url: Optional[str] = None


class AdapterResult(BaseModel):
    adapter_name: str
    success: bool = True
    evidence: List[EvidenceItem] = []
    error: Optional[str] = None


class BaseAdapter(ABC):
    name: str = "base"

    @abstractmethod
    async def lookup(self, metadata: PhoneMetadata) -> AdapterResult:
        """Run an async OSINT check against a validated PhoneMetadata object."""
        raise NotImplementedError