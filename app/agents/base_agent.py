"""
BaseAgent — abstract base class for all AI agents.

Every agent in the framework extends this class. It handles:
- System prompt loading via PromptLoader
- LLM communication via OllamaClient
- Execution timing and structured logging
- Input formatting and output parsing (delegated to subclasses)

To create a new agent:
    1. Create a prompt file: /prompts/my_agent.txt
    2. Subclass BaseAgent:
        class MyAgent(BaseAgent):
            agent_name = "my_agent"
            
            def format_input(self, input_data: MyInput) -> str:
                return f"Analyze: {input_data.content}"
            
            def parse_output(self, raw_response: str) -> MyOutput:
                return MyOutput(result=raw_response)
"""

import time
import json
from abc import ABC, abstractmethod
from typing import TypeVar, Generic

from pydantic import BaseModel
import structlog

from app.core.prompt_loader import PromptLoader
from app.core.ollama_client import OllamaClient

logger = structlog.get_logger(__name__)

InputT = TypeVar("InputT", bound=BaseModel)
OutputT = TypeVar("OutputT", bound=BaseModel)


class BaseAgent(ABC, Generic[InputT, OutputT]):
    """
    Abstract base agent that all AI agents must extend.
    
    Provides the core run() loop:
        load prompt → format input → call LLM → parse output
    
    Attributes:
        agent_name: Identifier matching the prompt filename (without extension).
    """

    agent_name: str = ""

    def __init__(self, prompt_loader: PromptLoader, ollama_client: OllamaClient):
        if not self.agent_name:
            raise ValueError(
                f"{self.__class__.__name__} must define 'agent_name' class attribute"
            )
        self._prompt_loader = prompt_loader
        self._ollama_client = ollama_client
        self._logger = logger.bind(agent=self.agent_name)

    def get_system_prompt(self) -> str:
        """Load the system prompt for this agent from the prompt store."""
        return self._prompt_loader.load_prompt(self.agent_name)

    @abstractmethod
    def format_input(self, input_data: InputT) -> str:
        """
        Convert the structured Pydantic input into a string for the LLM.
        
        Subclasses must implement this to serialize their specific
        input model into an LLM-friendly text format.
        """
        ...

    @abstractmethod
    def parse_output(self, raw_response: str) -> OutputT:
        """
        Parse the raw LLM response string into a structured Pydantic output.
        
        Subclasses must implement this to deserialize LLM text
        into their specific output model.
        """
        ...

    async def run(self, input_data: InputT) -> OutputT:
        """
        Execute the full agent pipeline:
        
        1. Load system prompt from file
        2. Format user input for LLM
        3. Call Ollama
        4. Parse structured output
        
        Returns:
            Parsed output model from the LLM response.
            
        Raises:
            Exception: If any step in the pipeline fails.
        """
        start_time = time.perf_counter()
        self._logger.info("agent_start", input_type=type(input_data).__name__)

        try:
            # Step 1: Load system prompt
            system_prompt = self.get_system_prompt()
            self._logger.debug(
                "prompt_loaded",
                prompt_length=len(system_prompt),
                prompt_file=f"{self.agent_name}.txt",
            )

            # Step 2: Format input
            user_input = self.format_input(input_data)
            self._logger.debug("input_formatted", input_length=len(user_input))

            # Step 3: Call LLM
            raw_response = await self._ollama_client.generate(
                system_prompt=system_prompt,
                user_input=user_input,
            )
            self._logger.debug("llm_response_received", response_length=len(raw_response))

            # Step 4: Parse output
            output = self.parse_output(raw_response)

            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            self._logger.info(
                "agent_complete",
                duration_ms=duration_ms,
                output_type=type(output).__name__,
            )
            return output

        except Exception as e:
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            self._logger.error(
                "agent_failed",
                duration_ms=duration_ms,
                error=str(e),
                error_type=type(e).__name__,
            )
            raise

    def _try_parse_json(self, raw: str) -> dict:
        """
        Helper to extract JSON from LLM responses.
        
        Handles common cases:
        - Pure JSON response
        - JSON wrapped in markdown code blocks (```json ... ```)
        - JSON embedded in surrounding text
        """
        text = raw.strip()

        # Try direct parse
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # Try extracting from markdown code block
        if "```json" in text:
            start = text.index("```json") + 7
            end = text.index("```", start)
            try:
                return json.loads(text[start:end].strip())
            except (json.JSONDecodeError, ValueError):
                pass

        if "```" in text:
            start = text.index("```") + 3
            # Skip optional language identifier on same line
            newline = text.index("\n", start)
            start = newline + 1
            end = text.index("```", start)
            try:
                return json.loads(text[start:end].strip())
            except (json.JSONDecodeError, ValueError):
                pass

        # Try finding JSON object in text
        for i, char in enumerate(text):
            if char == "{":
                # Find matching closing brace
                depth = 0
                for j in range(i, len(text)):
                    if text[j] == "{":
                        depth += 1
                    elif text[j] == "}":
                        depth -= 1
                    if depth == 0:
                        try:
                            return json.loads(text[i : j + 1])
                        except json.JSONDecodeError:
                            break
                break

        # Return raw text wrapped in a dict as fallback
        self._logger.warning(
            "json_parse_fallback",
            message="Could not parse JSON from LLM response, using raw text",
        )
        return {"raw_response": text}
