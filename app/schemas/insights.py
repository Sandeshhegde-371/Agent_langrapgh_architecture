"""
Schemas for the InsightsAgent.
"""

from pydantic import BaseModel, Field


class InsightsInput(BaseModel):
    """Input for insights analysis."""
    content: str = Field(
        ...,
        description="Content to analyze (requirements, test cases, code, etc.)",
        min_length=10,
    )
    context_type: str = Field(
        "general",
        description="Type of content: requirements, test_cases, bdd_scenarios, automation_scripts, general",
    )
    focus_areas: list[str] = Field(
        default_factory=list,
        description="Specific areas to focus analysis on (e.g., coverage gaps, risk areas)",
    )


class Insight(BaseModel):
    """A single insight/recommendation."""
    id: str = Field(..., description="Unique insight ID (e.g., INS-001)")
    category: str = Field(
        ...,
        description="Insight category: coverage_gap, risk, improvement, best_practice, warning",
    )
    severity: str = Field(
        "medium",
        description="Severity: critical, high, medium, low, info",
    )
    title: str = Field(..., description="Short insight title")
    description: str = Field(..., description="Detailed insight description")
    recommendation: str = Field("", description="Actionable recommendation")
    affected_items: list[str] = Field(
        default_factory=list,
        description="IDs of affected requirements/test cases/scenarios",
    )


class InsightsOutput(BaseModel):
    """Output from insights analysis."""
    insights: list[Insight] = Field(default_factory=list, description="Generated insights")
    summary: str = Field("", description="Executive summary of findings")
    total_count: int = Field(0, description="Total number of insights")
    risk_score: float = Field(
        0.0,
        description="Overall risk score (0.0 = low risk, 10.0 = critical risk)",
        ge=0.0,
        le=10.0,
    )
    coverage_score: float = Field(
        0.0,
        description="Estimated test coverage score (0-100%)",
        ge=0.0,
        le=100.0,
    )
