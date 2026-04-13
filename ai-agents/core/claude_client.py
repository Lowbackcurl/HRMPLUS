"""
Claude API client wrapper for HRM+ agents.
All agents import and use this — never instantiate the Anthropic client directly.

Handles:
- Retry logic with exponential backoff
- Token usage logging
- Structured output parsing
- Error escalation
"""

import os
import json
import time
import hashlib
import logging
from typing import Any
import anthropic

logger = logging.getLogger(__name__)

MODEL = "claude-sonnet-4-5"

# Shared client instance (thread-safe, async-safe)
_client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


def load_system_prompt(agent_id: str) -> str:
    """Load system prompt from prompts/{agent_id}_system.md"""
    prompt_path = os.path.join(
        os.path.dirname(__file__), "prompts", f"{agent_id}_system.md"
    )
    with open(prompt_path, "r", encoding="utf-8") as f:
        return f.read()


def run_agent(
    agent_id: str,
    messages: list[dict],
    tools: list[dict] | None = None,
    tool_handler=None,
    max_tokens: int = 2048,
    max_retries: int = 3,
) -> dict:
    """
    Core agent runner with tool use loop.

    Args:
        agent_id: one of felix/lena/aria/petra/nova/hera/plex
        messages: list of {role, content} dicts
        tools: Claude tool definitions (from core/tools/{agent_id}_tools.py)
        tool_handler: callable(tool_name, tool_input) → tool_result dict
        max_tokens: 2048 for structured agents, 1024 for conversational
        max_retries: max API call retries before escalating

    Returns:
        {
            "text": final text response,
            "parsed": parsed JSON if applicable,
            "tokens_used": int,
            "tool_calls": list of tool calls made,
            "status": "completed" | "failed"
        }
    """
    system_prompt = load_system_prompt(agent_id)
    start_time = time.time()
    tool_calls_log = []
    tokens_used = 0

    current_messages = list(messages)

    for attempt in range(max_retries):
        try:
            while True:
                kwargs = {
                    "model": MODEL,
                    "max_tokens": max_tokens,
                    "system": system_prompt,
                    "messages": current_messages,
                }
                if tools:
                    kwargs["tools"] = tools

                response = _client.messages.create(**kwargs)
                tokens_used += response.usage.input_tokens + response.usage.output_tokens

                # If no tool use, we're done
                if response.stop_reason != "tool_use":
                    final_text = ""
                    for block in response.content:
                        if hasattr(block, "text"):
                            final_text = block.text
                            break

                    parsed = None
                    try:
                        parsed = json.loads(final_text)
                    except (json.JSONDecodeError, TypeError):
                        pass  # conversational agents return plain text

                    duration_ms = int((time.time() - start_time) * 1000)
                    return {
                        "text": final_text,
                        "parsed": parsed,
                        "tokens_used": tokens_used,
                        "tool_calls": tool_calls_log,
                        "duration_ms": duration_ms,
                        "status": "completed",
                    }

                # Process tool calls
                tool_results = []
                for block in response.content:
                    if block.type != "tool_use":
                        continue

                    tool_name = block.name
                    tool_input = block.input
                    tool_use_id = block.id

                    logger.info(f"[{agent_id.upper()}] Tool call: {tool_name}")
                    tool_calls_log.append({"tool": tool_name, "input": tool_input})

                    if tool_handler is None:
                        raise ValueError(f"Tool called but no handler provided: {tool_name}")

                    try:
                        result = tool_handler(tool_name, tool_input)
                    except Exception as e:
                        logger.error(f"[{agent_id.upper()}] Tool {tool_name} failed: {e}")
                        result = {"error": str(e), "tool": tool_name}

                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": tool_use_id,
                        "content": json.dumps(result),
                    })

                # Append assistant response + tool results to message history
                current_messages.append({"role": "assistant", "content": response.content})
                current_messages.append({"role": "user", "content": tool_results})

        except anthropic.RateLimitError:
            wait = 2 ** attempt
            logger.warning(f"[{agent_id.upper()}] Rate limited — waiting {wait}s (attempt {attempt+1})")
            time.sleep(wait)

        except anthropic.APIError as e:
            logger.error(f"[{agent_id.upper()}] API error on attempt {attempt+1}: {e}")
            if attempt == max_retries - 1:
                return {
                    "text": "",
                    "parsed": None,
                    "tokens_used": tokens_used,
                    "tool_calls": tool_calls_log,
                    "duration_ms": int((time.time() - start_time) * 1000),
                    "status": "failed",
                    "error": str(e),
                }
            time.sleep(2 ** attempt)

    return {
        "text": "",
        "parsed": None,
        "tokens_used": tokens_used,
        "tool_calls": tool_calls_log,
        "duration_ms": int((time.time() - start_time) * 1000),
        "status": "failed",
        "error": "Max retries exceeded",
    }


def hash_payload(payload: Any) -> str:
    """SHA-256 hash of a payload for audit logging. Never log raw payloads."""
    serialized = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(serialized.encode()).hexdigest()
