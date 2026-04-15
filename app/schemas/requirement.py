"""
Schemas for the RequirementAgent.
"""

from pydantic import BaseModel, Field


class RequirementInput(BaseModel):
    """Input for requirement analysis."""
    story: str = Field(
        ...,
        description="User story or feature description to analyze",
        min_length=10,
        examples=["As a user, I want to login with email and password so that I can access my dashboard."],
    )
    context: str = Field(
        "",
        description="Optional additional context (project type, tech stack, etc.)",
    )


class Requirement(BaseModel):
    """A single extracted requirement."""
    id: str = Field(..., description="Unique requirement ID (e.g., REQ-001)")
    title: str = Field(..., description="Short requirement title")
    description: str = Field(..., description="Detailed requirement description")
    type: str = Field(
        "functional",
        description="Requirement type: functional, non-functional, technical",
    )
    priority: str = Field(
        "medium",
        description="Priority: high, medium, low",
    )
    acceptance_criteria: list[str] = Field(
        default_factory=list,
        description="List of acceptance criteria",
    )


class RequirementOutput(BaseModel):
    """Output from requirement analysis."""
    requirements: list[Requirement] = Field(
        default_factory=list,
        description="Extracted requirements",
    )
    summary: str = Field("", description="Brief summary of the analysis")
    total_count: int = Field(0, description="Total number of requirements extracted")
