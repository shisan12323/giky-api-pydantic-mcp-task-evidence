# Typed Giky API MCP evidence for handoffs

A campaign delivery system may receive a successful MCP response while the task it describes still needs review. This example takes a saved, already-authorized read of an existing [Giky API](https://gikyapi.com/) task and produces a small operator handoff.

The MCP wrapper handles the Python SDK's CallToolResult structured content or one JSON text block. Bring a projection for your client version. Map the returned task ID and status to the sample's two fields; use waiting for ordinary nonterminal observations, and preserve needs_review, succeeded and failed. Then pass the original expected task ID, observation time and current time. Pydantic applies a strict schema; stale, future, cross-task or unknown observations fail closed. Successful validation returns the state and next operator step without retaining the raw provider fields or result links.

    python -m pip install -r requirements.txt
    python verify.py

The examples use synthetic observations. The library makes no network request, validates no credential, and neither submits a new task nor downloads an asset. Bring authorized task evidence from your own client, and keep your API key outside the fixture. See the [Giky MCP guide](https://gikyapi.com/docs/mcp/) for its documented task-read and authentication options. Generation can consume prepaid credits; it is outside this example.
