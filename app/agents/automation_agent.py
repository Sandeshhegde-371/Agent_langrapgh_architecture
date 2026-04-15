"""
AutomationAgent — generates automation scripts from BDD scenarios.

Calls RepoAgent internally to detect project framework before generating scripts.

Prompt file: /prompts/automation_agent.txt
"""

import json

from app.schemas.automation import (
    AutomationInput,
    AutomationOutput,
    AutomationScript,
)
from app.tools.repo_agent import RepoAgent
from .base_agent import BaseAgent

import structlog

logger = structlog.get_logger(__name__)


class AutomationAgent(BaseAgent[AutomationInput, AutomationOutput]):
    agent_name = "automation_agent"

    def __init__(self, prompt_loader, ollama_client):
        super().__init__(prompt_loader, ollama_client)
        self._repo_agent = RepoAgent()

    async def run(self, input_data: AutomationInput) -> AutomationOutput:
        """
        Override run() to inject repo metadata before calling the LLM.
        
        If a repo_path is provided, RepoAgent scans it first and the
        results are appended to the user input for context-enriched generation.
        """
        # Enrich input with repo metadata if path is provided
        repo_metadata = None
        if input_data.repo_path:
            try:
                repo_metadata = await self._repo_agent.get_repo_metadata(
                    input_data.repo_path
                )
                logger.info(
                    "repo_metadata_enriched",
                    repo_path=input_data.repo_path,
                    detected_framework=repo_metadata.get("detected_framework", "unknown"),
                )
            except Exception as e:
                logger.warning(
                    "repo_scan_failed",
                    repo_path=input_data.repo_path,
                    error=str(e),
                )

        # Store metadata for use in format_input
        self._current_repo_metadata = repo_metadata

        # Run the standard pipeline
        output = await super().run(input_data)

        # Attach repo metadata to output
        if repo_metadata:
            output.repo_metadata = repo_metadata
            output.detected_framework = repo_metadata.get("detected_framework", "")

        return output

    def format_input(self, input_data: AutomationInput) -> str:
        parts = [
            "BDD Scenarios:",
            json.dumps(input_data.scenarios, indent=2),
            f"\nTarget Framework: {input_data.target_framework}",
            f"Target Language: {input_data.language}",
        ]

        # Append repo context if available
        repo_meta = getattr(self, "_current_repo_metadata", None)
        if repo_meta:
            parts.append(f"\nRepository Analysis:")
            parts.append(json.dumps(repo_meta, indent=2))

        return "\n".join(parts)

    def parse_output(self, raw_response: str) -> AutomationOutput:
        data = self._try_parse_json(raw_response)

        if "raw_response" in data and "scripts" not in data:
            return AutomationOutput(
                scripts=[
                    AutomationScript(
                        id="AUTO-001",
                        filename="test_generated.py",
                        scenario_id="BDD-001",
                        framework="pytest",
                        language="python",
                        code=data["raw_response"],
                    )
                ],
                summary="Auto-extracted from unstructured LLM response",
                total_count=1,
            )

        scripts = []
        for idx, sc in enumerate(data.get("scripts", []), 1):
            scripts.append(
                AutomationScript(
                    id=sc.get("id", f"AUTO-{idx:03d}"),
                    filename=sc.get("filename", f"test_{idx}.py"),
                    scenario_id=sc.get("scenario_id", f"BDD-{idx:03d}"),
                    framework=sc.get("framework", "pytest"),
                    language=sc.get("language", "python"),
                    code=sc.get("code", ""),
                    dependencies=sc.get("dependencies", []),
                    setup_instructions=sc.get("setup_instructions", ""),
                )
            )

        return AutomationOutput(
            scripts=scripts,
            summary=data.get("summary", ""),
            total_count=len(scripts),
        )
