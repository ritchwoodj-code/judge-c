"""The 5 tools the agent gets inside the task container, served as a colocated vf.Toolset.

The tool bodies, descriptions and schemas live in tools_core.py, which mcp_server.py also serves.
"""

from __future__ import annotations

import verifiers.v1 as vf

from . import tools_core
from .tools_core import (
    DEFAULT_API,
    DEFAULT_DB,
    DEFAULT_WORKSPACE,
    HTTP_TIMEOUT_S,
    READ_CAP,
    ROW_CAP,
    SQL_TIME_LIMIT_S,
    WRITE_CAP,
)

__all__ = [
    "DEFAULT_API", "DEFAULT_DB", "DEFAULT_WORKSPACE", "HTTP_TIMEOUT_S", "READ_CAP", "ROW_CAP",
    "SQL_TIME_LIMIT_S", "WRITE_CAP", "JudgeCTools",
]


def _described(fn):
    """Set the method docstring from tools_core.TOOLS, so the MCP description has one source."""
    fn.__doc__ = tools_core.DESCRIPTIONS[fn.__name__]
    return fn


class JudgeCTools(vf.Toolset[vf.ToolsetConfig]):
    """Workspace files, a read-only SQL view of the project DB, and the document-control API."""

    @vf.tool
    @_described
    def read_file(self, path: str) -> dict:
        return tools_core.read_file(path)

    @vf.tool
    @_described
    def write_file(self, path: str, content: str) -> dict:
        return tools_core.write_file(path, content)

    @vf.tool
    @_described
    def sql_query(self, sql: str) -> dict:
        return tools_core.sql_query(sql, time_limit_s=SQL_TIME_LIMIT_S)

    @vf.tool
    @_described
    def api_get(self, path: str, params: dict | None = None) -> dict:
        return tools_core.api_get(path, params)

    @vf.tool
    @_described
    def api_post(self, path: str, body: dict | None = None) -> dict:
        return tools_core.api_post(path, body)


if __name__ == "__main__":
    JudgeCTools.run()
