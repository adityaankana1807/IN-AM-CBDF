from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AgentMessage(BaseModel):
    agent: str
    role: str
    content: str
    payload: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class EvidenceItem(BaseModel):
    evidence_id: str
    source: str
    modality: str = "text"
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    language: str | None = None
    translated_text: str | None = None


class AnalysisRequest(BaseModel):
    case_id: str
    texts: list[str] = Field(default_factory=list)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    target_language: str = "en"
    include_explanations: bool = True


class HybridPrediction(BaseModel):
    label: str
    confidence: float
    risk_level: RiskLevel
    base_votes: dict[str, dict[str, float]] = Field(default_factory=dict)
    stacking_proba: dict[str, float] = Field(default_factory=dict)
    anomaly_score: float = 0.0
    feature_highlights: list[str] = Field(default_factory=list)


class AnalysisResult(BaseModel):
    case_id: str
    status: str
    detected_languages: list[str] = Field(default_factory=list)
    predictions: list[HybridPrediction] = Field(default_factory=list)
    forensic_findings: dict[str, Any] = Field(default_factory=dict)
    behaviour_profile: dict[str, Any] = Field(default_factory=dict)
    agent_trace: list[AgentMessage] = Field(default_factory=list)
    report_path: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
