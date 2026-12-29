# Tasks

## 1. Tests (red)

- [x] 1.1 Add tests/test_descriptions.py: (a) every tool from `await mcp.list_tools()` has description <=250 chars and 9 tools exist; (b) the server instructions (MCPServer `instructions` attribute) are non-empty, <=600 chars, contain 'get_index', 'absolute' and 'patch_section'; (c) get_index description contains 'first'; add_section and replace_section descriptions contain 'get_index'/'replace_section' cross-refs as specified; patch_section description contains 'replace_section'; (d) no tool description contains the word 'absolute'. Run and confirm failures.

## 2. Implementation

- [x] 2.1 In src/md_mcp/server.py set `mcp = MCPServer("md-mcp", instructions=_INSTRUCTIONS)` with the agent-engineer text and replace each tool docstring with the agent-engineer description (docstring body only that text).

## 3. Verification

- [x] 3.1 Run full test suite and linters; all pass.
