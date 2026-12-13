
from typing import Literal

from pydantic import BaseModel, Field


Confidence = Literal["High", "Medium", "Low"]
HiringOutlook = Literal["Favourable", "Competitive", "Hard to fill"]


class MarketInsight(BaseModel):
    finding: str = Field(description="Evidence-backed market finding")
    confidence: Confidence
    supporting_postings: int = Field(ge=0)


class SkillDemand(BaseModel):
    skill: str
    posting_count: int = Field(ge=0)


class SalaryStatistics(BaseModel):
    currency: str
    pay_period: str
    median: float | None = Field(default=None, ge=0)
    percentile_25: float | None = Field(default=None, ge=0)
    percentile_75: float | None = Field(default=None, ge=0)
    disclosed_postings: int = Field(ge=0)
    total_postings: int = Field(ge=0)
    disclosure_rate_percent: float = Field(ge=0, le=100)


class MarketRecommendations(BaseModel):
    suggested_job_title: str
    salary_min: float | None = Field(default=None, ge=0)
    salary_max: float | None = Field(default=None, ge=0)
    currency: str
    pay_period: str
    top_skills: list[str]


class HiringOutlookAssessment(BaseModel):
    outlook: HiringOutlook
    explanation: str


class RunNotes(BaseModel):
    questions_asked: list[str] = Field(default_factory=list)
    answers_received: dict[str, str] = Field(default_factory=dict)
    postings_analyzed: int = Field(ge=0)
    assumptions: list[str] = Field(default_factory=list)


class MarketBrief(BaseModel):
    summary: str = Field(description="Two or three sentences summarizing the market")
    insights: list[MarketInsight]
    salary_statistics: SalaryStatistics
    skill_demand: list[SkillDemand]
    recommendations: MarketRecommendations
    hiring_outlook: HiringOutlookAssessment
    run_notes: RunNotes
