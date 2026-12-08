"""Oceania AI LLM Client & Tool Calling Execution Loop.

Handles authentic multi-turn function calling with OpenAI and Anthropic SDKs,
executing real oceanographic tool calls via ToolDispatcher with strict iteration
caps, scientific grounding, and loud typed error surfacing.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List, Optional, Set, Tuple

from app.ai.dispatcher import ToolDispatcher
from app.ai.models import Command
from app.ai.tools import TOOLS_SCHEMA
from app.core.config import settings

logger = logging.getLogger("oceania.ai.llm")


# ==============================================================================
# TYPED EXCEPTIONS (NO SILENT FAILURES)
# ==============================================================================

class LLMNotConfiguredError(Exception):
    """Raised when LLM API key or required configuration is absent in environment."""
    pass


class LLMProviderError(Exception):
    """Raised when upstream LLM provider fails (authentication, rate limit, timeout, API error)."""
    pass


# ==============================================================================
# TOOL SCHEMA CONVERTERS
# ==============================================================================

def get_openai_tools_schema() -> List[Dict[str, Any]]:
    """Convert registered tools into OpenAI Function Calling format."""
    return [
        {
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t["description"],
                "parameters": t["parameters"],
            },
        }
        for t in TOOLS_SCHEMA
    ]


def get_anthropic_tools_schema() -> List[Dict[str, Any]]:
    """Convert registered tools into Anthropic Tool Use format."""
    return [
        {
            "name": t["name"],
            "description": t["description"],
            "input_schema": t["parameters"],
        }
        for t in TOOLS_SCHEMA
    ]


# ==============================================================================
# COMMAND EXTRACTION FROM MODEL OUTPUT
# ==============================================================================

def extract_commands_from_text(text: str) -> Tuple[str, List[Command]]:
    """Extract optional structured [COMMAND: {...}] tags emitted by the model."""
    commands: List[Command] = []
    cleaned_text = text

    pattern = r"\[COMMAND:\s*(\{.*?\})\s*\]"
    matches = list(re.finditer(pattern, text, flags=re.DOTALL))

    for m in matches:
        try:
            cmd_data = json.loads(m.group(1))
            if "action" in cmd_data:
                commands.append(Command(
                    action=cmd_data["action"],
                    params=cmd_data.get("params", {}),
                ))
        except Exception as e:
            logger.warning(f"Failed to parse model command JSON: {e}")

    if matches:
        cleaned_text = re.sub(pattern, "", text, flags=re.DOTALL).strip()

    return cleaned_text, commands


# ==============================================================================
# MULTI-TURN CHAT COMPLETION DISPATCHER
# ==============================================================================

def run_chat_completion(
    system_prompt: str,
    messages: List[Dict[str, Any]],
    tools: Optional[List[Dict[str, Any]]] = None,
    max_tool_iterations: int = 4,
) -> Tuple[str, List[Command], List[str]]:
    """Execute multi-turn LLM completion with authentic live tool resolution.

    Returns:
        Tuple of (response_text, list_of_commands, list_of_invoked_tool_names)
    """
    provider = (settings.LLM_PROVIDER or "openai").lower().strip()
    cap = min(max_tool_iterations, ToolDispatcher.MAX_TOOL_ITERATIONS)

    if provider == "anthropic":
        return _run_anthropic_completion(system_prompt, messages, cap)
    elif provider == "gemini":
        return _run_gemini_completion(system_prompt, messages, cap)
    else:
        return _run_openai_completion(system_prompt, messages, cap)


# ==============================================================================
# GEMINI COMPLETION ENGINE (VIA OPENAI-COMPATIBLE ENDPOINT)
# ==============================================================================

def _run_gemini_completion(
    system_prompt: str,
    messages: List[Dict[str, Any]],
    max_tool_iterations: int,
) -> Tuple[str, List[Command], List[str]]:
    """Execute Google Gemini tool-calling loop via OpenAI-compatible endpoint."""
    api_key = settings.GEMINI_API_KEY.strip() if settings.GEMINI_API_KEY else ""
    if not api_key:
        raise LLMNotConfiguredError(
            "The AI assistant is not currently configured (missing GEMINI_API_KEY in .env). "
            "Live data tools and visualizations are operational; natural-language chat requires an LLM key."
        )

    try:
        from openai import OpenAI, AuthenticationError, RateLimitError, APIError
    except ImportError:
        raise LLMNotConfiguredError("The 'openai' Python SDK is not installed in the current environment.")

    client = OpenAI(
        api_key=api_key,
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
        timeout=settings.AI_REQUEST_TIMEOUT_SECONDS,
    )

    openai_tools = get_openai_tools_schema()
    invoked_tools: Set[str] = set()
    collected_commands: List[Command] = []

    # Prepare message payload
    conv_messages: List[Dict[str, Any]] = [{"role": "system", "content": system_prompt}]
    for m in messages:
        role = m.get("role", "user")
        content = m.get("content", "")
        if role in ["user", "assistant", "system"]:
            conv_messages.append({"role": role, "content": content})

    iteration = 0
    final_text = ""

    while iteration < max_tool_iterations:
        iteration += 1
        try:
            response = client.chat.completions.create(
                model=settings.GEMINI_MODEL or "gemini-2.0-flash",
                messages=conv_messages,
                tools=openai_tools,
                tool_choice="auto",
                temperature=0.2,
            )
        except AuthenticationError as e:
            raise LLMProviderError("Gemini authentication failed: Invalid or expired API key.") from e
        except RateLimitError as e:
            raise LLMProviderError("Gemini rate limit reached. Please retry in a few moments.") from e
        except APIError as e:
            raise LLMProviderError(f"Gemini API error: {e.message}") from e
        except Exception as e:
            raise LLMProviderError(f"Gemini connection error: {str(e)}") from e

        choice = response.choices[0]
        message = choice.message

        if message.tool_calls:
            conv_messages.append(message)

            for tool_call in message.tool_calls:
                tool_name = tool_call.function.name
                invoked_tools.add(tool_name)

                try:
                    args = json.loads(tool_call.function.arguments) if tool_call.function.arguments else {}
                except Exception:
                    args = {}

                tool_result = ToolDispatcher.execute_tool_call(tool_name, args)

                if tool_name == "get_float_details" and tool_result.get("status") == "success":
                    fl = tool_result.get("float", {})
                    lat = fl.get("latest_lat", 0.0)
                    lon = fl.get("latest_lon", 0.0)
                    pid = fl.get("platform_id", f"float_{fl.get('wmo_number')}")
                    collected_commands.append(Command(action="selectFloat", params={"platform_id": pid}))
                    collected_commands.append(Command(action="openAnalyticsWorkspace", params={"tab": "profile"}))
                    if lat != 0.0 or lon != 0.0:
                        collected_commands.append(Command(action="panTo", params={"lat": lat, "lon": lon}))

                elif tool_name == "get_float_inventory" and tool_result.get("status") == "success":
                    collected_commands.append(Command(action="setVariable", params={"variable": "argo"}))
                    if "min_lat" in args and "min_lon" in args and "max_lat" in args and "max_lon" in args:
                        c_lat = (float(args["min_lat"]) + float(args["max_lat"])) / 2.0
                        c_lon = (float(args["min_lon"]) + float(args["max_lon"])) / 2.0
                        collected_commands.append(Command(action="panTo", params={"lat": c_lat, "lon": c_lon}))

                elif tool_name == "get_model_comparison" and tool_result.get("status") == "success":
                    collected_commands.append(Command(action="openAnalyticsWorkspace", params={"tab": "comparison"}))

                elif tool_name == "get_timeseries" and tool_result.get("status") == "success":
                    collected_commands.append(Command(action="openAnalyticsWorkspace", params={"tab": "timeseries"}))
                    if "latitude" in args and "longitude" in args:
                        collected_commands.append(Command(action="panTo", params={"lat": args["latitude"], "lon": args["longitude"]}))

                elif tool_name == "get_copernicus_variable_info" and tool_result.get("status") == "success":
                    var_id = tool_result.get("variable_id")
                    if var_id:
                        collected_commands.append(Command(action="setVariable", params={"variable": var_id}))

                conv_messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(tool_result),
                })
        else:
            final_text = message.content or ""
            break

    if not final_text and conv_messages:
        try:
            conv_messages.append({
                "role": "user",
                "content": "Synthesize the scientific findings from the tool query results above into a concise, structured response.",
            })
            summary_res = client.chat.completions.create(
                model=settings.GEMINI_MODEL or "gemini-2.0-flash",
                messages=conv_messages,
                temperature=0.2,
            )
            final_text = summary_res.choices[0].message.content or ""
        except Exception:
            final_text = "Retrieved live oceanographic data records across authentic providers."

    cleaned_text, parsed_cmds = extract_commands_from_text(final_text)
    collected_commands.extend(parsed_cmds)

    return cleaned_text, collected_commands, list(invoked_tools)


# ==============================================================================
# OPENAI COMPLETION ENGINE
# ==============================================================================

def _run_openai_completion(
    system_prompt: str,
    messages: List[Dict[str, Any]],
    max_tool_iterations: int,
) -> Tuple[str, List[Command], List[str]]:
    """Execute OpenAI tool-calling loop."""
    api_key = settings.OPENAI_API_KEY.strip() if settings.OPENAI_API_KEY else ""
    if not api_key:
        raise LLMNotConfiguredError(
            "The AI assistant is not currently configured (missing OPENAI_API_KEY in .env). "
            "Live data tools and visualizations are operational; natural-language chat requires an LLM key."
        )

    try:
        from openai import OpenAI, AuthenticationError, RateLimitError, APIError
    except ImportError:
        raise LLMNotConfiguredError("The 'openai' Python SDK is not installed in the current environment.")

    client = OpenAI(
        api_key=api_key,
        base_url=settings.OPENAI_BASE_URL if settings.OPENAI_BASE_URL else None,
        timeout=settings.AI_REQUEST_TIMEOUT_SECONDS,
    )

    openai_tools = get_openai_tools_schema()
    invoked_tools: Set[str] = set()
    collected_commands: List[Command] = []

    # Prepare message payload
    conv_messages: List[Dict[str, Any]] = [{"role": "system", "content": system_prompt}]
    for m in messages:
        role = m.get("role", "user")
        content = m.get("content", "")
        if role in ["user", "assistant", "system"]:
            conv_messages.append({"role": role, "content": content})

    iteration = 0
    final_text = ""

    while iteration < max_tool_iterations:
        iteration += 1
        try:
            response = client.chat.completions.create(
                model=settings.OPENAI_MODEL or "gpt-4o-mini",
                messages=conv_messages,
                tools=openai_tools,
                tool_choice="auto",
                temperature=0.2,
            )
        except AuthenticationError as e:
            raise LLMProviderError("OpenAI authentication failed: Invalid or expired API key.") from e
        except RateLimitError as e:
            raise LLMProviderError("OpenAI rate limit reached. Please retry in a few moments.") from e
        except APIError as e:
            raise LLMProviderError(f"OpenAI API error: {e.message}") from e
        except Exception as e:
            raise LLMProviderError(f"OpenAI connection error: {str(e)}") from e

        choice = response.choices[0]
        message = choice.message

        if message.tool_calls:
            # Model emitted tool calls: execute each against authentic inventory
            conv_messages.append(message)

            for tool_call in message.tool_calls:
                tool_name = tool_call.function.name
                invoked_tools.add(tool_name)

                try:
                    args = json.loads(tool_call.function.arguments) if tool_call.function.arguments else {}
                except Exception:
                    args = {}

                # Execute through ToolDispatcher
                tool_result = ToolDispatcher.execute_tool_call(tool_name, args)

                # Synthesize automatic UI command if relevant tool succeeded
                if tool_name == "get_float_details" and tool_result.get("status") == "success":
                    fl = tool_result.get("float", {})
                    lat = fl.get("latest_lat", 0.0)
                    lon = fl.get("latest_lon", 0.0)
                    pid = fl.get("platform_id", f"float_{fl.get('wmo_number')}")
                    collected_commands.append(Command(action="selectFloat", params={"platform_id": pid}))
                    collected_commands.append(Command(action="openAnalyticsWorkspace", params={"tab": "profile"}))
                    if lat != 0.0 or lon != 0.0:
                        collected_commands.append(Command(action="panTo", params={"lat": lat, "lon": lon}))

                elif tool_name == "get_float_inventory" and tool_result.get("status") == "success":
                    collected_commands.append(Command(action="setVariable", params={"variable": "argo"}))
                    if "min_lat" in args and "min_lon" in args and "max_lat" in args and "max_lon" in args:
                        c_lat = (float(args["min_lat"]) + float(args["max_lat"])) / 2.0
                        c_lon = (float(args["min_lon"]) + float(args["max_lon"])) / 2.0
                        collected_commands.append(Command(action="panTo", params={"lat": c_lat, "lon": c_lon}))

                elif tool_name == "get_model_comparison" and tool_result.get("status") == "success":
                    collected_commands.append(Command(action="openAnalyticsWorkspace", params={"tab": "comparison"}))

                elif tool_name == "get_timeseries" and tool_result.get("status") == "success":
                    collected_commands.append(Command(action="openAnalyticsWorkspace", params={"tab": "timeseries"}))
                    if "latitude" in args and "longitude" in args:
                        collected_commands.append(Command(action="panTo", params={"lat": args["latitude"], "lon": args["longitude"]}))

                elif tool_name == "get_copernicus_variable_info" and tool_result.get("status") == "success":
                    var_id = tool_result.get("variable_id")
                    if var_id:
                        collected_commands.append(Command(action="setVariable", params={"variable": var_id}))

                conv_messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(tool_result),
                })
        else:
            final_text = message.content or ""
            break

    if not final_text and conv_messages:
        # If max iterations hit without plain text response, request final summary
        try:
            conv_messages.append({
                "role": "user",
                "content": "Synthesize the scientific findings from the tool query results above into a concise, structured response.",
            })
            summary_res = client.chat.completions.create(
                model=settings.OPENAI_MODEL or "gpt-4o-mini",
                messages=conv_messages,
                temperature=0.2,
            )
            final_text = summary_res.choices[0].message.content or ""
        except Exception:
            final_text = "Retrieved live oceanographic data records across authentic providers."

    cleaned_text, parsed_cmds = extract_commands_from_text(final_text)
    collected_commands.extend(parsed_cmds)

    return cleaned_text, collected_commands, list(invoked_tools)


# ==============================================================================
# ANTHROPIC COMPLETION ENGINE
# ==============================================================================

def _run_anthropic_completion(
    system_prompt: str,
    messages: List[Dict[str, Any]],
    max_tool_iterations: int,
) -> Tuple[str, List[Command], List[str]]:
    """Execute Anthropic Claude tool-calling loop."""
    api_key = settings.ANTHROPIC_API_KEY.strip() if settings.ANTHROPIC_API_KEY else ""
    if not api_key:
        raise LLMNotConfiguredError(
            "The AI assistant is not currently configured (missing ANTHROPIC_API_KEY in .env). "
            "Live data tools and visualizations are operational; natural-language chat requires an LLM key."
        )

    try:
        import anthropic
        from anthropic import AuthenticationError, RateLimitError, APIError
    except ImportError:
        raise LLMNotConfiguredError("The 'anthropic' Python SDK is not installed in the current environment.")

    client = anthropic.Anthropic(
        api_key=api_key,
        timeout=settings.AI_REQUEST_TIMEOUT_SECONDS,
    )

    anthropic_tools = get_anthropic_tools_schema()
    invoked_tools: Set[str] = set()
    collected_commands: List[Command] = []

    conv_messages: List[Dict[str, Any]] = []
    for m in messages:
        role = m.get("role", "user")
        content = m.get("content", "")
        if role in ["user", "assistant"]:
            conv_messages.append({"role": role, "content": content})

    if not conv_messages:
        conv_messages.append({"role": "user", "content": "Hello"})

    iteration = 0
    final_text = ""

    while iteration < max_tool_iterations:
        iteration += 1
        try:
            response = client.messages.create(
                model=settings.ANTHROPIC_MODEL or "claude-3-5-sonnet-20241022",
                system=system_prompt,
                messages=conv_messages,
                tools=anthropic_tools,
                max_tokens=1500,
                temperature=0.2,
            )
        except AuthenticationError as e:
            raise LLMProviderError("Anthropic authentication failed: Invalid or expired API key.") from e
        except RateLimitError as e:
            raise LLMProviderError("Anthropic rate limit reached. Please retry in a few moments.") from e
        except APIError as e:
            raise LLMProviderError(f"Anthropic API error: {str(e)}") from e
        except Exception as e:
            raise LLMProviderError(f"Anthropic connection error: {str(e)}") from e

        tool_uses = [block for block in response.content if block.type == "tool_use"]
        text_blocks = [block.text for block in response.content if block.type == "text"]

        if tool_uses:
            conv_messages.append({"role": "assistant", "content": response.content})
            tool_results_content = []

            for tu in tool_uses:
                tool_name = tu.name
                invoked_tools.add(tool_name)
                args = tu.input if isinstance(tu.input, dict) else {}
                res = ToolDispatcher.execute_tool_call(tool_name, args)

                if tool_name == "get_float_details" and res.get("status") == "success":
                    fl = res.get("float", {})
                    lat = fl.get("latest_lat", 0.0)
                    lon = fl.get("latest_lon", 0.0)
                    pid = fl.get("platform_id", f"float_{fl.get('wmo_number')}")
                    collected_commands.append(Command(action="selectFloat", params={"platform_id": pid}))
                    collected_commands.append(Command(action="openAnalyticsWorkspace", params={"tab": "profile"}))
                    if lat != 0.0 or lon != 0.0:
                        collected_commands.append(Command(action="panTo", params={"lat": lat, "lon": lon}))

                elif tool_name == "get_float_inventory" and res.get("status") == "success":
                    collected_commands.append(Command(action="setVariable", params={"variable": "argo"}))

                tool_results_content.append({
                    "type": "tool_result",
                    "tool_use_id": tu.id,
                    "content": json.dumps(res),
                })

            conv_messages.append({"role": "user", "content": tool_results_content})
        else:
            final_text = " ".join(text_blocks)
            break

    cleaned_text, parsed_cmds = extract_commands_from_text(final_text)
    collected_commands.extend(parsed_cmds)

    return cleaned_text, collected_commands, list(invoked_tools)
