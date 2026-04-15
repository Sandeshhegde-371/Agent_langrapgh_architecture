"""
PipelineService — orchestrates the full LangGraph pipeline.

Wraps the compiled LangGraph graph and provides a clean interface
for running the full Requirement → TestCase → BDD → Automation pipeline.
"""

import time
from datetime import datetime
from typing import Optional

import structlog

from app.core.prompt_loader import PromptLoader
from app.core.ollama_client import OllamaClient
from app.core.logging import request_id_var

from app.graphs.pipeline_graph import build_pipeline_graph, PipelineState
from app.schemas.common import AgentResponse
from app.schemas.pipeline import PipelineInput, PipelineOutput
from app.schemas.requirement import RequirementOutput
from app.schemas.testcase import TestCaseOutput
from app.schemas.bdd import BDDOutput
from app.schemas.automation import AutomationOutput

logger = structlog.get_logger(__name__)


class PipelineService:
    """
    Service layer for the full pipeline execution.
    
    Manages the LangGraph compiled graph and converts
    between API schemas and internal pipeline state.
    """

    def __init__(self, prompt_loader: PromptLoader, ollama_client: OllamaClient):
        self._prompt_loader = prompt_loader
        self._ollama_client = ollama_client
        self._graph = None

    @property
    def graph(self):
        """Lazy-build and cache the compiled pipeline graph."""
        if self._graph is None:
            self._graph = build_pipeline_graph(
                self._prompt_loader, self._ollama_client
            )
        return self._graph

    async def run_full_pipeline(
        self, input_data: PipelineInput
    ) -> AgentResponse[PipelineOutput]:
        """
        Execute the complete pipeline.
        
        Converts PipelineInput → PipelineState, runs the LangGraph graph,
        then converts the final state → PipelineOutput.
        """
        start = time.perf_counter()
        rid = request_id_var.get()

        logger.info(
            "pipeline_start",
            story_length=len(input_data.story),
            repo_path=input_data.repo_path,
        )

        try:
            # Build initial state
            initial_state: PipelineState = {
                "story": input_data.story,
                "context": input_data.context,
                "repo_path": input_data.repo_path,
                "target_framework": input_data.target_framework,
                "language": input_data.language,
                "bdd_framework": input_data.bdd_framework,
                "stages_completed": [],
                "errors": [],
                "stage_durations": {},
            }

            # Execute the graph
            final_state = await self.graph.ainvoke(initial_state)

            total_duration = round((time.perf_counter() - start) * 1000, 2)

            # Build output
            output = PipelineOutput(
                requirements=self._parse_stage(
                    final_state.get("requirement_output"), RequirementOutput
                ),
                test_cases=self._parse_stage(
                    final_state.get("testcase_output"), TestCaseOutput
                ),
                bdd_scenarios=self._parse_stage(
                    final_state.get("bdd_output"), BDDOutput
                ),
                automation_scripts=self._parse_stage(
                    final_state.get("automation_output"), AutomationOutput
                ),
                stages_completed=final_state.get("stages_completed", []),
                total_duration_ms=total_duration,
                pipeline_summary=self._build_summary(final_state, total_duration),
            )

            errors = final_state.get("errors", [])
            success = len(errors) == 0

            logger.info(
                "pipeline_complete",
                stages_completed=output.stages_completed,
                total_duration_ms=total_duration,
                success=success,
                errors=errors if errors else None,
            )

            return AgentResponse(
                request_id=rid,
                agent="pipeline",
                timestamp=datetime.utcnow(),
                duration_ms=total_duration,
                data=output,
                success=success,
                error="; ".join(errors) if errors else None,
            )

        except Exception as e:
            total_duration = round((time.perf_counter() - start) * 1000, 2)
            logger.error("pipeline_failed", error=str(e), duration_ms=total_duration)
            return AgentResponse(
                request_id=rid,
                agent="pipeline",
                timestamp=datetime.utcnow(),
                duration_ms=total_duration,
                data=None,
                success=False,
                error=str(e),
            )

    def _parse_stage(self, data: Optional[dict], model_class):
        """Safely parse a stage output dict into its Pydantic model."""
        if data is None:
            return None
        try:
            return model_class(**data)
        except Exception as e:
            logger.warning(
                "stage_parse_warning",
                model=model_class.__name__,
                error=str(e),
            )
            return None

    def _build_summary(self, state: dict, total_ms: float) -> str:
        """Build a human-readable pipeline summary."""
        completed = state.get("stages_completed", [])
        errors = state.get("errors", [])
        durations = state.get("stage_durations", {})

        parts = [f"Pipeline completed {len(completed)}/4 stages in {total_ms:.0f}ms."]

        if durations:
            timing = ", ".join(
                f"{stage}: {ms:.0f}ms" for stage, ms in durations.items()
            )
            parts.append(f"Stage timings: {timing}")

        if errors:
            parts.append(f"Errors: {'; '.join(errors)}")

        return " ".join(parts)
