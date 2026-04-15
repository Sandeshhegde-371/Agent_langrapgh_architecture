"""
AgentService — orchestration layer between API and individual agents.

Keeps API routes thin. Handles:
- Agent instantiation (lazy, cached)
- Input validation
- Response wrapping with metadata
- Error handling
"""

import time
from datetime import datetime
from typing import Optional

import structlog

from app.core.prompt_loader import PromptLoader
from app.core.ollama_client import OllamaClient
from app.core.logging import request_id_var

from app.agents.requirement_agent import RequirementAgent
from app.agents.testcase_agent import TestCaseAgent
from app.agents.bdd_agent import BDDAgent
from app.agents.automation_agent import AutomationAgent
from app.agents.insights_agent import InsightsAgent

from app.schemas.common import AgentResponse
from app.schemas.requirement import RequirementInput, RequirementOutput
from app.schemas.testcase import TestCaseInput, TestCaseOutput
from app.schemas.bdd import BDDInput, BDDOutput
from app.schemas.automation import AutomationInput, AutomationOutput
from app.schemas.insights import InsightsInput, InsightsOutput

logger = structlog.get_logger(__name__)


class AgentService:
    """
    Service layer for individual agent execution.
    
    Manages agent lifecycle and provides a clean interface
    for API routes to call agents without knowing internals.
    """

    def __init__(self, prompt_loader: PromptLoader, ollama_client: OllamaClient):
        self._prompt_loader = prompt_loader
        self._ollama_client = ollama_client

        # Lazy-initialized agent instances
        self._requirement_agent: Optional[RequirementAgent] = None
        self._testcase_agent: Optional[TestCaseAgent] = None
        self._bdd_agent: Optional[BDDAgent] = None
        self._automation_agent: Optional[AutomationAgent] = None
        self._insights_agent: Optional[InsightsAgent] = None

    # ── Agent accessors (lazy init) ─────────────────────────

    @property
    def requirement_agent(self) -> RequirementAgent:
        if self._requirement_agent is None:
            self._requirement_agent = RequirementAgent(
                self._prompt_loader, self._ollama_client
            )
        return self._requirement_agent

    @property
    def testcase_agent(self) -> TestCaseAgent:
        if self._testcase_agent is None:
            self._testcase_agent = TestCaseAgent(
                self._prompt_loader, self._ollama_client
            )
        return self._testcase_agent

    @property
    def bdd_agent(self) -> BDDAgent:
        if self._bdd_agent is None:
            self._bdd_agent = BDDAgent(
                self._prompt_loader, self._ollama_client
            )
        return self._bdd_agent

    @property
    def automation_agent(self) -> AutomationAgent:
        if self._automation_agent is None:
            self._automation_agent = AutomationAgent(
                self._prompt_loader, self._ollama_client
            )
        return self._automation_agent

    @property
    def insights_agent(self) -> InsightsAgent:
        if self._insights_agent is None:
            self._insights_agent = InsightsAgent(
                self._prompt_loader, self._ollama_client
            )
        return self._insights_agent

    # ── Public methods ──────────────────────────────────────

    async def run_requirement(
        self, input_data: RequirementInput
    ) -> AgentResponse[RequirementOutput]:
        return await self._execute_agent(
            agent=self.requirement_agent,
            agent_name="requirement_agent",
            input_data=input_data,
        )

    async def run_testcase(
        self, input_data: TestCaseInput
    ) -> AgentResponse[TestCaseOutput]:
        return await self._execute_agent(
            agent=self.testcase_agent,
            agent_name="testcase_agent",
            input_data=input_data,
        )

    async def run_bdd(
        self, input_data: BDDInput
    ) -> AgentResponse[BDDOutput]:
        return await self._execute_agent(
            agent=self.bdd_agent,
            agent_name="bdd_agent",
            input_data=input_data,
        )

    async def run_automation(
        self, input_data: AutomationInput
    ) -> AgentResponse[AutomationOutput]:
        return await self._execute_agent(
            agent=self.automation_agent,
            agent_name="automation_agent",
            input_data=input_data,
        )

    async def run_insights(
        self, input_data: InsightsInput
    ) -> AgentResponse[InsightsOutput]:
        return await self._execute_agent(
            agent=self.insights_agent,
            agent_name="insights_agent",
            input_data=input_data,
        )

    # ── Private helpers ─────────────────────────────────────

    async def _execute_agent(self, agent, agent_name: str, input_data):
        """Execute an agent and wrap the result in AgentResponse."""
        start = time.perf_counter()
        rid = request_id_var.get()

        try:
            output = await agent.run(input_data)
            duration_ms = round((time.perf_counter() - start) * 1000, 2)

            return AgentResponse(
                request_id=rid,
                agent=agent_name,
                timestamp=datetime.utcnow(),
                duration_ms=duration_ms,
                data=output,
                success=True,
            )

        except Exception as e:
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            logger.error(
                "agent_service_error",
                agent=agent_name,
                error=str(e),
                duration_ms=duration_ms,
            )
            return AgentResponse(
                request_id=rid,
                agent=agent_name,
                timestamp=datetime.utcnow(),
                duration_ms=duration_ms,
                data=None,
                success=False,
                error=str(e),
            )
