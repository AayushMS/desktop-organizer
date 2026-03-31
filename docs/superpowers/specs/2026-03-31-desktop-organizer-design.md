# Desktop Organizer -- Design Spec

**Date:** 2026-03-31
**Status:** Approved

## Overview

A Python CLI tool + Claude Code skill for agentic Windows 11 window management from WSL2. Users describe what they want in natural language or via `/windows` slash command, and Claude translates intent into CLI operations that manage windows, virtual desktops, Chrome tabs, and workspace profiles.

## Architecture

```
┌─────────────────────────────────────────────────┐
│  Claude Code Skill                              │
│  Triggers on /windows or natural language        │
│  Translates intent → CLI commands               │
├─────────────────────────────────────────────────┤
│  Python CLI (desktop-organizer)                 │
│  - Fuzzy app matching (thefuzz/rapidfuzz)       │
│  - Profile management (JSON)                    │
│  - Chrome tab introspection                     │
│  - Workspace auto-detection                     │
├─────────────────────────────────────────────────┤
│  PowerShell Bridge (bridge.ps1)                 │
│  - Win32 API (move/resize/show/hide)            │
│  - UI Automation (Chrome tabs, window tree)     │
│  - VirtualDesktop module (desktop management)   │
│  - Registry (desktop renaming)                  │
└─────────────────────────────────────────────────┘
```

**Data flow:** Skill → Python CLI → `powershell.exe -File bridge.ps1 -Action <action> [args]` → JSON response → Python parses → skill reports result.

## Environment

- WSL2 (Ubuntu 24.04) with access to `powershell.exe`
- Windows 11 Pro (build 26200)
- Single display: 1536x960
- Win32 API (user32.dll) accessible via PowerShell P/Invoke
- UI Automation accessible via `System.Windows.Automation`
- Virtual desktop registry: `HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\VirtualDesktops\Desktops`

## Core Capabilities

### 1. Window Management

| Command | Description |
|---------|-------------|
| `list` | List all windows: app name, title, position, size, desktop, state |
| `move <app> <x> <y>` | Move a window to an absolute position |
| `resize <app> <width> <height>` | Resize a window |
| `snap <app> <position>` | Snap to zone: `left`, `right`, `top-left`, `top-right`, `bottom-left`, `bottom-right`, `center`, `maximized`, `minimized` |
| `focus <app>` | Bring window to foreground |
| `close <app>` | Close a window |

### 2. Virtual Desktop Management

| Command | Description |
|---------|-------------|
| `desktops list` | List all desktops with names and their windows |
| `desktops rename <index\|id> <name>` | Rename a desktop |
| `desktops create [name]` | Create a new desktop |
| `desktops switch <name\|index>` | Switch to a desktop |
| `desktops move <app> <desktop>` | Move a window to a different desktop |

### 3. Chrome Tab Introspection

| Command | Description |
|---------|-------------|
| `tabs list` | List all Chrome windows and their tabs (via UI Automation) |
| `tabs find <query>` | Fuzzy search across all tab titles |
| `tabs focus <query>` | Activate a specific tab/window by searching title |

UI Automation provides full tab visibility without any Chrome configuration. Each tab's title and memory usage are accessible via `System.Windows.Automation.ControlType.TabItem`.

### 4. Workspace Profiles

| Command | Description |
|---------|-------------|
| `profile save <name>` | Snapshot current arrangement (windows, desktops, positions, desktop names) |
| `profile load <name>` | Restore a saved arrangement (asks before launching missing apps) |
| `profile list` | List saved profiles |
| `profile delete <name>` | Delete a profile |
| `profile suggest` | Analyze current state and suggest a profile name/category. Compares running apps and their desktop arrangement against saved profiles to find the closest match. If no close match, suggests a new profile name based on the types of apps open (e.g., "coding" if VS Code + Terminal dominate, "browsing" if mostly Chrome windows). |

## Fuzzy App Matching

All `<app>` arguments use fuzzy string matching (via `rapidfuzz` or `thefuzz`):

- `"chrome"` → `"Google Chrome"`
- `"code"` → `"Visual Studio Code"`
- `"spot"` → `"Spotify Premium"`

**Ambiguity handling:** When multiple apps score similarly, pick the best match and state the choice. If scores are too close (within 10% of each other), list options and ask the user.

**Multiple windows:** When an app has multiple windows, commands operate on all unless the user specifies via title substring -- e.g., `snap "chrome islington" left`.

## Data Storage

### Profile Format

Location: `~/.config/desktop-organizer/profiles/<name>.json`

```json
{
  "name": "coding",
  "created": "2026-03-31T12:00:00",
  "desktops": [
    {"index": 0, "name": "Code"},
    {"index": 1, "name": "Research"},
    {"index": 2, "name": "Music"}
  ],
  "windows": [
    {
      "app": "Code",
      "title_match": "Visual Studio Code",
      "desktop": 0,
      "position": "maximized"
    },
    {
      "app": "chrome",
      "title_match": "Google Chrome",
      "desktop": 1,
      "position": "left"
    },
    {
      "app": "Spotify",
      "title_match": "Spotify",
      "desktop": 2,
      "position": "minimized"
    }
  ]
}
```

### Config File

Location: `~/.config/desktop-organizer/config.json`

```json
{
  "snap_zones": {
    "left": {"x": 0, "y": 0, "width": 0.5, "height": 1.0},
    "right": {"x": 0.5, "y": 0, "width": 0.5, "height": 1.0},
    "top-left": {"x": 0, "y": 0, "width": 0.5, "height": 0.5},
    "top-right": {"x": 0.5, "y": 0, "width": 0.5, "height": 0.5},
    "bottom-left": {"x": 0, "y": 0.5, "width": 0.5, "height": 0.5},
    "bottom-right": {"x": 0.5, "y": 0.5, "width": 0.5, "height": 0.5},
    "center": {"x": 0.15, "y": 0.1, "width": 0.7, "height": 0.8}
  },
  "app_launch_commands": {
    "chrome": "start chrome",
    "spotify": "start spotify:",
    "code": "code"
  },
  "fuzzy_threshold": 60
}
```

## PowerShell Bridge

A single `bridge.ps1` script bundled with the project. Python invokes it via:

```
powershell.exe -File bridge.ps1 -Action <action> [-Param1 value1] [-Param2 value2]
```

All responses are JSON to stdout. Errors are JSON with an `"error"` key.

### Bridge Actions

| Action | Params | Returns |
|--------|--------|---------|
| `list-windows` | -- | Array of `{processName, title, handle, x, y, width, height, state}` |
| `move-window` | `-Handle -X -Y -Width -Height` | `{success, handle}` |
| `show-window` | `-Handle -State` (maximize/minimize/restore) | `{success}` |
| `close-window` | `-Handle` | `{success}` |
| `set-foreground` | `-Handle` | `{success}` |
| `list-desktops` | -- | Array of `{id, index, name, windows[]}` |
| `rename-desktop` | `-Index -Name` | `{success}` |
| `create-desktop` | `[-Name]` | `{success, id, index}` |
| `switch-desktop` | `-Index` | `{success}` |
| `move-to-desktop` | `-Handle -DesktopIndex` | `{success}` |
| `list-tabs` | -- | Array of `{windowTitle, handle, tabs[{title, memoryUsage}]}` |
| `focus-tab` | `-WindowHandle -TabIndex` | `{success}` |
| `get-screen-info` | -- | `{width, height, screens[]}` |

### Dependencies

- **VirtualDesktop PowerShell module:** Auto-installed on first run via `Install-Module -Name VirtualDesktop -Scope CurrentUser -Force`. Falls back to keyboard simulation (`Win+Ctrl+D`, `Win+Ctrl+Left/Right`, `Win+Ctrl+Shift+Left/Right`) if install fails.

## Claude Code Skill

### Trigger

- Slash command: `/windows <anything>`
- Natural language: window/desktop management intent detection

### Behavior

The skill interprets the user's intent and translates it into one or more `desktop-organizer` CLI commands. It executes immediately and reports a summary.

### Example Translations

| User says | Skill executes |
|-----------|---------------|
| "put chrome on the left and vs code on the right" | `snap chrome left && snap code right` |
| "show me what's open" | `list` |
| "what tabs do I have about Claude?" | `tabs find claude` |
| "set up my coding workspace" | `profile load coding` |
| "save this arrangement as meetings" | `profile save meetings` |
| "rename desktop 1 to Work" | `desktops rename 1 Work` |
| "move spotify to the music desktop" | `desktops move spotify Music` |
| "what does my current setup look like?" | `profile suggest` |

## Error Handling

| Scenario | Behavior |
|----------|----------|
| App not running | Ask: "X isn't running. Want me to launch it?" Uses config launch commands or `Start-Process` fallback |
| Ambiguous match | Pick best match and state choice. If too close, list options and ask |
| Multiple windows of same app | Operate on all unless user specifies via title substring |
| Desktop doesn't exist | Create it automatically |
| Profile load with extra windows | Leave unrelated windows alone; only arrange windows in the profile |
| VirtualDesktop install fails | Fall back to keyboard simulation, warn about reduced functionality |

## Project Structure

```
desktop-organizer/
├── src/
│   └── desktop_organizer/
│       ├── __init__.py
│       ├── cli.py              # Click/argparse CLI entry point
│       ├── windows.py          # Window management operations
│       ├── desktops.py         # Virtual desktop operations
│       ├── tabs.py             # Chrome tab introspection
│       ├── profiles.py         # Workspace profile management
│       ├── matcher.py          # Fuzzy app matching
│       ├── bridge.py           # PowerShell bridge caller
│       └── config.py           # Config loading/defaults
├── scripts/
│   └── bridge.ps1              # PowerShell bridge script
├── skill/
│   └── windows-manager.md      # Claude Code skill definition
├── pyproject.toml
└── README.md
```

## Testing Strategy

- **Unit tests:** Fuzzy matcher, profile serialization, config loading, CLI arg parsing
- **Integration tests:** Bridge invocations against real PowerShell (requires Windows/WSL)
- **Manual testing:** Skill invocation via Claude Code with real windows
