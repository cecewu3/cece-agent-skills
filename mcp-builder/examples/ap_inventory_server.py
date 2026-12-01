"""Serve the synthetic AP inventory over MCP stdio."""

import json
from pathlib import Path
from typing import Annotated

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import Field


fixture = json.loads(Path(__file__).with_name("ap-inventory.json").read_text(encoding="utf-8"))
tool = fixture["tool"]
AssetId = Annotated[str, Field(pattern=tool["inputSchema"]["properties"]["asset_id"]["pattern"])]
server = FastMCP("AP inventory")


@server.tool(
    description=tool["description"],
    annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False),
)
def get_access_point(asset_id: AssetId) -> dict[str, object]:
    for access_point in fixture["access_points"]:
        if access_point["asset_id"] == asset_id:
            return {"access_point": access_point}
    return {"error": "not_found"}


if __name__ == "__main__":
    server.run(transport="stdio")
