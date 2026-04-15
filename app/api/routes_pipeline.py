"""
API routes for pipeline endpoints.
"""

from fastapi import APIRouter, Request, HTTPException
import structlog

from app.schemas.common import AgentResponse
from app.schemas.pipeline import PipelineInput, PipelineOutput

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/pipeline", tags=["Pipeline"])


def _get_pipeline_service(request: Request):
    """Extract PipelineService from app state."""
    return request.app.state.pipeline_service


@router.post(
    "/full",
    response_model=AgentResponse[PipelineOutput],
    summary="Run full agent pipeline",
    description=(
        "Executes the complete pipeline: "
        "Requirement → TestCase → BDD → Automation. "
        "Each stage feeds its output to the next."
    ),
)
async def run_full_pipeline(
    input_data: PipelineInput,
    request: Request,
):
    service = _get_pipeline_service(request)
    result = await service.run_full_pipeline(input_data)
    if not result.success:
        raise HTTPException(status_code=500, detail=result.error)
    return result
