"""
Async Ollama client wrapper.

Handles communication with the Ollama API, including:
- Async HTTP calls via httpx
- Retry logic with exponential backoff
- Configurable model and parameters
- Structured error handling
"""

import asyncio
from typing import Any, Optional

import httpx
import structlog

logger = structlog.get_logger(__name__)


class OllamaError(Exception):
    """Raised when Ollama API returns an error or is unreachable."""

    def __init__(self, message: str, status_code: Optional[int] = None):
        self.status_code = status_code
        super().__init__(message)


class OllamaClient:
    """
    Async wrapper for the Ollama REST API.
    
    Usage:
        client = OllamaClient(base_url="http://localhost:11434", model="llama3")
        response = await client.generate(
            system_prompt="You are a helpful assistant.",
            user_input="Explain Python decorators."
        )
    """

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "llama3",
        timeout: int = 120,
        max_retries: int = 3,
    ):
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout = timeout
        self._max_retries = max_retries
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Lazy-initialize the async HTTP client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self._base_url,
                timeout=httpx.Timeout(self._timeout, connect=10.0),
            )
        return self._client

    async def generate(
        self,
        system_prompt: str,
        user_input: str,
        temperature: float = 0.7,
        top_p: float = 0.9,
        **kwargs: Any,
    ) -> str:
        """
        Generate a response from Ollama.
        
        Args:
            system_prompt: The system-level instruction for the model.
            user_input: The user's input/query.
            temperature: Sampling temperature (0.0 - 1.0).
            top_p: Top-p sampling parameter.
            **kwargs: Additional Ollama API parameters.
            
        Returns:
            The model's response text.
            
        Raises:
            OllamaError: If the API call fails after all retries.
        """
        payload = {
            "model": self._model,
            "prompt": user_input,
            "system": system_prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "top_p": top_p,
                **kwargs,
            },
        }

        last_error: Optional[Exception] = None

        for attempt in range(1, self._max_retries + 1):
            try:
                client = await self._get_client()

                logger.info(
                    "ollama_request",
                    model=self._model,
                    attempt=attempt,
                    input_length=len(user_input),
                )

                response = await client.post("/api/generate", json=payload)

                if response.status_code != 200:
                    error_body = response.text
                    raise OllamaError(
                        f"Ollama returned status {response.status_code}: {error_body}",
                        status_code=response.status_code,
                    )

                data = response.json()
                result = data.get("response", "")

                logger.info(
                    "ollama_response",
                    model=self._model,
                    response_length=len(result),
                    total_duration_ns=data.get("total_duration"),
                )

                return result

            except httpx.TimeoutException as e:
                last_error = e
                logger.warning(
                    "ollama_timeout",
                    attempt=attempt,
                    max_retries=self._max_retries,
                )
            except httpx.ConnectError as e:
                last_error = e
                logger.warning(
                    "ollama_connect_error",
                    attempt=attempt,
                    base_url=self._base_url,
                )
            except OllamaError:
                raise
            except Exception as e:
                last_error = e
                logger.error(
                    "ollama_unexpected_error",
                    attempt=attempt,
                    error=str(e),
                )

            if attempt < self._max_retries:
                backoff = 2 ** (attempt - 1)
                logger.info("ollama_retry_backoff", seconds=backoff)
                await asyncio.sleep(backoff)

        raise OllamaError(
            f"Ollama API failed after {self._max_retries} attempts: {last_error}"
        )

    async def health_check(self) -> bool:
        """Check if Ollama server is reachable."""
        try:
            client = await self._get_client()
            response = await client.get("/api/tags")
            return response.status_code == 200
        except Exception:
            return False

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None
