# Desktop Organizer

Agentic Windows 11 window management from WSL2.

## Quick Start

The CLI is installed in `.venv/`. Always use this prefix:

```bash
.venv/bin/desktop-organizer <command>
```

## Common Commands

```bash
.venv/bin/desktop-organizer list                    # List windows
.venv/bin/desktop-organizer snap <app> <position>   # Snap window
.venv/bin/desktop-organizer tabs find <query>       # Search Chrome tabs
.venv/bin/desktop-organizer desktops list           # List virtual desktops
.venv/bin/desktop-organizer profile save <name>     # Save workspace layout
.venv/bin/desktop-organizer profile load <name>     # Restore workspace layout
```

## Setup

If VirtualDesktop module isn't installed yet:
```bash
.venv/bin/desktop-organizer setup
```

## Development

```bash
source .venv/bin/activate
python -m pytest tests/ -v
```

## Skill

The Claude Code skill is at `skill/windows-manager.md`. It's symlinked into `~/.claude/skills/`.
