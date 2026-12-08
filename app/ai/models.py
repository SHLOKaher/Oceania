"""Oceania AI Conversational Domain Models.

Defines Pydantic models for chat requests, session contexts, closed command vocabulary,
validated citations, and structured assistant responses.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class Command(BaseModel):
    """Validated server-side action command executable by the frontend UI."""
    action: str = Field(..., description="Action name from closed command vocabulary")
    params: Dict[str, Any] = Field(default_factory=dict, description="Validated parameters for the command")


class Citation(BaseModel):
    """Authoritative scientific or data source citation."""
    title: str
    url: str
    source: str
    verified: bool = True
    doi: Optional[str] = None


class SessionContext(BaseModel):
    """Client application state context and conversation memory."""
    session_id: Optional[str] = None
    current_variable: Optional[str] = "salinity"
    current_depth: Optional[float] = 0.0
    current_date: Optional[str] = "2026-08-21"
    scene_mode: Optional[str] = "3D"
    selected_float: Optional[Dict[str, Any]] = None
    selected_location: Optional[Dict[str, float]] = None
    active_analytics_tab: Optional[str] = "profile"
    surfaced_float_ids: List[str] = Field(default_factory=list)
    surfaced_profile_ids: List[str] = Field(default_factory=list)
    surfaced_dataset_ids: List[str] = Field(default_factory=list)


class ChatMessage(BaseModel):
    """Single conversational turn."""
    role: str = Field(..., description="'user' or 'assistant'")
    content: str
    timestamp: Optional[str] = None
    commands: Optional[List[Command]] = None
    citations: Optional[List[Citation]] = None


class ChatRequest(BaseModel):
    """Chat input request from frontend Copilot shell."""
    message: str = Field(..., min_length=1, max_length=2000, description="User question or voice query")
    session_context: Optional[SessionContext] = Field(default_factory=SessionContext)
    history: List[ChatMessage] = Field(default_factory=list)


class ChatResponse(BaseModel):
    """Structured assistant response containing explanation, approved commands, and verified citations."""
    text: str
    commands: List[Command] = Field(default_factory=list)
    citations: List[Citation] = Field(default_factory=list)
    session_id: str
    execution_meta: Dict[str, Any] = Field(default_factory=dict)
