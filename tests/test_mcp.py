"""Exercise the installed MCP server with an SDK client over stdio."""

import asyncio
import sys
from contextlib import asynccontextmanager

import pytest

pytest.importorskip("mcp")

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


@asynccontextmanager
async def connect(root, *options):
    params = StdioServerParameters(
        command=sys.executable,
        args=["-I", "-m", "layouttk.mcp", "--root", str(root), *options],
    )
    async with (
        stdio_client(params) as (read, write),
        ClientSession(read, write) as client,
    ):
        await client.initialize()
        yield client


@pytest.fixture
def layouts(tmp_path):
    import klayout.db as kdb

    root = tmp_path / "layouts"
    root.mkdir()
    layout = kdb.Layout()
    layout.dbu = 0.0005
    top = layout.create_cell("TOP")
    child = layout.create_cell("DEVICE")
    top.insert(kdb.CellInstArray(child.cell_index(), kdb.Trans(10, 10)))
    top.shapes(layout.layer(kdb.LayerInfo(67, 21, "PORT"))).insert(
        kdb.Text("PIN", kdb.Trans())
    )
    child.shapes(layout.layer(kdb.LayerInfo(67, 20, "WG"))).insert(
        kdb.Box(0, 0, 10, 20)
    )
    for name in ("named chip.oas", "unnamed chip.gds"):
        layout.write(str(root / name))
    layout.write(str(tmp_path / "outside.oas"))
    (root / "invalid.oas").write_bytes(b"not a layout")
    return root


def test_mcp_lists_typed_metadata_and_reads_both_formats(layouts):
    async def check():
        async with connect(layouts) as client:
            (tool,) = (await client.list_tools()).tools
            assert tool.name == "layout_metadata"
            assert tool.annotations.read_only_hint
            assert tool.input_schema["properties"]["path"]["type"] == "string"
            assert "report" in tool.output_schema["required"]

            for path, format_name, shape_names, text_names in (
                ("named chip.oas", "oas", ["WG"], ["PORT"]),
                (str(layouts / "unnamed chip.gds"), "gds", [], []),
            ):
                result = await client.call_tool(tool.name, {"path": path})
                assert not result.is_error, result.content
                content = result.structured_content
                assert content["schema_version"] == 1
                assert content["status"] == "ok"
                report = content["report"]
                assert report["format"] == format_name
                assert report["dbu_nm"] == pytest.approx(0.5)
                assert report["top_cells"] == ["TOP"]
                assert report["selected_top"] is None
                assert report["layers"] == [
                    {
                        "number": 67,
                        "datatype": 20,
                        "has_shapes": True,
                        "has_text": False,
                        "shape_names": shape_names,
                        "text_names": [],
                    },
                    {
                        "number": 67,
                        "datatype": 21,
                        "has_shapes": False,
                        "has_text": True,
                        "shape_names": [],
                        "text_names": text_names,
                    },
                ]
                if format_name == "oas":
                    assert {
                        "name": "PORT",
                        "text": True,
                        "layers": [67, 67],
                        "datatypes": [21, 21],
                    } in report["layer_names"]
                else:
                    assert report["layer_names"] == []

    asyncio.run(check())


def test_mcp_rejects_non_layouts_and_paths_outside_root(layouts):
    async def check():
        async with connect(layouts) as client:
            for path, reason in (
                ("invalid.oas", "unrecognized file header"),
                ("../outside.oas", "inside the configured root"),
                (".", "regular file"),
            ):
                result = await client.call_tool("layout_metadata", {"path": path})
                assert result.is_error
                assert reason in result.content[0].text

    asyncio.run(check())


@pytest.mark.parametrize(
    ("option", "reason"),
    [
        ("--max-file-bytes", "input limit"),
        ("--oas-budget-bytes", "budget"),
    ],
)
def test_mcp_applies_file_and_decoder_budgets(layouts, option, reason):
    async def check():
        async with connect(layouts, option, "1") as client:
            result = await client.call_tool(
                "layout_metadata", {"path": "named chip.oas"}
            )
            assert result.is_error
            assert reason in result.content[0].text

    asyncio.run(check())
