"""
BDDAgent — converts test cases into BDD/Gherkin scenarios.

Prompt file: /prompts/bdd_agent.txt
"""

import json

from app.schemas.bdd import BDDInput, BDDOutput, BDDScenario, BDDStep
from .base_agent import BaseAgent


class BDDAgent(BaseAgent[BDDInput, BDDOutput]):
    agent_name = "bdd_agent"

    def format_input(self, input_data: BDDInput) -> str:
        parts = [
            "Test Cases:",
            json.dumps(input_data.test_cases, indent=2),
            f"\nTarget BDD Framework: {input_data.framework}",
            "\nGenerate Gherkin scenarios for each test case.",
        ]
        return "\n".join(parts)

    def parse_output(self, raw_response: str) -> BDDOutput:
        data = self._try_parse_json(raw_response)

        if "raw_response" in data and "scenarios" not in data:
            return BDDOutput(
                scenarios=[
                    BDDScenario(
                        id="BDD-001",
                        feature="Generated Feature",
                        scenario_title="Generated Scenario",
                        steps=[
                            BDDStep(keyword="Given", text="the system is ready"),
                            BDDStep(keyword="When", text="the action is performed"),
                            BDDStep(keyword="Then", text="the expected result is observed"),
                        ],
                        test_case_id="TC-001",
                        gherkin_text=data["raw_response"],
                    )
                ],
                feature_file_content=data["raw_response"],
                summary="Auto-extracted from unstructured LLM response",
                total_count=1,
            )

        scenarios = []
        for idx, sc in enumerate(data.get("scenarios", []), 1):
            steps = []
            for step in sc.get("steps", []):
                steps.append(
                    BDDStep(
                        keyword=step.get("keyword", "Given"),
                        text=step.get("text", ""),
                    )
                )

            scenarios.append(
                BDDScenario(
                    id=sc.get("id", f"BDD-{idx:03d}"),
                    feature=sc.get("feature", "Unnamed Feature"),
                    scenario_title=sc.get("scenario_title", "Unnamed Scenario"),
                    tags=sc.get("tags", []),
                    steps=steps,
                    test_case_id=sc.get("test_case_id", f"TC-{idx:03d}"),
                    gherkin_text=sc.get("gherkin_text", ""),
                )
            )

        return BDDOutput(
            scenarios=scenarios,
            feature_file_content=data.get("feature_file_content", ""),
            summary=data.get("summary", ""),
            total_count=len(scenarios),
        )
