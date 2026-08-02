# Desktop Organizer

Agentic Windows 11 window management from WSL2. A Python CLI tool + Claude Code skill that manages windows, virtual desktops, Chrome tabs, and workspace profiles.

## Features

- **Window management** -- list, move, resize, snap, focus, close windows
- **Virtual desktops** -- list, rename, create, switch desktops; move windows between them
- **Chrome tab introspection** -- list all tabs across Chrome windows, fuzzy search, focus specific tabs
- **Workspace profiles** -- save/load named workspace layouts, auto-suggest profile names
- **Fuzzy matching** -- type "chrome", "spot", "code" instead of exact process names
- **Claude Code skill** -- natural language window management via `/windows` or conversational requests

## Architecture

```
Claude Code Skill (natural language → CLI commands)
        ↓
Python CLI (fuzzy matching, profiles, config)
        ↓
PowerShell Bridge (Win32 API, UI Automation, VirtualDesktop)
```

## Requirements

- Windows 11 with WSL2
- Python 3.12+
- PowerShell 5.1 (comes with Windows)
- Google Chrome (for tab introspection)

## Installation

```bash
# Clone the repo
git clone https://github.com/AayushMS/desktop-organizer.git
cd desktop-organizer

# Create venv and install
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# First-run setup (installs VirtualDesktop PowerShell module)
desktop-organizer setup
```

## Usage

### CLI

```bash
# List all windows
desktop-organizer list

# Snap windows
desktop-organizer snap chrome left
desktop-organizer snap code right
desktop-organizer snap spotify minimized

# Move and resize
desktop-organizer move chrome 0 0
desktop-organizer resize chrome 800 600

# Virtual desktops
desktop-organizer desktops list
desktop-organizer desktops rename 0 "Code"
desktop-organizer desktops rename 1 "Research"
desktop-organizer desktops move spotify 2

# Chrome tabs
desktop-organizer tabs list
desktop-organizer tabs find "github"
desktop-organizer tabs focus "claude"

# Workspace profiles
desktop-organizer profile save coding
desktop-organizer profile load coding
desktop-organizer profile list
desktop-organizer profile suggest
```

### Snap Positions

| Position | Description |
|----------|-------------|
| `left` | Left half |
| `right` | Right half |
| `top-left` | Top-left quarter |
| `top-right` | Top-right quarter |
| `bottom-left` | Bottom-left quarter |
| `bottom-right` | Bottom-right quarter |
| `center` | Centered (70% width, 80% height) |
| `maximized` | Maximize window |
| `minimized` | Minimize window |

### Claude Code Skill

Install the skill:

```bash
ln -sf $(pwd)/skill/windows-manager.md ~/.claude/skills/windows-manager.md
```

Then in Claude Code, use natural language:

- "put chrome on the left and vs code on the right"
- "what tabs do I have about Claude?"
- "save this arrangement as my coding workspace"
- "move spotify to the music desktop"
- "show me what's open"

Or use the slash command: `/windows <anything>`

## Configuration

Config lives at `~/.config/desktop-organizer/config.json`:

```json
{
  "snap_zones": {
    "left": {"x": 0, "y": 0, "width": 0.5, "height": 1.0},
    "right": {"x": 0.5, "y": 0, "width": 0.5, "height": 1.0}
  },
  "app_launch_commands": {
    "chrome": "start chrome",
    "spotify": "start spotify:"
  },
  "fuzzy_threshold": 60
}
```

Profiles are saved to `~/.config/desktop-organizer/profiles/`.

## Development

Requires Python 3.12+ (per `pyproject.toml`) to install and run.

```bash
# Run tests
python -m pytest tests/ -v
```

**Known issue:** `tests/test_desktops.py::test_move_creates_desktop_if_needed`
hangs indefinitely. The mock's `list-desktops` response never grows even
though `DesktopManager.move_window` keeps creating desktops and re-checking
the list length, so the `while target_index >= len(desktops)` loop in
`desktops.py` never terminates against that fixture. Run other files
individually (e.g. `pytest tests/test_windows.py -v`) or exclude it with
`pytest tests/ -v --deselect tests/test_desktops.py::TestDesktopManager::test_move_creates_desktop_if_needed`
until it's fixed.

```bash
# Project structure
src/desktop_organizer/
  cli.py        # Click CLI entry point
  bridge.py     # PowerShell subprocess wrapper
  config.py     # Config loading
  matcher.py    # Fuzzy app matching
  windows.py    # Window operations
  desktops.py   # Virtual desktop operations
  tabs.py       # Chrome tab introspection
  profiles.py   # Workspace profiles

scripts/
  bridge.ps1    # PowerShell bridge (Win32 API, UI Automation)

skill/
  windows-manager.md  # Claude Code skill definition
```

## License

MIT
