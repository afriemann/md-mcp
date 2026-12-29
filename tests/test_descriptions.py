"""Tests for the MCP tool descriptions and server instructions."""

from __future__ import annotations

import pytest

from md_mcp.server import mcp

EXPECTED_TOOL_COUNT = 9
MAX_DESCRIPTION_CHARS = 250
MAX_INSTRUCTIONS_CHARS = 600
EXPECTED_LEADING_WORDS = {
    "get_index": "Get",
    "get_section": "Read",
    "search_sections": "Regex-search",
    "search_files": "Regex-search",
    "add_section": "Add",
    "replace_section": "Replace",
    "replace_in_section": "Replace",
    "patch_section": "Dry",
    "delete_section": "Permanently",
}


async def _descriptions() -> dict[str, str]:
    tools = await mcp.list_tools()
    return {tool.name: tool.description or "" for tool in tools}


class TestToolDescriptions:
    """Each tool description stays short and points to the shared guidance."""

    @pytest.mark.asyncio
    async def test_nine_tools_are_registered(self) -> None:
        assert len(await _descriptions()) == EXPECTED_TOOL_COUNT

    @pytest.mark.asyncio
    async def test_every_description_is_at_most_250_chars(self) -> None:
        for name, description in (await _descriptions()).items():
            assert len(description) <= MAX_DESCRIPTION_CHARS, (
                f"{name} description is {len(description)} chars"
            )

    @pytest.mark.asyncio
    async def test_no_description_repeats_absolute_path_statement(self) -> None:
        for name, description in (await _descriptions()).items():
            assert "absolute" not in description.lower(), name

    @pytest.mark.asyncio
    async def test_get_index_description_says_call_first(self) -> None:
        assert "first" in (await _descriptions())["get_index"]

    @pytest.mark.asyncio
    async def test_get_section_description_names_get_index_as_path_source(
        self,
    ) -> None:
        assert "get_index" in (await _descriptions())["get_section"]

    @pytest.mark.asyncio
    async def test_add_section_description_names_get_index_as_path_source(
        self,
    ) -> None:
        assert "get_index" in (await _descriptions())["add_section"]

    @pytest.mark.asyncio
    async def test_leading_word_of_each_description_is_expected(self) -> None:
        descriptions = await _descriptions()
        assert descriptions.keys() == EXPECTED_LEADING_WORDS.keys()
        for name, description in descriptions.items():
            assert description.split()[0] == EXPECTED_LEADING_WORDS[name], name

    @pytest.mark.asyncio
    async def test_search_files_description_says_glob_is_relative(self) -> None:
        assert "relative" in (await _descriptions())["search_files"]

    @pytest.mark.asyncio
    async def test_patch_section_description_points_to_replace_section(self) -> None:
        assert "replace_section" in (await _descriptions())["patch_section"]

    @pytest.mark.asyncio
    async def test_add_section_description_points_to_replace_section(self) -> None:
        assert "replace_section" in (await _descriptions())["add_section"]

    @pytest.mark.asyncio
    async def test_delete_section_description_points_to_replace_section(self) -> None:
        assert "replace_section" in (await _descriptions())["delete_section"]


class TestServerInstructions:
    """Shared guidance lives once in the server instructions."""

    def test_instructions_are_at_most_600_chars(self) -> None:
        instructions = mcp.instructions or ""
        assert 0 < len(instructions) <= MAX_INSTRUCTIONS_CHARS

    @pytest.mark.parametrize(
        "term", ["get_index", "absolute", "patch_section", "unprefixed"]
    )
    def test_instructions_mention_required_term(self, term: str) -> None:
        assert term in (mcp.instructions or "")

    def test_instructions_order_patch_section_before_replace_section(self) -> None:
        instructions = mcp.instructions or ""
        assert instructions.index("patch_section") < instructions.index(
            "replace_section"
        )
