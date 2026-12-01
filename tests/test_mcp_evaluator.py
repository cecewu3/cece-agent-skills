"""Exercise the optional evaluator with local fixtures and simulated model responses."""

import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, MagicMock, Mock, patch


SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "mcp-builder" / "scripts"


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


evaluation = load_script("evaluation")


class EvaluatorCLI(unittest.TestCase):
    def test_help_and_invalid_xml_work_without_optional_packages(self):
        with tempfile.TemporaryDirectory() as tmp:
            case = Path(tmp) / "缺少答案.xml"
            case.write_text("<evaluation><qa_pair><question>楼层？</question></qa_pair></evaluation>",
                            encoding="utf-8")
            command = [sys.executable, "-S", str(SCRIPTS / "evaluation.py")]
            env = {**os.environ, "PYTHONPATH": "", "PYTHONIOENCODING": "cp1252"}
            help_result = subprocess.run(command + ["--help"], env=env, capture_output=True)
            self.assertEqual(help_result.returncode, 0, help_result.stderr)
            self.assertIn(b"--allow-tool", help_result.stdout)
            failed = subprocess.run(command + [str(case)], env=env, capture_output=True)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn(case.name, failed.stderr.decode("utf-8"))
            self.assertIn("answer", failed.stderr.decode("utf-8"))

    def test_rejects_empty_suite(self):
        with tempfile.TemporaryDirectory() as tmp:
            case = Path(tmp) / "empty.xml"
            case.write_text("<evaluation/>", encoding="utf-8")
            with self.assertRaises(ValueError):
                evaluation.parse_evaluation_file(case)


class EvaluatorTools(unittest.IsolatedAsyncioTestCase):
    async def test_repeated_model_requests_stop_with_an_incomplete_result(self):
        reply = SimpleNamespace(stop_reason="tool_use", content=[
            SimpleNamespace(type="tool_use", id="lookup", name="lookup", input={})])
        create = Mock(return_value=reply)
        client = SimpleNamespace(messages=SimpleNamespace(create=create))
        connection = SimpleNamespace(call_tool=AsyncMock(return_value={"content": []}))
        with patch.object(evaluation, "MAX_MODEL_ROUNDS", 3), contextlib.redirect_stdout(io.StringIO()):
            result = await evaluation.evaluate_single_task(
                client, "test-model", {"question": "楼层？", "answer": "三楼"},
                [{"name": "lookup"}], connection, 0,
            )
        self.assertEqual(create.call_count, 3)
        self.assertEqual(connection.call_tool.await_count, 2)
        self.assertEqual(result["score"], 0)
        self.assertIsNone(result["actual"])
        self.assertIn("Incomplete", result["feedback"])

    async def test_read_only_selection_across_pages_and_reviewed_legacy_name(self):
        # No transport is opened. Only MCP SDK imports need stand-ins.
        sdk_modules = {name: Mock() for name in ("mcp", "mcp.client.sse", "mcp.client.stdio",
                                                  "mcp.client.streamable_http")}
        with patch.dict(sys.modules, sdk_modules):
            connections = load_script("connections")
        connection = connections.MCPConnectionStdio("unused")

        def tool(name, read_only=None, destructive=None):
            annotations = None
            if read_only is not None or destructive is not None:
                annotations = SimpleNamespace(readOnlyHint=read_only, destructiveHint=destructive)
            return SimpleNamespace(name=name, description="", inputSchema={"type": "object"},
                                   annotations=annotations)

        async def list_tools(cursor=None):
            if cursor is None:
                return SimpleNamespace(tools=[tool("legacy"), tool("write", False)], nextCursor="two")
            self.assertEqual(cursor, "two")
            return SimpleNamespace(tools=[tool("read", True), tool("conflicting", True, True)],
                                   nextCursor=None)

        connection.session = SimpleNamespace(list_tools=list_tools)
        self.assertEqual([item["name"] for item in await connection.list_tools()], ["read"])
        self.assertEqual([item["name"] for item in await connection.list_tools(["legacy"])], ["legacy"])
        for name in ("write", "conflicting", "unknown"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                await connection.list_tools([name])

    async def test_stdio_arguments_utf8_report_and_batched_model_calls(self):
        connection = MagicMock()
        connection.__aenter__.return_value = connection
        connection.list_tools = AsyncMock(return_value=[{"name": "lookup", "input_schema": {"type": "object"}}])
        payload = {"content": [{"type": "text", "text": "三楼"}], "structuredContent": {"floor": 3}}
        connection.call_tool = AsyncMock(return_value=payload)
        create_connection = Mock(return_value=connection)
        create_message = Mock(side_effect=[
            SimpleNamespace(stop_reason="tool_use", content=[
                SimpleNamespace(type="tool_use", id="one", name="lookup", input={"id": "AP-01"}),
                SimpleNamespace(type="tool_use", id="two", name="delete", input={"id": "AP-01"}),
            ]),
            SimpleNamespace(stop_reason="end_turn", content=[
                SimpleNamespace(type="text", text="<summary>按资产号查询</summary>"),
                SimpleNamespace(type="text", text="<response>三楼</response>"),
            ]),
        ])
        client = SimpleNamespace(messages=SimpleNamespace(create=create_message))
        modules = {"anthropic": SimpleNamespace(Anthropic=lambda: client),
                   "connections": SimpleNamespace(create_connection=create_connection)}
        with tempfile.TemporaryDirectory() as tmp:
            case, report = Path(tmp) / "现场 资产.xml", Path(tmp) / "验收 结果.md"
            case.write_text("<evaluation><qa_pair><question>在哪一层？</question>"
                            "<answer>三楼</answer></qa_pair></evaluation>", encoding="utf-8")
            argv = [str(case), "-c", "my python", "-a", "带空格的 服务.py",
                    "--arg=--folder", "--arg", "site data", "--allow-tool", "lookup", "-o", str(report)]
            with patch.dict(sys.modules, modules), patch.dict(os.environ, {"ANTHROPIC_MODEL": "test-model"}):
                with contextlib.redirect_stdout(io.StringIO()):
                    await evaluation.main(argv)
            report_text = report.read_text(encoding="utf-8")
        self.assertIn("1/1", report_text)
        self.assertIn("三楼", report_text)
        self.assertIn("按资产号查询", report_text)
        server = create_connection.call_args.kwargs
        self.assertEqual(server["command"], "my python")
        self.assertEqual(server["args"], ["带空格的 服务.py", "--folder", "site data"])
        connection.call_tool.assert_awaited_once_with("lookup", {"id": "AP-01"})
        self.assertEqual(create_message.call_args.kwargs["model"], "test-model")
        results = create_message.call_args.kwargs["messages"][-1]["content"]
        self.assertEqual([block["tool_use_id"] for block in results], ["one", "two"])
        self.assertEqual(json.loads(results[0]["content"]), payload)
        self.assertTrue(results[1]["is_error"])

    async def test_matching_answer_requires_a_successful_tool_call(self):
        answer = SimpleNamespace(stop_reason="end_turn", content=[
            SimpleNamespace(type="text", text="<response>三楼</response>")])
        lookup = SimpleNamespace(stop_reason="tool_use", content=[
            SimpleNamespace(type="tool_use", id="one", name="lookup", input={})])
        for responses, expected_calls in (([answer], 0), ([lookup, answer], 1)):
            with self.subTest(expected_calls=expected_calls):
                create = Mock(side_effect=responses)
                client = SimpleNamespace(messages=SimpleNamespace(create=create))
                connection = SimpleNamespace(call_tool=AsyncMock(return_value={"content": [], "isError": True}))
                with contextlib.redirect_stdout(io.StringIO()):
                    result = await evaluation.evaluate_single_task(
                        client, "test-model", {"question": "楼层？", "answer": "三楼"},
                        [{"name": "lookup", "input_schema": {"type": "object"}}], connection, 0,
                    )
                self.assertEqual(result["actual"], "三楼")
                self.assertEqual(result["num_tool_calls"], expected_calls)
                self.assertEqual(result["successful_calls"], 0)
                self.assertEqual(result["score"], 0)
