# Proposal

## Why

Native tool descriptions are sent every turn; long docstrings waste context and hurt discovery.

## What Changes

- Cut each tool description to at most 250 characters, verb-first
- Move shared guidance (absolute file_path, get_index first, path semantics, call order) into one server `instructions` string (at most 600 chars)

## Capabilities

### New Capabilities

### Modified Capabilities
- `tools`: Description-quality requirements for md tools

## Impact

src/md_mcp/server.py, tests, openspec/specs/tools. Consumers expose md tools natively (codemode false), so descriptions are sent every turn.

## Product intent

Actors: LLM agents editing Markdown by section. Job: discover and correctly use md tools cheaply. Must keep: get_index-first rule, path and frontmatter semantics, preview-then-commit order. Trust: local user files.
