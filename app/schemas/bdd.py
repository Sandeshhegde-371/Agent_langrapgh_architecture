"""
Schemas for the BDDAgent.
"""

from pydantic import BaseModel, Field


class BDDInput(BaseModel):
    """Input for BDD scenario generation."""
    test_cases: list[dict] = Field(
        ...,
        description="List of test cases (from TestCaseAgent output)",
    )
    framework: str = Field(
        "cucumber",
        description="BDD framework: cucumber, behave, pytest-bdd",
    )


class BDDStep(BaseModel):
    """A single BDD step (Given/When/Then)."""
    keyword: str = Field(..., description="Step keyword: Given, When, Then, And, But")
    text: str = Field(..., description="Step description")


class BDDScenario(BaseModel):
    """A single BDD scenario in Gherkin format."""
    id: str = Field(..., description="Unique scenario ID (e.g., BDD-001)")
    feature: str = Field(..., description="Feature name")
    scenario_title: str = Field(..., description="Scenario title")
    tags: list[str] = Field(default_factory=list, description="Scenario tags (e.g., @smoke, @regression)")
    steps: list[BDDStep] = Field(default_factory=list, description="Gherkin steps")
    test_case_id: str = Field(..., description="Linked test case ID")
    gherkin_text: str = Field("", description="Complete Gherkin scenario as text")


class BDDOutput(BaseModel):
    """Output from BDD scenario generation."""
    scenarios: list[BDDScenario] = Field(default_factory=list, description="Generated BDD scenarios")
    feature_file_content: str = Field("", description="Complete .feature file content")
    summary: str = Field("", description="Summary of BDD coverage")
    total_count: int = Field(0, description="Total number of scenarios")
