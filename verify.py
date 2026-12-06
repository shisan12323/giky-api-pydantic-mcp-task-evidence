from datetime import datetime, timedelta, timezone
import json
import unittest

from mcp.types import CallToolResult, TextContent
from pydantic import __version__

from mcp_task_evidence import handoff


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 6, tzinfo=timezone.utc)
        self.raw = {"fixture_id": "sandbox-media-1", "status": "needs_review",
                    "private_asset": "https://example.invalid/private"}

    def run_case(self, result, *, offset=timedelta(0), expected_id="sandbox-media-1"):
        return handoff(
            result,
            lambda value: {"task_id": value["fixture_id"], "state": value["status"]},
            expected_id=expected_id,
            observed_at=self.now-offset,
            now=self.now,
        )

    def test_native_mcp_structured_status(self):
        result = CallToolResult(content=[], structuredContent=self.raw)
        self.assertEqual(self.run_case(result), {
            "state": "needs_review", "operator_action": "send_to_operator_review",
        })

    def test_native_mcp_text_success(self):
        result = CallToolResult(content=[TextContent(
            type="text", text=json.dumps({**self.raw, "status": "succeeded"}),
        )])
        self.assertEqual(self.run_case(result)["operator_action"], "inspect_authorized_outputs")

    def test_mcp_tool_error_wins(self):
        with self.assertRaisesRegex(ValueError, "MCP reported"):
            self.run_case(CallToolResult(content=[], isError=True, structuredContent=self.raw))

    def test_rejects_status_drift_and_wrong_task(self):
        result = CallToolResult(content=[], structuredContent=self.raw)
        with self.assertRaisesRegex(ValueError, "another task"):
            self.run_case(result, expected_id="sandbox-media-2")
        with self.assertRaisesRegex(ValueError, "failed validation"):
            self.run_case(CallToolResult(content=[], structuredContent={**self.raw, "status": 7}))

    def test_rejects_stale_future_and_ambiguous_evidence(self):
        result = CallToolResult(content=[], structuredContent=self.raw)
        for offset in (timedelta(minutes=11), -timedelta(seconds=1)):
            with self.assertRaisesRegex(ValueError, "time window"):
                self.run_case(result, offset=offset)
        block = TextContent(type="text", text=json.dumps(self.raw))
        with self.assertRaisesRegex(ValueError, "one JSON text block"):
            self.run_case(CallToolResult(content=[block, block]))


if __name__ == "__main__":
    assert __version__ == "2.14.4"
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(EvidenceTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)
    print("Pydantic 2.14.4 and MCP SDK 1.29.0 verified synthetic task evidence in five tests.")
