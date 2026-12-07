"""Read-only GDSII and OASIS metadata over MCP stdio."""

import argparse
import json
import stat
from pathlib import Path
from typing import Literal

from ._native import _inventory_summary_json

try:
    from mcp.server import MCPServer
    from mcp.server.mcpserver.exceptions import ToolError
    from mcp.types import ToolAnnotations
    from typing_extensions import TypedDict
except ModuleNotFoundError:
    raise SystemExit(
        'Install the MCP extra with pip install "layouttk[mcp]".'
    ) from None


class _Layer(TypedDict):
    number: int
    datatype: int
    has_shapes: bool
    has_text: bool
    shape_names: list[str]
    text_names: list[str]


class _LayerNameRule(TypedDict):
    name: str
    text: bool
    layers: tuple[int | None, int | None]
    datatypes: tuple[int | None, int | None]


class _InventorySummary(TypedDict):
    format: Literal["gds", "oas"]
    name: str
    dbu_nm: float
    top_cells: list[str]
    selected_top: str | None
    layers: list[_Layer]
    layer_names: list[_LayerNameRule]


class _Result(TypedDict):
    schema_version: Literal[1]
    status: Literal["ok"]
    report: _InventorySummary


def _server(root: Path, max_file_bytes: int, oas_budget_bytes: int) -> MCPServer:
    server = MCPServer("layouttk")

    @server.tool(
        structured_output=True,
        annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
    )
    def layout_metadata(path: str) -> _Result:
        """Read DBU in nanometres, top-cell names, layer/type pairs and embedded layer names.

        Pass a local GDSII or OASIS file path relative to the configured root or
        an absolute path within that root. The report scans all cell definitions.
        """
        if not path:
            raise ToolError("Provide a GDSII or OASIS file path.")
        try:
            source = (root / path).resolve(strict=True)
            if not source.is_relative_to(root):
                raise ToolError("The file must be inside the configured root.")
            info = source.stat()
            if not stat.S_ISREG(info.st_mode):
                raise ToolError("The path must point to a regular file.")
            if info.st_size > max_file_bytes:
                raise ToolError(
                    f"The file exceeds the {max_file_bytes}-byte input limit."
                )
            report = json.loads(_inventory_summary_json(source, oas_budget_bytes))
        except (OSError, ValueError, RuntimeError) as error:
            raise ToolError(str(error)) from error
        return {"schema_version": 1, "status": "ok", "report": report}

    return server


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", required=True, type=Path, help="Directory allowed for local reads."
    )
    parser.add_argument("--max-file-bytes", type=int, default=512 * 1024**2)
    parser.add_argument("--oas-budget-bytes", type=int, default=512 * 1024**2)
    args = parser.parse_args()
    if args.max_file_bytes <= 0 or not 0 < args.oas_budget_bytes <= 2**63 - 1:
        parser.error(
            "Byte limits must be positive, and the OASIS budget must fit in 63 bits."
        )
    try:
        root = args.root.resolve(strict=True)
    except (OSError, RuntimeError) as error:
        parser.error(str(error))
    if not root.is_dir():
        parser.error("--root must point to an existing directory.")
    _server(root, args.max_file_bytes, args.oas_budget_bytes).run()


if __name__ == "__main__":
    main()
