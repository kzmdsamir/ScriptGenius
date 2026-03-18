from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime
from uuid import UUID


# ── Script schemas ────────────────────────────────────────────────────────────

class ScriptBase(BaseModel):
    title: str
    content: Optional[str] = None
    hook: Optional[str] = None
    category: str = "Other"
    performance_score: int = 50
    views: int = 0
    engagement_rate: float = 0.03


class ScriptCreate(ScriptBase):
    source: Optional[str] = "manual"
    is_top_script: bool = False


class ScriptUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    hook: Optional[str] = None
    category: Optional[str] = None
    performance_score: Optional[int] = None
    views: Optional[int] = None
    engagement_rate: Optional[float] = None
    is_top_script: Optional[bool] = None


class ScriptResponse(ScriptBase):
    id: UUID
    is_top_script: bool = False
    hybrid_score: float = 0.0
    promoted_at: Optional[datetime] = None
    source: str = "manual"
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class PromoteRequest(BaseModel):
    is_top_script: bool


# ── Analysis schemas ──────────────────────────────────────────────────────────

class AnalyzeRequest(BaseModel):
    content: Optional[str] = None
    script_id: Optional[str] = None
    top_k: int = 5
    include_suggestions: bool = True


class SimilarScript(BaseModel):
    id: str
    title: str
    hook: Optional[str] = None
    category: str
    performance_score: int
    views: int
    engagement_rate: float = 0.0
    similarity: float
    hybrid_score: float = 0.0
    is_top_script: bool = False


class AnalyzeResponse(BaseModel):
    analysis_id: Optional[str] = None
    suggestions: str
    similar_scripts: list[SimilarScript]
    top_scripts_used: list[str] = []
    # Phase 8: Strategic Viral Analysis
    viral_analysis: Optional[dict] = None


# ── Phase 8: Viral Analysis schemas ───────────────────────────────────────────

class StrategicSwap(BaseModel):
    before: str
    after: str
    logic: str

class AuditReport(BaseModel):
    hook_score: str
    retention_leak: str
    strategic_swap: StrategicSwap

class Transcreation(BaseModel):
    x_thread: str
    instagram: str
    facebook: str
    youtube_pro: str

class ViralAnalysisResponse(BaseModel):
    audit_report: AuditReport
    transcreation: Transcreation


# ── Phase 8: Platform Rewrite schemas ─────────────────────────────────────────

class PlatformRewriteRequest(BaseModel):
    script_id: Optional[str] = None
    script_content: Optional[str] = None
    platform: str  # "x", "instagram", "facebook", "youtube"
    strategic_context: Optional[dict] = None

class PlatformRewriteResponse(BaseModel):
    platform: str
    content: str


# ── Rewrite schemas ───────────────────────────────────────────────────────────

class RewriteRequest(BaseModel):
    script_id: Optional[str] = None
    script_content: Optional[str] = None
    rewrite_mode: str = "concise"   # "concise" | "full"
    custom_instructions: Optional[str] = None
    stream: bool = True
