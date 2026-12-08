"""FastAPI Endpoints for Oceania AI Scientific Copilot.

Provides conversational chat responses, closed command generation,
citation validation, and structured conversation history export.
"""

import json
from typing import Any, Dict, List
from fastapi import APIRouter, HTTPException, status
from fastapi.responses import JSONResponse

from app.ai.models import ChatMessage, ChatRequest, ChatResponse
from app.ai.service import ChatService

router = APIRouter(prefix="/api/chat", tags=["AI Scientific Copilot"])


@router.post("", response_model=ChatResponse, summary="Send Message to Oceania Copilot")
async def send_chat_message(req: ChatRequest):
    """Process user message, generate data-grounded answer, validated commands, and citations."""
    try:
        response = ChatService.process_chat(req)
        return response
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"AI Copilot processing error: {str(exc)}",
        )


@router.post("/history/export", summary="Export Session Chat History")
async def export_chat_history(history: List[ChatMessage]):
    """Export conversation history as machine-readable JSON."""
    return JSONResponse(
        content={
            "app": "Oceania AI Copilot",
            "version": "0.1.0",
            "turns_count": len(history),
            "messages": [m.model_dump() for m in history],
        },
        headers={"Content-Disposition": "attachment; filename=oceania_chat_history.json"},
    )
