"""
RequirementAgent — extracts structured requirements from user stories.

Prompt file: /prompts/requirement_agent.txt
"""

import json

from app.schemas.requirement import RequirementInput, RequirementOutput, Requirement
from .base_agent import BaseAgent


class RequirementAgent(BaseAgent[RequirementInput, RequirementOutput]):
    agent_name = "requirement_agent"

    def format_input(self, input_data: RequirementInput) -> str:
        parts = [f"User Story:\n{input_data.story}"]
        if input_data.context:
            parts.append(f"\nAdditional Context:\n{input_data.context}")
        return "\n".join(parts)

    def parse_output(self, raw_response: str) -> RequirementOutput:
        data = self._try_parse_json(raw_response)

        if "raw_response" in data and "requirements" not in data:
            # Fallback: wrap raw text as a single requirement
            return RequirementOutput(
                requirements=[
                    Requirement(
                        id="REQ-001",
                        title="Extracted Requirement",
                        description=data["raw_response"],
                        type="functional",
                        priority="medium",
                    )
                ],
                summary="Auto-extracted from unstructured LLM response",
                total_count=1,
            )

        requirements = []
        for idx, req in enumerate(data.get("requirements", []), 1):
            requirements.append(
                Requirement(
                    id=req.get("id", f"REQ-{idx:03d}"),
                    title=req.get("title", "Untitled"),
                    description=req.get("description", ""),
                    type=req.get("type", "functional"),
                    priority=req.get("priority", "medium"),
                    acceptance_criteria=req.get("acceptance_criteria", []),
                )
            )

        return RequirementOutput(
            requirements=requirements,
            summary=data.get("summary", ""),
            total_count=len(requirements),
        )
