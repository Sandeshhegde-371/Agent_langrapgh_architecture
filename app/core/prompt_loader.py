"""
PromptLoader — loads system prompts from external files with TTL caching.

Usage:
    loader = PromptLoader(prompt_dir="/app/prompts", cache_ttl=300)
    prompt = loader.load_prompt("requirement_agent")
    # reads /app/prompts/requirement_agent.txt

Hot-reload:
    loader.reload_prompt("requirement_agent")  # force re-read
    loader.clear_cache()                       # invalidate everything
"""

import time
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

import structlog

logger = structlog.get_logger(__name__)


class PromptNotFoundError(FileNotFoundError):
    """Raised when a prompt file cannot be found."""

    def __init__(self, agent_name: str, prompt_dir: str):
        self.agent_name = agent_name
        self.prompt_dir = prompt_dir
        super().__init__(
            f"Prompt file not found for agent '{agent_name}' "
            f"in directory '{prompt_dir}'. "
            f"Expected file: {agent_name}.txt or {agent_name}.md"
        )


@dataclass
class _CacheEntry:
    """Internal cache entry with TTL tracking."""
    content: str
    loaded_at: float
    file_path: str


class PromptLoader:
    """
    Loads agent system prompts from the filesystem with in-memory TTL caching.
    
    Supports .txt and .md file extensions (tries .txt first, then .md).
    """

    def __init__(self, prompt_dir: str, cache_ttl: int = 300):
        self._prompt_dir = Path(prompt_dir)
        self._cache_ttl = cache_ttl
        self._cache: dict[str, _CacheEntry] = {}

        if not self._prompt_dir.exists():
            logger.warning(
                "prompt_dir_missing",
                prompt_dir=str(self._prompt_dir),
                message="Prompt directory does not exist — will be created",
            )
            self._prompt_dir.mkdir(parents=True, exist_ok=True)

    def load_prompt(self, agent_name: str) -> str:
        """
        Load a system prompt by agent name.
        
        Returns cached version if within TTL, otherwise reads from disk.
        
        Args:
            agent_name: Name of the agent (matches filename without extension)
            
        Returns:
            The system prompt content as a string.
            
        Raises:
            PromptNotFoundError: If no matching prompt file exists.
        """
        # Check cache
        cached = self._cache.get(agent_name)
        if cached and (time.time() - cached.loaded_at) < self._cache_ttl:
            logger.debug("prompt_cache_hit", agent=agent_name)
            return cached.content

        # Load from disk
        file_path = self._resolve_file(agent_name)
        content = file_path.read_text(encoding="utf-8").strip()

        # Update cache
        self._cache[agent_name] = _CacheEntry(
            content=content,
            loaded_at=time.time(),
            file_path=str(file_path),
        )

        logger.info(
            "prompt_loaded",
            agent=agent_name,
            file=str(file_path),
            length=len(content),
        )
        return content

    def reload_prompt(self, agent_name: str) -> str:
        """Force reload a prompt from disk, bypassing cache."""
        self._cache.pop(agent_name, None)
        return self.load_prompt(agent_name)

    def clear_cache(self) -> None:
        """Invalidate all cached prompts."""
        count = len(self._cache)
        self._cache.clear()
        logger.info("prompt_cache_cleared", evicted=count)

    def list_available(self) -> list[str]:
        """List all available prompt agent names."""
        names = set()
        if self._prompt_dir.exists():
            for f in self._prompt_dir.iterdir():
                if f.suffix in (".txt", ".md") and f.is_file():
                    names.add(f.stem)
        return sorted(names)

    def _resolve_file(self, agent_name: str) -> Path:
        """Resolve agent name to a file path (.txt preferred, then .md)."""
        for ext in (".txt", ".md"):
            path = self._prompt_dir / f"{agent_name}{ext}"
            if path.is_file():
                return path
        raise PromptNotFoundError(agent_name, str(self._prompt_dir))
