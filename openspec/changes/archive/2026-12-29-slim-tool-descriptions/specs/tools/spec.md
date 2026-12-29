# Spec Delta

## ADDED Requirements

### Requirement: Tool descriptions are short and shared guidance lives in server instructions

Each MCP tool description SHALL be at most 250 characters and SHALL open with a verb and the key noun within its first 100 characters. The server SHALL set an `instructions` string of at most 600 characters that states once: the tool names are unprefixed, `file_path` must be absolute (a relative path resolves against the server's cwd), `path` values come from `get_index`, and the preferred call order. Individual descriptions SHALL NOT repeat the absolute-path statement.

#### Scenario: Descriptions respect the length ceiling

- **WHEN** the registered tool descriptions are listed
- **THEN** every description is at most 250 characters and its first 100 characters contain a verb

#### Scenario: Server instructions are set

- **WHEN** the server is initialised
- **THEN** the instructions string is at most 600 characters and mentions get_index, absolute file_path and the preview-then-commit order

## MODIFIED Requirements

### Requirement: get_index description identifies it as the required entry point

The `get_index` tool description SHALL tell the agent to call it first because its `path` values are the addresses every other tool takes, and the server `instructions` SHALL state that call order and that `file_path` must be absolute.

#### Scenario: Description communicates get_index as prerequisite

- **WHEN** an agent reads the get_index tool description
- **THEN** the description contains an instruction to call get_index first and says its path values are used by other tools

### Requirement: Path-dependent tool descriptions reference get_index as path source

The descriptions of `get_section`, `add_section` and `replace_section` SHALL name `get_index` as the path source, directly or through the server `instructions`, and the remaining path-dependent tools SHALL be covered by the server `instructions`.

#### Scenario: get_section description names get_index as path source

- **WHEN** an agent reads the get_section tool description
- **THEN** the description states that the path argument comes from get_index

#### Scenario: Mutating tool descriptions name get_index as path source

- **WHEN** an agent reads the descriptions of the mutating tools and the server instructions
- **THEN** the description of add_section and replace_section names get_index, and the server instructions cover patch_section, replace_in_section and delete_section

### Requirement: Mutating tool descriptions signal preference over generic file-write tools

The server `instructions` SHALL state that the section tools are preferred over generic read/edit/write tools for Markdown files with headings.

#### Scenario: replace_section description signals structured-tool preference

- **WHEN** an agent reads the server instructions
- **THEN** the server instructions state the section tools are preferred over generic file tools for Markdown with headings

### Requirement: search_sections description promotes the heading exclusion caveat

The `search_sections` tool description SHALL state that matching is case-insensitive unless `case_sensitive` is set, and that a `scope` option selects section bodies, headings or both, searching each section's own body only and not its children.

#### Scenario: Heading-exclusion caveat is visible before the response schema

- **WHEN** an agent reads the search_sections tool description
- **THEN** the description states it searches each section's own body only, not children, and offers a scope option for headings

#### Scenario: case_sensitive default is stated in prose

- **WHEN** an agent reads the search_sections tool description
- **THEN** the description states matching is case-insensitive unless case_sensitive is set
### Requirement: replace_section description references patch_section as the recommended pre-write step

The `replace_section` tool description SHALL reference `patch_section` as the recommended dry-run preview step to call before writing. The `patch_section` description SHALL identify itself as the dry run of `replace_section` and SHALL instruct agents to call it before `replace_section`.

#### Scenario: replace_section description contains workflow guidance

- **WHEN** an agent reads the `replace_section` tool description
- **THEN** the description references `patch_section` and describes the recommended call sequence: preview with `patch_section`, then commit with `replace_section`

#### Scenario: patch_section description instructs calling it before replace_section

- **WHEN** an agent reads the `patch_section` tool description
- **THEN** the description states it is the dry run of `replace_section` and instructs calling it before `replace_section`
