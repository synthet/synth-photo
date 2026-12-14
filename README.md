# Synth Photo — meta workspace

Umbrella hub for the **Synth Photo** ecosystem: sibling git repos cloned under one parent folder. This repo does not ship application runtime code; it holds the **multi-root Cursor/VS Code workspace**, a **repo manifest**, and **cross-repo scripts**.

## Repositories

| Folder | GitHub | Role |
|--------|--------|------|
| **synth-photo** (here) | [synthet/synth-photo](https://github.com/synthet/synth-photo) | Meta hub |
| **synth-photo-engine** | [synthet/synth-photo-engine](https://github.com/synthet/synth-photo-engine) | Scoring pipeline, WebUI, Postgres, MCP `is-be-*` |
| **synth-photo-gallery** | [synthet/synth-photo-gallery](https://github.com/synthet/synth-photo-gallery) | Desktop gallery — Electron app, MCP `is-ui-*` |
| **synth-photo-labeler** | [synthet/synth-photo-labeler](https://github.com/synthet/synth-photo-labeler) | Mobile Labeler — Expo / React Native offline-first human labeling app |
| **synth-photo-vision** | [synthet/synth-photo-vision](https://github.com/synthet/synth-photo-vision) | `eye-quality` — eye pose / focus scoring |
| **synth-photo-design** | [synthet/synth-photo-design](https://github.com/synthet/synth-photo-design) | `@synthet/synth-photo-design` tokens |
| **synth-photo-lab** | private | Editorial / carousel prompts + optional DB MCP |
| **kestrel** | local only | Kestrel — wildlife burst culling (Python scorer and desktop review) |

Machine-readable list: [`repos.manifest.json`](repos.manifest.json). Architecture notes: [`docs/ECOSYSTEM.md`](docs/ECOSYSTEM.md).

## Clone (hub only)

```bash
git clone https://github.com/synthet/synth-photo.git
# or
git clone git@github.com:synthet/synth-photo.git synth-photo
```

Sibling app repos: `.\scripts\clone-siblings.ps1` (see [`repos.manifest.json`](repos.manifest.json)).

## Quick start

1. **Open the workspace** (recommended): double-click or `cursor image-scoring.code-workspace` from this folder.
2. **Verify layout**:
   ```powershell
   .\scripts\layout-doctor.ps1
   ```
3. **Clone missing siblings** (HTTPS by default):
   ```powershell
   .\scripts\clone-siblings.ps1
   ```
4. **Per-repo setup** — follow each repo’s README (backend Docker/WSL, gallery `npm install`, model `pip install -e ".[dev]"`, etc.).

Gallery API port discovery and skills MCP expect **backend as a sibling** unless you override `config.json` / `environment.json`.

## Scripts

| Script | Purpose |
|--------|---------|
| [`scripts/layout-doctor.ps1`](scripts/layout-doctor.ps1) | Check that expected sibling folders exist |
| [`scripts/clone-siblings.ps1`](scripts/clone-siblings.ps1) | Clone repos from the manifest |
| [`scripts/git-status-all.ps1`](scripts/git-status-all.ps1) | Short `git status` across siblings |
| [`scripts/jev-mcp-integrate.ps1`](scripts/jev-mcp-integrate.ps1) | Wire `jev-mcp` (MCP, skill sync, doctor) |
| [`scripts/llmwiki-sync-ecosystem.ps1`](scripts/llmwiki-sync-ecosystem.ps1) | Ingest OKF bundle → LLM Wiki + render |

## Cursor / agents

Agent scaffold from **[synthet-code-framework](https://github.com/synthet/synthet-code-framework)** (`.\scripts\framework-adopt.ps1`). Evidence wiki: **[synthet-llm-wiki](https://github.com/synthet/synthet-llm-wiki)** in the workspace.

- **[AGENTS.md](AGENTS.md)** — umbrella scope vs sibling repos.
- **[docs/FRAMEWORK_AND_WIKI.md](docs/FRAMEWORK_AND_WIKI.md)** — framework fork policy + `llmwiki-ro-core`.
- **[docs/guides/JEV_ENGINEERING_ADOPTION.md](docs/guides/JEV_ENGINEERING_ADOPTION.md)** — *Jev Engineering for Coding Agents* PDF → backend harness + `jev-mcp`.
- **LLM Wiki OKF bundle** — `synthet-llm-wiki/docs/ecosystems/image-scoring/`; sync: `.\scripts\llmwiki-sync-ecosystem.ps1` ([`docs/llm-wiki/README.md`](docs/llm-wiki/README.md)).
- **[`.cursor/README.md`](.cursor/README.md)** — multi-root MCP (`mcp.example.json`).

Canonical product docs stay in **synth-photo-engine** and **synth-photo-gallery**; do not duplicate long setup guides here.
