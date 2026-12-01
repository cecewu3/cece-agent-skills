"""Exercise the packaged AP lookup through a real MCP client."""

from datetime import timedelta
from importlib.util import find_spec
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(find_spec("mcp"), "The optional MCP Python SDK is needed for the stdio example")
class PackagedMcpServer(unittest.IsolatedAsyncioTestCase):
    async def test_lookup_over_stdio(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        with tempfile.TemporaryDirectory() as work:
            packages = Path(work) / "packages"
            installed = Path(work) / "技能 安装"
            subprocess.run(
                [sys.executable, str(ROOT / "scripts/package_skills.py"), "--output-dir", str(packages)],
                cwd=work, check=True, stdout=subprocess.DEVNULL,
            )
            with ZipFile(packages / "mcp-builder.zip") as archive:
                archive.extractall(installed)
            examples = installed / "mcp-builder" / "examples"
            fixture = json.loads((examples / "ap-inventory.json").read_text(encoding="utf-8"))
            server = StdioServerParameters(
                command=sys.executable, args=[str(examples / "ap_inventory_server.py")], cwd=work,
            )
            async with stdio_client(server) as (reader, writer):
                async with ClientSession(reader, writer, read_timeout_seconds=timedelta(seconds=30)) as session:
                    await session.initialize()
                    tools = (await session.list_tools()).tools
                    self.assertEqual([tool.name for tool in tools], [fixture["tool"]["name"]])
                    self.assertTrue(tools[0].annotations.readOnlyHint)
                    for case in fixture["cases"]:
                        with self.subTest(case=case["id"]):
                            reply = await session.call_tool(tools[0].name, case["arguments"])
                            if case["expected"].get("rejected"):
                                self.assertTrue(reply.isError)
                                self.assertIn("asset_id", reply.content[0].text)
                            else:
                                self.assertFalse(reply.isError, reply.content)
                                expected = case["expected"]["result"]
                                self.assertEqual(reply.structuredContent, expected)
                                self.assertEqual(json.loads(reply.content[0].text), expected)
