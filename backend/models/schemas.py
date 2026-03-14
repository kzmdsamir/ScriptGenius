from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from uuid import UUID


class ScriptBase(BaseModel):
    title: str
    content: Optional[str] = None
    hook: Optional[str] = None
    category: str = "Other"
    performance_score: int = 50
    views: int = 0
    engagement_rate: float = 0.05


class ScriptCreate(ScriptBase):
    pass


class ScriptUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    hook: Optional[str] = None
    category: Optional[str] = None
    performance_score: Optional[int] = None
    views: Optional[int] = None
    engagement_rate: Optional[float] = None


class ScriptResponse(ScriptBase):
    id: UUID
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AnalyzeRequest(BaseModel):
    content: str
    top_k: int = 5


class SimilarScript(BaseModel):
    id: str
    title: str
    hook: Optional[str]
    category: str
    performance_score: int
    views: int
    similarity: float


class AnalyzeResponse(BaseModel):
    suggestions: str
    similar_scripts: list[SimilarScript]
