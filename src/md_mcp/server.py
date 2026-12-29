"""md-mcp MCP server — Markdown section editor."""

from __future__ import annotations

import argparse
import asyncio
import functools
import os
import signal
import sys
from pathlib import Path
from typing import Any, Callable, TypeVar

import anyio
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.mcpserver.server import MCPServer

from md_mcp.document import MarkdownDocument, search_files as _search_files

_INSTRUCTIONS = (
    "Markdown section tools: prefer them to read/edit/write for .md files with headings. "
    "Tool names are unprefixed. "
    "Call get_index first: its `path` values (dot-separated headings, case-insensitive, "
    "literal dots escaped `\\.`) address every other tool. "
    "file_path/directory must be absolute: relative ones resolve against the server cwd; "
    "`~` expands. "
    'path="frontmatter" is the YAML block. '
    "Read: get_section. Search: search_sections (one file), search_files (many). "
    "Edit: get_section, patch_section (dry run), replace_section; "
    "add_section, replace_in_section, delete_section for the rest."
)


mcp = MCPServer("md-mcp", instructions=_INSTRUCTIONS)

# ---------------------------------------------------------------------------
# Path guard
# ---------------------------------------------------------------------------

_allowed_roots: list[Path] | None = None


def _check_path(file_path: str) -> Path:
    """Resolve *file_path* and verify it is within an allowed root.

    If ``_allowed_roots`` is ``None`` (unrestricted mode), only resolves the
    path.  Otherwise raises ``PermissionError`` when the resolved path is not
    relative to at least one allowed root.
    """
    resolved = Path(file_path).expanduser().resolve()
    if _allowed_roots is not None and not any(
        resolved.is_relative_to(root) for root in _allowed_roots
    ):
        raise PermissionError(f"path not under any allowed root: {file_path}")
    return resolved


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

_F = TypeVar("_F", bound=Callable[..., Any])


def _tool(fn: _F) -> _F:
    """Register *fn* as an MCP tool, surfacing exceptions to the client.

    MCPServer replaces the message of any exception other than ``ToolError``
    with a generic one, so domain exceptions are re-raised as ``ToolError``
    carrying their original message.
    """

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except ToolError:
            raise
        except Exception as exc:
            raise ToolError(str(exc)) from exc

    mcp.tool()(wrapper)
    return fn


@_tool
def get_index(file_path: str) -> dict[str, Any]:
    """Get a Markdown file's section tree. Call first: each node's path (plus heading, level, children) is the address all other tools take. YAML frontmatter appears as path \"frontmatter\"."""
    doc = MarkdownDocument(str(_check_path(file_path)))
    return doc.get_index()


@_tool
def get_section(
    file_path: str,
    path: str,
    depth: int | None = None,
) -> str:
    """Read a section's raw Markdown by path (from get_index). depth: 0 = own body only, 1 = plus children, omitted = all descendants. path=\"frontmatter\" returns the YAML text."""
    doc = MarkdownDocument(str(_check_path(file_path)))
    return doc.get_section(path, depth=depth)


@_tool
def search_sections(
    file_path: str,
    query: str,
    case_sensitive: bool = False,
    scope: str = "body",
) -> list[dict[str, Any]]:
    """Regex-search one file's section bodies, headings (scope) or both; case-insensitive unless case_sensitive. Own body only, not children. Returns path plus 1-based line matches; paths feed get_section."""
    doc = MarkdownDocument(str(_check_path(file_path)))
    return doc.search_sections(query, case_sensitive=case_sensitive, scope=scope)


@_tool
def search_files(
    directory: str,
    glob: str,
    query: str,
    scope: str = "body",
    case_sensitive: bool = False,
    limit: int = 100,
    max_file_bytes: int = 1048576,
) -> dict[str, Any]:
    """Regex-search many Markdown files: directory plus relative glob such as \"**/SKILL.md\" (no '..'). Same scope/case options. Returns file_path, path, line, text; matches' file_path and path feed get_section. limit default 100, max 1000; check truncated."""
    base = _check_path(directory)
    return _search_files(
        base,
        glob,
        query,
        scope=scope,
        case_sensitive=case_sensitive,
        limit=limit,
        max_file_bytes=max_file_bytes,
    )


@_tool
def add_section(
    file_path: str,
    heading: str,
    content: str,
    under: str | None = None,
    before: str | None = None,
    after: str | None = None,
) -> str:
    """Add a NEW section; use replace_section for existing ones. heading includes the #s (\"## Title\"); content excludes it. Place with one of under (last child), before or after (paths from get_index); none appends."""
    doc = MarkdownDocument(str(_check_path(file_path)))
    doc.add_section(heading, content, under=under, before=before, after=after)
    return "ok"


@_tool
def replace_section(file_path: str, path: str, new_content: str) -> str:
    """Replace an existing section's body, keeping its heading; new_content excludes the heading. Preview with patch_section first; for small changes use replace_in_section. path=\"frontmatter\" must stay a valid YAML mapping."""
    doc = MarkdownDocument(str(_check_path(file_path)))
    doc.replace_section(path, new_content)
    return "ok"


@_tool
def replace_in_section(
    file_path: str,
    path: str,
    old: str,
    new: str,
    replace_all: bool = False,
) -> str:
    """Replace exact text old with new inside one section; old must occur exactly once unless replace_all=true, else error and nothing is written. Returns a diff. Use for small edits."""
    doc = MarkdownDocument(str(_check_path(file_path)))
    return doc.replace_in_section(path, old, new, replace_all=replace_all)


@_tool
def patch_section(file_path: str, path: str, new_content: str) -> str:
    """Dry run of replace_section: returns a unified diff and writes nothing; empty means no change. Call before replace_section."""
    doc = MarkdownDocument(str(_check_path(file_path)))
    return doc.patch_section(path, new_content)


@_tool
def delete_section(
    file_path: str,
    path: str,
    include_children: bool = True,
) -> str:
    """Permanently delete a section and its children; include_children=false removes only heading and body and promotes children. To clear only the body, use replace_section with empty content."""
    doc = MarkdownDocument(str(_check_path(file_path)))
    doc.delete_section(path, include_children=include_children)
    return "ok"


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


async def _run_with_graceful_shutdown() -> None:
    """Run the MCP server with cooperative SIGTERM handling.

    Replaces the default SIGTERM handler (``SIG_DFL`` — immediate C-level kill)
    with anyio's signal receiver.  When SIGTERM arrives:

    1. Cooperative cancellation propagates through ``_mcp_server.run()``,
       so any in-flight tool-call handlers can run their ``finally`` blocks.
    2. A 1-second force-exit watchdog is started via ``asyncio.create_task``.
       This watchdog is *outside* the anyio task group and therefore survives
       scope cancellation.  If the graceful shutdown hangs (because
       ``stdio_server``'s ``stdin_reader`` task is blocked in a worker thread
       waiting for data on the still-open stdin pipe), the watchdog calls
       ``os._exit(0)`` after one second, terminating the process cleanly.
    3. If the process exits normally before the watchdog fires (e.g. stdin EOF
       closes the pipe), the asyncio event loop shuts down and cancels the
       pending watchdog task.

    The normal stdin-EOF shutdown path is preserved: when ``run_stdio_async()``
    returns on its own, the task group exits without the watchdog ever firing.

    Note: ``asyncio.create_task`` and ``asyncio.sleep`` are used intentionally
    (not anyio equivalents) so the watchdog task is scheduled directly on the
    asyncio event loop and survives anyio scope cancellation.  This requires the
    asyncio backend, which is what ``anyio.run()`` uses by default and what
    ``main()`` relies on.
    """
    with anyio.open_signal_receiver(signal.SIGTERM) as sigterm:
        # Signal handler is now installed.  Emit a marker so tests (and
        # operators) can detect reliably when it is safe to send SIGTERM.
        print("SIGTERM-handler-ready", file=sys.stderr, flush=True)
        async with anyio.create_task_group() as tg:

            async def _watch_sigterm() -> None:
                async for _ in sigterm:
                    # Start a force-exit watchdog outside the task group so it
                    # survives scope cancellation.  It gives the cooperative
                    # cancellation path 1 second to complete in-flight handler
                    # ``finally`` blocks, then calls os._exit(0) to break out of
                    # any thread-level hang (e.g. the stdin_reader worker thread
                    # blocked on readline() of an open pipe).
                    # asyncio.create_task (not anyio) is intentional — see docstring.
                    async def _force_exit() -> None:
                        await asyncio.sleep(1.0)
                        os._exit(0)

                    asyncio.create_task(_force_exit())
                    tg.cancel_scope.cancel()
                    return

            tg.start_soon(_watch_sigterm)
            try:
                await mcp.run_stdio_async()
            finally:
                # Cancel _watch_sigterm when run_stdio_async() returns (stdin
                # EOF normal path) so the task group exits without waiting for
                # a signal that will never come.
                tg.cancel_scope.cancel()


def main() -> None:
    """Run the md-mcp MCP server over stdio."""
    global _allowed_roots  # global assignment is intentional — CLI sets allowed roots

    parser = argparse.ArgumentParser(
        description="md-mcp: MCP server for Markdown section editing"
    )
    parser.add_argument(
        "--allow-root",
        metavar="PATH",
        action="append",
        dest="allow_roots",
        default=None,
        help=(
            "Restrict file access to this directory (may be repeated). "
            "If not set, all paths are accessible (unrestricted mode)."
        ),
    )
    args = parser.parse_args()

    if args.allow_roots is None:
        print(
            "WARNING: md-mcp is running in unrestricted mode — "
            "any readable/writable file is accessible. "
            "Pass --allow-root <path> to restrict access.",
            file=sys.stderr,
        )
        _allowed_roots = None
    else:
        _allowed_roots = [Path(p).expanduser().resolve() for p in args.allow_roots]

    anyio.run(_run_with_graceful_shutdown)
