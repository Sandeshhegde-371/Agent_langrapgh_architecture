"""
Schemas for the TestCaseAgent.
"""

from pydantic import BaseModel, Field


class TestCaseInput(BaseModel):
    """Input for test case generation."""
    requirements: list[dict] = Field(
        ...,
        description="List of requirements (from RequirementAgent output)",
    )
    test_types: list[str] = Field(
        default_factory=lambda: ["positive", "negative", "edge"],
        description="Types of test cases to generate",
    )


class TestStep(BaseModel):
    """A single test step."""
    step_number: int = Field(..., description="Step sequence number")
    action: str = Field(..., description="Action to perform")
    expected_result: str = Field(..., description="Expected outcome")


class TestCase(BaseModel):
    """A single test case."""
    id: str = Field(..., description="Unique test case ID (e.g., TC-001)")
    title: str = Field(..., description="Test case title")
    description: str = Field(..., description="Test case description")
    requirement_id: str = Field(..., description="Linked requirement ID")
    type: str = Field("functional", description="Test type: functional, integration, e2e, performance")
    priority: str = Field("medium", description="Priority: high, medium, low")
    preconditions: list[str] = Field(default_factory=list, description="Prerequisites")
    steps: list[TestStep] = Field(default_factory=list, description="Test steps")
    expected_result: str = Field("", description="Overall expected result")
    test_data: str = Field("", description="Required test data")


class TestCaseOutput(BaseModel):
    """Output from test case generation."""
    test_cases: list[TestCase] = Field(default_factory=list, description="Generated test cases")
    summary: str = Field("", description="Summary of test coverage")
    total_count: int = Field(0, description="Total number of test cases")
    coverage_by_requirement: dict[str, int] = Field(
        default_factory=dict,
        description="Number of test cases per requirement ID",
    )
