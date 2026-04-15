"""
API routes for individual agent endpoints.

Each endpoint:
- Accepts a JSON body matching the agent's input schema
- Delegates to AgentService
- Returns a standardized AgentResponse
"""

from fastapi import APIRouter, Request, HTTPException
import structlog

from app.schemas.common import AgentResponse
from app.schemas.requirement import RequirementInput, RequirementOutput
from app.schemas.testcase import TestCaseInput, TestCaseOutput
from app.schemas.bdd import BDDInput, BDDOutput
from app.schemas.automation import AutomationInput, AutomationOutput
from app.schemas.insights import InsightsInput, InsightsOutput

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/agent", tags=["Agents"])


def _get_agent_service(request: Request):
    """Extract AgentService from app state."""
    return request.app.state.agent_service


# ── Requirement Agent ───────────────────────────────────────

@router.post(
    "/requirement",
    response_model=AgentResponse[RequirementOutput],
    summary="Extract requirements from a user story",
    description="Analyzes a user story and extracts structured requirements with acceptance criteria.",
)
async def run_requirement_agent(
    input_data: RequirementInput,
    request: Request,
):
    service = _get_agent_service(request)
    result = await service.run_requirement(input_data)
    if not result.success:
        raise HTTPException(status_code=500, detail=result.error)
    return result


# ── TestCase Agent ──────────────────────────────────────────

@router.post(
    "/testcase",
    response_model=AgentResponse[TestCaseOutput],
    summary="Generate test cases from requirements",
    description="Creates detailed test cases with steps from structured requirements.",
)
async def run_testcase_agent(
    input_data: TestCaseInput,
    request: Request,
):
    service = _get_agent_service(request)
    result = await service.run_testcase(input_data)
    if not result.success:
        raise HTTPException(status_code=500, detail=result.error)
    return result


# ── BDD Agent ──────────────────────────────────────────────

@router.post(
    "/bdd",
    response_model=AgentResponse[BDDOutput],
    summary="Convert test cases to BDD scenarios",
    description="Generates Gherkin BDD scenarios from test cases.",
)
async def run_bdd_agent(
    input_data: BDDInput,
    request: Request,
):
    service = _get_agent_service(request)
    result = await service.run_bdd(input_data)
    if not result.success:
        raise HTTPException(status_code=500, detail=result.error)
    return result


# ── Automation Agent ────────────────────────────────────────

@router.post(
    "/automation",
    response_model=AgentResponse[AutomationOutput],
    summary="Generate automation scripts from BDD scenarios",
    description="Creates executable test automation scripts. Optionally scans a repo for framework detection.",
)
async def run_automation_agent(
    input_data: AutomationInput,
    request: Request,
):
    service = _get_agent_service(request)
    result = await service.run_automation(input_data)
    if not result.success:
        raise HTTPException(status_code=500, detail=result.error)
    return result


# ── Insights Agent ──────────────────────────────────────────

@router.post(
    "/insights",
    response_model=AgentResponse[InsightsOutput],
    summary="Analyze content for quality insights",
    description="Provides risk analysis, coverage assessment, and improvement recommendations.",
)
async def run_insights_agent(
    input_data: InsightsInput,
    request: Request,
):
    service = _get_agent_service(request)
    result = await service.run_insights(input_data)
    if not result.success:
        raise HTTPException(status_code=500, detail=result.error)
    return result
