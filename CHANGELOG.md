# Changelog

All notable changes to the image-scoring hub are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the hub uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed

- The hub icon in `assets/` is now a camera aperture instead of the V.
- The workspace file and the Cursor MCP example label the engine folder `synth-photo-engine` (was `image-scoring-pipeline`). Update a local `.cursor/mcp.json` copied from the example.
- The workspace file, `repos.manifest.json` and `docs/LAYOUT.md` use the folder name `synth-photo-lab` (was `image-scoring-skills`).
- The workspace file and `repos.manifest.json` use the new folder names `synth-photo-design` (was `image-scoring-ui`) and `synth-agent-framework` (was `synthet-code-framework`); so does `scripts/framework-adopt.ps1`.
- The project Codex config no longer defines `llmwiki-ro-core` and `jev-rw-systemone`. Both come from `~/.codex/config.toml`, because a project entry with its own `command` stops Codex when the user entry has a `url`. It also no longer sets `JEV_MODEL` for this project.

### Added

- Register `driftara`, the gallery's single MCP server and CLI, in the hub's Claude Code, Cursor and Codex configs, next to `vexlum`.

## [0.3.0] — 2026-11-01

### Changed

- Sibling layout is now the only layout: the nested `image-scoring-*` submodules are removed, and
  sibling repositories live next to the hub under `D:\Projects` (`repos.manifest.json`,
  `docs/LAYOUT.md`).
- `okf_lint.py` skips the git-ignored `docs/_local/` folder by default, so the documented docs
  lint passes locally.
- The frontmatter checker skips the metadata and link checks for generated
  `framework-<command>` and `project-rule-<rule>` skill aliases.

### Added

- Kestrel registered as a local sibling in the manifest, README and workspace.
- `llmwiki-ro-core` MCP server for Codex; explicit transport types in `.mcp.json`.
- Shared library skills, a skill-local harness runtime, and the generated framework command
  aliases, with their Cursor and Codex copies; Antigravity agent and rule copies under `.agents/`.
- Pipeline rename guide and completion script (`scripts/finish-rename-backend-to-pipeline.ps1`),
  which repairs every linked worktree.
- Reports: the 2026-10-23 architecture review and focus-evidence plan, the model, pipeline and
  skills synergy report, Nikon AF validation and container verification receipts, the outstanding
  work inventory and the plan execution results.

### Fixed

- The assistant-tree sync no longer copies Python bytecode.
- Missing frontmatter on hub docs and rules, and index links to drafts that were never committed.

## [0.2.0] — 2026-09-27

- Initial meta workspace for the Vexlum Scoring ecosystem.
