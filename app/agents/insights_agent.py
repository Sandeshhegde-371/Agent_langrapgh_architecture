"""
InsightsAgent — analyzes content and provides quality/coverage insights.

Prompt file: /prompts/insights_agent.txt
"""

import json

from app.schemas.insights import InsightsInput, InsightsOutput, Insight
from .base_agent import BaseAgent


class InsightsAgent(BaseAgent[InsightsInput, InsightsOutput]):
    agent_name = "insights_agent"

    def format_input(self, input_data: InsightsInput) -> str:
        parts = [
            f"Content Type: {input_data.context_type}",
            f"\nContent to Analyze:\n{input_data.content}",
        ]
        if input_data.focus_areas:
            parts.append(f"\nFocus Areas: {', '.join(input_data.focus_areas)}")
        return "\n".join(parts)

    def parse_output(self, raw_response: str) -> InsightsOutput:
        data = self._try_parse_json(raw_response)

        if "raw_response" in data and "insights" not in data:
            return InsightsOutput(
                insights=[
                    Insight(
                        id="INS-001",
                        category="improvement",
                        severity="medium",
                        title="General Analysis",
                        description=data["raw_response"],
                        recommendation="Review the analysis above for actionable items.",
                    )
                ],
                summary="Auto-extracted from unstructured LLM response",
                total_count=1,
                risk_score=5.0,
                coverage_score=50.0,
            )

        insights = []
        for idx, ins in enumerate(data.get("insights", []), 1):
            insights.append(
                Insight(
                    id=ins.get("id", f"INS-{idx:03d}"),
                    category=ins.get("category", "improvement"),
                    severity=ins.get("severity", "medium"),
                    title=ins.get("title", "Untitled Insight"),
                    description=ins.get("description", ""),
                    recommendation=ins.get("recommendation", ""),
                    affected_items=ins.get("affected_items", []),
                )
            )

        return InsightsOutput(
            insights=insights,
            summary=data.get("summary", ""),
            total_count=len(insights),
            risk_score=float(data.get("risk_score", 0.0)),
            coverage_score=float(data.get("coverage_score", 0.0)),
        )
