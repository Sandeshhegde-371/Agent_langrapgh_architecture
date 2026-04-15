"""
TestCaseAgent — generates test cases from requirements.

Prompt file: /prompts/testcase_agent.txt
"""

import json

from app.schemas.testcase import TestCaseInput, TestCaseOutput, TestCase, TestStep
from .base_agent import BaseAgent


class TestCaseAgent(BaseAgent[TestCaseInput, TestCaseOutput]):
    agent_name = "testcase_agent"

    def format_input(self, input_data: TestCaseInput) -> str:
        parts = [
            "Requirements:",
            json.dumps(input_data.requirements, indent=2),
            f"\nTest Types to Generate: {', '.join(input_data.test_types)}",
        ]
        return "\n".join(parts)

    def parse_output(self, raw_response: str) -> TestCaseOutput:
        data = self._try_parse_json(raw_response)

        if "raw_response" in data and "test_cases" not in data:
            return TestCaseOutput(
                test_cases=[
                    TestCase(
                        id="TC-001",
                        title="Generated Test Case",
                        description=data["raw_response"],
                        requirement_id="REQ-001",
                        type="functional",
                        priority="medium",
                        expected_result="See description",
                    )
                ],
                summary="Auto-extracted from unstructured LLM response",
                total_count=1,
            )

        test_cases = []
        coverage_map: dict[str, int] = {}

        for idx, tc in enumerate(data.get("test_cases", []), 1):
            steps = []
            for s_idx, step in enumerate(tc.get("steps", []), 1):
                steps.append(
                    TestStep(
                        step_number=step.get("step_number", s_idx),
                        action=step.get("action", ""),
                        expected_result=step.get("expected_result", ""),
                    )
                )

            req_id = tc.get("requirement_id", "REQ-001")
            coverage_map[req_id] = coverage_map.get(req_id, 0) + 1

            test_cases.append(
                TestCase(
                    id=tc.get("id", f"TC-{idx:03d}"),
                    title=tc.get("title", "Untitled"),
                    description=tc.get("description", ""),
                    requirement_id=req_id,
                    type=tc.get("type", "functional"),
                    priority=tc.get("priority", "medium"),
                    preconditions=tc.get("preconditions", []),
                    steps=steps,
                    expected_result=tc.get("expected_result", ""),
                    test_data=tc.get("test_data", ""),
                )
            )

        return TestCaseOutput(
            test_cases=test_cases,
            summary=data.get("summary", ""),
            total_count=len(test_cases),
            coverage_by_requirement=coverage_map,
        )
