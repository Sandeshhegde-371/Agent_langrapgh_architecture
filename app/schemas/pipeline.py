"""
Schemas for the full pipeline (Requirement → TestCase → BDD → Automation).
"""

from typing import Optional
from pydantic import BaseModel, Field

from .requirement import RequirementOutput
from .testcase import TestCaseOutput
from .bdd import BDDOutput
from .automation import AutomationOutput


class PipelineInput(BaseModel):
    """Input for the full pipeline."""
    story: str = Field(
        ...,
        description="User story or feature description",
        min_length=10,
    )
    context: str = Field("", description="Optional project context")
    repo_path: Optional[str] = Field(
        None,
        description="Path to project repository for automation framework detection",
    )
    target_framework: str = Field("auto", description="Target automation framework")
    language: str = Field("python", description="Target programming language")
    bdd_framework: str = Field("cucumber", description="BDD framework to use")


class PipelineOutput(BaseModel):
    """Aggregated output from the full pipeline."""
    requirements: Optional[RequirementOutput] = Field(None, description="Stage 1: Extracted requirements")
    test_cases: Optional[TestCaseOutput] = Field(None, description="Stage 2: Generated test cases")
    bdd_scenarios: Optional[BDDOutput] = Field(None, description="Stage 3: BDD scenarios")
    automation_scripts: Optional[AutomationOutput] = Field(None, description="Stage 4: Automation scripts")
    pipeline_summary: str = Field("", description="Overall pipeline execution summary")
    stages_completed: list[str] = Field(default_factory=list, description="List of completed stage names")
    total_duration_ms: float = Field(0.0, description="Total pipeline execution time")
