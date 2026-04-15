"""
Schemas for the AutomationAgent.
"""

from pydantic import BaseModel, Field
from typing import Optional


class AutomationInput(BaseModel):
    """Input for automation script generation."""
    scenarios: list[dict] = Field(
        ...,
        description="List of BDD scenarios (from BDDAgent output)",
    )
    repo_path: Optional[str] = Field(
        None,
        description="Path to the project repository for framework detection",
    )
    target_framework: str = Field(
        "auto",
        description="Target automation framework (auto-detect, selenium, playwright, cypress, pytest)",
    )
    language: str = Field(
        "python",
        description="Target programming language for scripts",
    )


class AutomationScript(BaseModel):
    """A single automation script."""
    id: str = Field(..., description="Unique script ID (e.g., AUTO-001)")
    filename: str = Field(..., description="Suggested filename (e.g., test_login.py)")
    scenario_id: str = Field(..., description="Linked BDD scenario ID")
    framework: str = Field(..., description="Automation framework used")
    language: str = Field(..., description="Programming language")
    code: str = Field(..., description="Complete automation script code")
    dependencies: list[str] = Field(
        default_factory=list,
        description="Required dependencies / packages",
    )
    setup_instructions: str = Field(
        "",
        description="Setup instructions for running the script",
    )


class AutomationOutput(BaseModel):
    """Output from automation script generation."""
    scripts: list[AutomationScript] = Field(
        default_factory=list,
        description="Generated automation scripts",
    )
    summary: str = Field("", description="Summary of automation coverage")
    total_count: int = Field(0, description="Total number of scripts generated")
    detected_framework: str = Field("", description="Framework detected from repo analysis")
    repo_metadata: Optional[dict] = Field(None, description="Repository metadata if repo_path was provided")
