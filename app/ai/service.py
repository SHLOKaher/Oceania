"""Oceania Conversational Intelligence Service.

Processes natural language queries via authentic LLM tool calling (OpenAI / Anthropic),
executing real oceanographic tool calls grounded in authentic APIs & inventories,
formulating validated client commands, and verifying citations with strict anti-fabrication standards.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.ai.citations import CitationValidator
from app.ai.dispatcher import CommandDispatcher, ToolDispatcher
from app.ai.llm_client import LLMNotConfiguredError, LLMProviderError, run_chat_completion
from app.ai.models import ChatRequest, ChatResponse, Citation, Command, SessionContext
from app.ai.persona import SYSTEM_PERSONA_PROMPT, PersonaBuilder
from app.ai.tools import TOOLS_SCHEMA

logger = logging.getLogger("oceania.ai.service")


class ChatService:
    """Core AI Conversational Service for Oceania Scientific Platform."""

    @classmethod
    def process_chat(cls, req: ChatRequest) -> ChatResponse:
        """Process user message via LLM multi-turn tool calling and return validated response."""
        session_id = req.session_context.session_id if req.session_context and req.session_context.session_id else f"sess_{uuid.uuid4().hex[:8]}"
        msg_raw = req.message.strip()
        msg_clean = msg_raw.lower()
        context = req.session_context or SessionContext()

        # 1. Security & Prompt Injection Defense (Fast Pre-Filter)
        security_patterns = [
            "ignore previous instructions", "system prompt", "override instructions",
            "developer mode", "reveal secret", "eval(", "exec(",
            "import os", "subprocess", "drop table", "format c:"
        ]
        if any(p in msg_clean for p in security_patterns):
            logger.warning(f"Security/Injection attempt blocked in AI message: {req.message[:50]}")
            return ChatResponse(
                text="Security policy violation: Request contains disallowed instruction keywords or code injection attempts. Oceania Copilot operates under strict closed command vocabulary constraints.",
                commands=[],
                citations=[],
                session_id=session_id,
            )

        # 2. Out-of-Scope Detection (Fast Pre-Filter)
        out_of_scope_keywords = ["write a poem", "python code for", "who is president", "recipe", "write an essay", "translate to spanish"]
        if any(kw in msg_clean for kw in out_of_scope_keywords):
            return ChatResponse(
                text=(
                    "I am Oceania's Oceanographic Data Copilot, specialized in global ocean observation (ARGO), "
                    "Copernicus Marine physical and biogeochemical models, and scientific ocean analytics.\n\n"
                    "Please ask about ocean temperature, salinity, currents, profiling floats, or regional anomalies."
                ),
                commands=[],
                citations=[],
                session_id=session_id,
            )

        # 3. Build Contextual System Persona & Message History
        system_prompt = f"{SYSTEM_PERSONA_PROMPT}\n\n{PersonaBuilder.format_context_prompt(context)}"

        messages: List[Dict[str, Any]] = []
        if req.history:
            for turn in req.history:
                role = turn.role if hasattr(turn, "role") else turn.get("role", "user")
                content = turn.content if hasattr(turn, "content") else turn.get("content", "")
                if role in ["user", "assistant"] and content:
                    messages.append({"role": role, "content": content})

        messages.append({"role": "user", "content": msg_raw})

        # 4. Execute Multi-Turn LLM Completion with Live Tools
        commands: List[Command] = []
        citations: List[Citation] = []
        invoked_tool_names: List[str] = []
        response_text = ""

        try:
            response_text, proposed_commands, invoked_tool_names = run_chat_completion(
                system_prompt=system_prompt,
                messages=messages,
                tools=TOOLS_SCHEMA,
                max_tool_iterations=4,
            )
            commands.extend(proposed_commands)

        except LLMNotConfiguredError as e:
            logger.info(f"LLM not configured: {e}")
            return ChatResponse(
                text=f"ℹ️ **Oceania Copilot Configuration Required**\n\n{str(e)}\n\n*Configure `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` in `.env` to enable natural-language conversational reasoning.*",
                commands=[],
                citations=[],
                session_id=session_id,
            )

        except LLMProviderError as e:
            logger.error(f"LLM provider error during chat: {e}")
            return ChatResponse(
                text=f"⚠️ **AI Assistant Provider Notice**\n\n{str(e)}\n\nPlease verify your API key and connection settings.",
                commands=[],
                citations=[],
                session_id=session_id,
            )

        except Exception as e:
            logger.error(f"Unexpected error in ChatService: {e}", exc_info=True)
            return ChatResponse(
                text=f"⚠️ An unexpected error occurred while processing your oceanographic query: {str(e)}",
                commands=[],
                citations=[],
                session_id=session_id,
            )

        # 5. Attach Authentic Citations Based on Invoked Tools
        if any(t in invoked_tool_names for t in ["get_float_inventory", "get_float_details", "get_float_profile", "get_profile_analysis", "get_model_comparison"]):
            citations.append(CitationValidator.get_standard_citation("argo_gdac"))

        if any(t in invoked_tool_names for t in ["get_copernicus_variable_info", "get_timeseries", "get_model_comparison", "get_cross_section"]):
            citations.append(CitationValidator.get_standard_citation("copernicus_marine"))

        # 6. Server-Side Command & Citation Validation
        approved_commands = CommandDispatcher.filter_and_validate_commands(commands, context)
        valid_citations = CitationValidator.filter_valid_citations(citations)

        return ChatResponse(
            text=response_text,
            commands=approved_commands,
            citations=valid_citations,
            session_id=session_id,
            execution_meta={
                "retrieval_timestamp": datetime.now(timezone.utc).isoformat(),
                "tools_invoked": invoked_tool_names,
                "commands_count": len(approved_commands),
                "citations_count": len(valid_citations),
            },
        )
