"""
LangGraph Pipeline — full agent workflow graph.

Pipeline: Requirement → TestCase → BDD → Automation

Each node wraps the corresponding agent's run() method.
State flows through all stages, accumulating results.

Usage:
    from app.graphs.pipeline_graph import build_pipeline_graph
    
    graph = build_pipeline_graph(prompt_loader, ollama_client)
    result = await graph.ainvoke(initial_state)
"""

from typing import Any, Optional, TypedDict
import json
import time

from langgraph.graph import StateGraph, END
import structlog

from app.core.prompt_loader import PromptLoader
from app.core.ollama_client import OllamaClient
from app.agents.requirement_agent import RequirementAgent
from app.agents.testcase_agent import TestCaseAgent
from app.agents.bdd_agent import BDDAgent
from app.agents.automation_agent import AutomationAgent
from app.schemas.requirement import RequirementInput
from app.schemas.testcase import TestCaseInput
from app.schemas.bdd import BDDInput
from app.schemas.automation import AutomationInput

logger = structlog.get_logger(__name__)


# ── Pipeline State ──────────────────────────────────────────
class PipelineState(TypedDict, total=False):
    """State that flows through the pipeline graph."""
    # Input
    story: str
    context: str
    repo_path: Optional[str]
    target_framework: str
    language: str
    bdd_framework: str

    # Stage outputs (populated as pipeline progresses)
    requirement_output: Optional[dict]
    testcase_output: Optional[dict]
    bdd_output: Optional[dict]
    automation_output: Optional[dict]

    # Metadata
    stages_completed: list[str]
    errors: list[str]
    stage_durations: dict[str, float]


def build_pipeline_graph(
    prompt_loader: PromptLoader,
    ollama_client: OllamaClient,
) -> Any:
    """
    Build and compile the LangGraph pipeline.
    
    Creates a linear graph: requirement → testcase → bdd → automation
    Each node is an async function wrapping the corresponding agent.
    
    Args:
        prompt_loader: Shared PromptLoader instance.
        ollama_client: Shared OllamaClient instance.
        
    Returns:
        Compiled LangGraph runnable.
    """
    # Initialize agents
    req_agent = RequirementAgent(prompt_loader, ollama_client)
    tc_agent = TestCaseAgent(prompt_loader, ollama_client)
    bdd_agent = BDDAgent(prompt_loader, ollama_client)
    auto_agent = AutomationAgent(prompt_loader, ollama_client)

    # ── Node functions ──────────────────────────────────────

    async def requirement_node(state: PipelineState) -> dict:
        """Stage 1: Extract requirements from user story."""
        start = time.perf_counter()
        try:
            input_data = RequirementInput(
                story=state["story"],
                context=state.get("context", ""),
            )
            output = await req_agent.run(input_data)
            duration = round((time.perf_counter() - start) * 1000, 2)

            completed = state.get("stages_completed", [])
            completed.append("requirement")
            durations = state.get("stage_durations", {})
            durations["requirement"] = duration

            logger.info("pipeline_stage_complete", stage="requirement", duration_ms=duration)
            return {
                "requirement_output": output.model_dump(),
                "stages_completed": completed,
                "stage_durations": durations,
            }
        except Exception as e:
            errors = state.get("errors", [])
            errors.append(f"requirement: {str(e)}")
            logger.error("pipeline_stage_failed", stage="requirement", error=str(e))
            return {"errors": errors}

    async def testcase_node(state: PipelineState) -> dict:
        """Stage 2: Generate test cases from requirements."""
        start = time.perf_counter()
        try:
            req_output = state.get("requirement_output")
            if not req_output:
                raise ValueError("No requirement output from previous stage")

            input_data = TestCaseInput(
                requirements=req_output.get("requirements", []),
            )
            output = await tc_agent.run(input_data)
            duration = round((time.perf_counter() - start) * 1000, 2)

            completed = state.get("stages_completed", [])
            completed.append("testcase")
            durations = state.get("stage_durations", {})
            durations["testcase"] = duration

            logger.info("pipeline_stage_complete", stage="testcase", duration_ms=duration)
            return {
                "testcase_output": output.model_dump(),
                "stages_completed": completed,
                "stage_durations": durations,
            }
        except Exception as e:
            errors = state.get("errors", [])
            errors.append(f"testcase: {str(e)}")
            logger.error("pipeline_stage_failed", stage="testcase", error=str(e))
            return {"errors": errors}

    async def bdd_node(state: PipelineState) -> dict:
        """Stage 3: Convert test cases to BDD scenarios."""
        start = time.perf_counter()
        try:
            tc_output = state.get("testcase_output")
            if not tc_output:
                raise ValueError("No testcase output from previous stage")

            input_data = BDDInput(
                test_cases=tc_output.get("test_cases", []),
                framework=state.get("bdd_framework", "cucumber"),
            )
            output = await bdd_agent.run(input_data)
            duration = round((time.perf_counter() - start) * 1000, 2)

            completed = state.get("stages_completed", [])
            completed.append("bdd")
            durations = state.get("stage_durations", {})
            durations["bdd"] = duration

            logger.info("pipeline_stage_complete", stage="bdd", duration_ms=duration)
            return {
                "bdd_output": output.model_dump(),
                "stages_completed": completed,
                "stage_durations": durations,
            }
        except Exception as e:
            errors = state.get("errors", [])
            errors.append(f"bdd: {str(e)}")
            logger.error("pipeline_stage_failed", stage="bdd", error=str(e))
            return {"errors": errors}

    async def automation_node(state: PipelineState) -> dict:
        """Stage 4: Generate automation scripts from BDD scenarios."""
        start = time.perf_counter()
        try:
            bdd_output = state.get("bdd_output")
            if not bdd_output:
                raise ValueError("No BDD output from previous stage")

            input_data = AutomationInput(
                scenarios=bdd_output.get("scenarios", []),
                repo_path=state.get("repo_path"),
                target_framework=state.get("target_framework", "auto"),
                language=state.get("language", "python"),
            )
            output = await auto_agent.run(input_data)
            duration = round((time.perf_counter() - start) * 1000, 2)

            completed = state.get("stages_completed", [])
            completed.append("automation")
            durations = state.get("stage_durations", {})
            durations["automation"] = duration

            logger.info("pipeline_stage_complete", stage="automation", duration_ms=duration)
            return {
                "automation_output": output.model_dump(),
                "stages_completed": completed,
                "stage_durations": durations,
            }
        except Exception as e:
            errors = state.get("errors", [])
            errors.append(f"automation: {str(e)}")
            logger.error("pipeline_stage_failed", stage="automation", error=str(e))
            return {"errors": errors}

    # ── Build Graph ─────────────────────────────────────────
    graph = StateGraph(PipelineState)

    graph.add_node("requirement", requirement_node)
    graph.add_node("testcase", testcase_node)
    graph.add_node("bdd", bdd_node)
    graph.add_node("automation", automation_node)

    graph.set_entry_point("requirement")
    graph.add_edge("requirement", "testcase")
    graph.add_edge("testcase", "bdd")
    graph.add_edge("bdd", "automation")
    graph.add_edge("automation", END)

    compiled = graph.compile()
    logger.info("pipeline_graph_compiled", nodes=4, edges=4)

    return compiled
