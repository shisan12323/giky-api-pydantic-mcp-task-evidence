from collections.abc import Callable, Mapping
from datetime import datetime, timedelta
from typing import Annotated, Literal

from mcp.types import CallToolResult, TextContent
from pydantic import BaseModel, ConfigDict, StringConstraints, ValidationError


TaskId = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9_-]{6,128}$")]
State = Literal["waiting", "needs_review", "succeeded", "failed"]


class Observation(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", hide_input_in_errors=True)
    task_id: TaskId
    state: State


def decode_result(result: CallToolResult) -> dict:
    """Read the object from a successful MCP tool result."""
    if result.isError:
        raise ValueError("MCP reported a tool failure.")
    if result.structuredContent is not None:
        return result.structuredContent
    if len(result.content) != 1 or not isinstance(result.content[0], TextContent):
        raise ValueError("Expected one JSON text block or structured content.")
    import json

    text = result.content[0].text
    if len(text.encode("utf-8")) > 65_536:
        raise ValueError("Text tool result exceeds the sample's 64 KiB limit.")
    try:
        payload = json.loads(text)
    except ValueError:
        raise ValueError("Malformed tool result JSON.") from None
    if not isinstance(payload, dict):
        raise ValueError("Expected a JSON object.")
    return payload


def handoff(
    result: CallToolResult,
    project: Callable[[Mapping], Mapping],
    *,
    expected_id: str,
    observed_at: datetime,
    now: datetime,
    max_age: timedelta = timedelta(minutes=10),
) -> dict[str, str]:
    """Return the authorized operator action without retaining the raw payload."""
    if observed_at.utcoffset() is None or now.utcoffset() is None:
        raise ValueError("Both times must have timezone offsets.")
    age = now - observed_at
    if max_age <= timedelta(0) or age < timedelta(0) or age > max_age:
        raise ValueError("Observation is outside the allowed time window.")
    payload = decode_result(result)
    try:
        observation = Observation.model_validate(project(payload))
    except (ValidationError, KeyError, TypeError, ValueError):
        raise ValueError("Projected task evidence failed validation.") from None
    if observation.task_id != expected_id:
        raise ValueError("Observation belongs to another task.")
    return {
        "state": observation.state,
        "operator_action": {
            "waiting": "wait_for_a_fresh_observation",
            "needs_review": "send_to_operator_review",
            "succeeded": "inspect_authorized_outputs",
            "failed": "inspect_task_failure",
        }[observation.state],
    }
