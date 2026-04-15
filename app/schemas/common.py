"""
Common/shared Pydantic models used across all agents.
"""

from datetime import datetime
from typing import Generic, Optional, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class AgentResponse(BaseModel, Generic[T]):
    """
    Standard wrapper for all agent API responses.
    
    Provides consistent metadata (request ID, timing, agent name)
    alongside the agent-specific output data.
    """
    request_id: Optional[str] = Field(None, description="Unique request identifier")
    agent: str = Field(..., description="Name of the agent that produced this response")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp (UTC)")
    duration_ms: float = Field(0.0, description="Agent execution time in milliseconds")
    data: T = Field(..., description="Agent-specific output data")
    success: bool = Field(True, description="Whether the agent executed successfully")
    error: Optional[str] = Field(None, description="Error message if execution failed")

    model_config = {"json_schema_serialization_defaults_required": True}


class ErrorResponse(BaseModel):
    """Standard error response."""
    detail: str
    request_id: Optional[str] = None
    agent: Optional[str] = None
